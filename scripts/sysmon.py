#!/usr/bin/python3
"""Process and resource panel, which can also end processes. Opened by sysmon.sh.
"""
import curses
import os
import threading
import time
from collections import deque, namedtuple

import psutil

from panel import Panel, box, run

INTERVAL = 1.5  # seconds between readings
HISTORY = 300  # KEEP in sysmon-history.sh
MAX_GAP = 10  # seconds without readings after which the older ones are dropped
KILL_AFTER = 2  # seconds a process has to close by itself before being killed
HOLD = 0.7  # seconds without ending anything after the selection changes by itself
BUTTON = "  x  End process  "
NCPU = psutil.cpu_count() or 1
BLOCKS = " ▁▂▃▄▅▆▇█"

# title, attribute, width, descending by default
COLUMNS = (
    ("PID", "pid", 8, False),
    ("Name", "name", 0, False),
    ("User", "user", 14, False),
    ("Memory", "mem", 11, True),
    ("CPU %", "cpu", 9, True),
)

Proc = namedtuple("Proc", "pid name user mem cpu")


def human(n, suffix=""):
    for unit in ("B", "K", "M", "G", "T"):
        if n < 1024 or unit == "T":
            return f"{n:.0f} {unit}{suffix}" if unit in "BK" else f"{n:.1f} {unit}{suffix}"
        n /= 1024


def level(value, warn, high, base="white"):
    return "red" if value >= high else "yellow" if value >= warn else base


# The Resources blocks are lists of lines; each line is a list of (x, text, color).
def meter(x, width, pct, base):
    n = round(min(pct, 100) / 100 * width)
    return [(x, "━" * n, level(pct, 60, 85, base)), (x + n, "━" * (width - n), "track")]


def scale(hist, width, steps):
    """Smallest scale that fits the visible part of the history, so that low values show up too."""
    top = max(list(hist)[-width:], default=0)
    return next((s for s in steps if top <= s), steps[-1])


def graph(hist, width, height, top, base, hot=False):
    vals = list(hist)[-width:]
    lines = []
    for row in range(height - 1, -1, -1):
        text = "".join(BLOCKS[max(int(row == 0), min(8, round(v / top * height * 8) - row * 8))] for v in vals)
        color = level(top * (row + 0.5) / height, 60, 85, base) if hot else base
        empty = width - len(text)
        segs = [(0, ("▁" if row == 0 else " ") * empty, "track"), (empty, text, color)]
        lines.append(segs)
    return lines


class Sampler(threading.Thread):
    """Reads the system in the background, so that navigation never freezes."""

    def __init__(self):
        super().__init__(daemon=True)
        self.procs = []
        self.res = None
        self.version = 0
        self.error = None
        self.cpu_hist = deque(maxlen=HISTORY)
        self.mem_hist = deque(maxlen=HISTORY)
        self.down_hist = deque(maxlen=HISTORY)
        self.up_hist = deque(maxlen=HISTORY)
        self.load_history()

    def load_history(self):
        """Fills the graphs with what sysmon-history.sh recorded while the panel was closed."""
        path = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}", "chadwm-sysmon")
        try:
            with open(path) as f:
                samples = [[int(v) for v in line.split()] for line in deque(f, HISTORY)]
            newer = time.clock_gettime(time.CLOCK_BOOTTIME)
            recent = []
            for when, cpu, mem, down, up in reversed(samples):
                if not 0 <= newer - when / 100 <= MAX_GAP:
                    break
                newer = when / 100
                recent.append((cpu / 10, mem / 10, down, up))
        except (OSError, ValueError):  # not recorded yet: the graphs start empty
            return
        for sample in reversed(recent):
            for hist, value in zip((self.cpu_hist, self.mem_hist, self.down_hist, self.up_hist), sample):
                hist.append(value)

    def run(self):
        try:
            psutil.cpu_percent(percpu=True)
            self.read_procs()  # the first reading only starts the counters
            last = (time.monotonic(), psutil.net_io_counters(), psutil.disk_io_counters())
            time.sleep(0.4)
            while True:
                last = self.read_resources(last)
                self.procs = self.read_procs()
                self.version += 1
                time.sleep(INTERVAL)
        except Exception as e:  # shown on screen; there is no terminal to read the error from
            self.error = f"{type(e).__name__}: {e}"
            self.version += 1

    @staticmethod
    def read_procs():
        out = []
        for p in psutil.process_iter():
            try:
                with p.oneshot():
                    if p.pid == 2 or p.ppid() == 2:  # kernel threads
                        continue
                    m = p.memory_info()
                    out.append(Proc(p.pid, p.name(), p.username(),
                                    max(0, m.rss - m.shared), p.cpu_percent() / NCPU))
            except psutil.Error:
                continue
        return out

    def read_resources(self, last):
        now, net, disk = time.monotonic(), psutil.net_io_counters(), psutil.disk_io_counters()
        dt = max(now - last[0], 0.001)

        def rate(cur, old, field):
            return max(0, getattr(cur, field) - getattr(old, field)) / dt if cur and old else 0

        cores = psutil.cpu_percent(percpu=True)
        mem = psutil.virtual_memory()
        temps = psutil.sensors_temperatures()
        temp = next((temps[k][0].current for k in ("k10temp", "coretemp") if temps.get(k)), None)
        cpu = sum(cores) / len(cores)
        self.cpu_hist.append(cpu)
        self.mem_hist.append(mem.percent)
        down, up = rate(net, last[1], "bytes_recv"), rate(net, last[1], "bytes_sent")
        self.down_hist.append(down)
        self.up_hist.append(up)
        self.res = {
            "cpu": cpu, "cores": cores, "temp": temp, "load": os.getloadavg(),
            "mem": mem, "swap": psutil.swap_memory(), "disk": psutil.disk_usage("/"),
            "down": down, "up": up,
            "read": rate(disk, last[2], "read_bytes"), "write": rate(disk, last[2], "write_bytes"),
        }
        return now, net, disk


class App(Panel):
    tabs = ("Processes", "Resources")

    def __init__(self, scr):
        super().__init__(scr)
        self.sampler = Sampler()
        self.sort = 3
        self.reverse = True
        self.selected = None  # PID; None = follow the top of the list
        self.offset = 0
        self.scroll = 0  # Resources tab
        self.query = ""
        self.typing = False
        self.page = 1
        self.shown = None  # selected process, as last drawn
        self.moved = False  # a key or click came after the last drawing
        self.hold = 0
        self.ending = {}  # PID -> (process, name, when to kill it)
        self.message, self.message_color, self.message_end = "", "dim", 0
        self.button = None  # line, first and last column
        curses.mouseinterval(0)
        curses.mousemask(curses.BUTTON1_PRESSED | curses.BUTTON4_PRESSED | curses.BUTTON5_PRESSED)

    # --- data ------------------------------------------------------------
    def rows(self):
        q = self.query.lower()
        rows = [p for p in self.sampler.procs if q in p.name.lower() or q == str(p.pid)]
        attr = COLUMNS[self.sort][1]

        def key(p):
            v = getattr(p, attr)
            return v.lower() if isinstance(v, str) else v

        rows.sort(key=lambda p: p.pid)
        rows.sort(key=key, reverse=self.reverse)
        return rows

    def index(self, rows):
        return next((i for i, p in enumerate(rows) if p.pid == self.selected), 0)

    # --- ending processes ------------------------------------------------
    def say(self, text, color="dim"):
        self.message, self.message_color, self.message_end = text, color, time.monotonic() + 4

    def end(self):
        """Ends the process highlighted on screen, even if the list has changed since."""
        target, now = self.shown, time.monotonic()
        if not target or target.pid in self.ending:
            return
        if now < self.hold:  # key held down, or the list moved just before the press
            self.hold = now + HOLD
            return
        self.hold = now + HOLD
        self.selected = target.pid
        try:
            p = psutil.Process(target.pid)
            if p.name() != target.name:  # the PID now belongs to another process
                raise psutil.NoSuchProcess(target.pid)
            p.terminate()
        except psutil.NoSuchProcess:
            self.say(f"{target.name} had already ended")
            self.forget(target.pid)
        except psutil.AccessDenied:
            self.say(f"No permission to end {target.name}: it belongs to {target.user}", "red")
        else:
            self.ending[target.pid] = (p, target.name, now + KILL_AFTER)
            self.say(f"Ending {target.name} ({target.pid})...", "yellow")

    def forget(self, pid):
        """Takes the process off the list and selects its neighbor."""
        rows = self.rows()
        i = next((i for i, p in enumerate(rows) if p.pid == pid), None)
        if i is None:
            return
        rows.pop(i)
        if self.selected == pid:
            self.selected = rows[min(i, len(rows) - 1)].pid if rows else None
        self.sampler.procs = [p for p in self.sampler.procs if p.pid != pid]

    def check_ending(self):
        """Follows the processes being ended. Returns True if the screen changed."""
        changed = False
        for pid, (p, name, limit) in list(self.ending.items()):
            try:
                if p.is_running() and p.status() != psutil.STATUS_ZOMBIE:
                    if time.monotonic() >= limit:
                        p.kill()
                        self.ending[pid] = (p, name, time.monotonic() + KILL_AFTER)
                    continue
            except psutil.NoSuchProcess:
                pass
            except psutil.AccessDenied:
                self.say(f"No permission to end {name}", "red")
                del self.ending[pid]
                changed = True
                continue
            del self.ending[pid]
            self.say(f"{name} ({pid}) ended", "green")
            self.forget(pid)
            changed = True
        return changed

    # --- keyboard and mouse ----------------------------------------------
    def mouse(self):
        try:
            _, x, y, _, state = curses.getmouse()
        except curses.error:
            return
        if state & (curses.BUTTON4_PRESSED | curses.BUTTON5_PRESSED):
            for _ in range(3):
                self.key_list(curses.KEY_UP if state & curses.BUTTON4_PRESSED else curses.KEY_DOWN)
        elif self.tab == 0 and state & curses.BUTTON1_PRESSED:
            if self.button and y == self.button[0] and self.button[1] <= x <= self.button[2]:
                self.end()
            elif 4 <= y < 4 + self.page:
                rows = self.rows()
                if self.offset + y - 4 < len(rows):
                    self.selected = rows[self.offset + y - 4].pid
                    self.hold = 0

    def key(self, k):
        """Returns False to close."""
        self.moved = True
        if k == curses.KEY_MOUSE:
            self.mouse()
            return True
        if self.typing:
            self.key_query(k)
            return True
        if k in ("q", "\x1b"):
            if k == "\x1b" and self.query:
                self.query = ""
                return True
            return False
        if k in ("\t", curses.KEY_BTAB):
            self.tab = 1 - self.tab
            return True
        if k == "x":
            if self.tab == 0:
                self.end()
            return True
        self.hold = 0
        self.key_list(k)
        return True

    def key_list(self, k):
        moves = {"j": 1, curses.KEY_DOWN: 1, "k": -1, curses.KEY_UP: -1,
                 "\x04": self.page // 2, "\x15": -(self.page // 2), "g": -10**6, "G": 10**6}
        if self.tab == 1:
            self.scroll = max(0, self.scroll + moves.get(k, 0))
        elif k in moves:
            rows = self.rows()
            if rows:
                i = min(max(self.index(rows) + moves[k], 0), len(rows) - 1)
                self.selected = None if k == "g" else rows[i].pid
        elif k in ("h", "l", curses.KEY_LEFT, curses.KEY_RIGHT):
            self.sort = (self.sort + (1 if k in ("l", curses.KEY_RIGHT) else -1)) % len(COLUMNS)
            self.reverse = COLUMNS[self.sort][3]
        elif k == "/":
            self.typing, self.query, self.selected = True, "", None

    def key_query(self, k):
        if k in ("\n", "\r", "\x1b"):
            self.typing = False
            if k == "\x1b":
                self.query = ""
        elif k in ("\x7f", "\b", curses.KEY_BACKSPACE):
            self.query = self.query[:-1]
        elif isinstance(k, str) and k.isprintable():
            self.query += k

    # --- screen ----------------------------------------------------------
    def draw(self):
        self.scr.erase()
        h, w = self.scr.getmaxyx()
        self.draw_tabs()
        if self.sampler.error:
            self.put(3, 2, "Error reading the system: " + self.sampler.error, self.c("red"))
        elif not self.sampler.version:
            self.put(3, 2, "Loading...", self.c("dim"))
        elif self.tab == 0:
            self.draw_procs(h, w)
        else:
            self.draw_resources(h, w)
        self.draw_footer(h, w)
        self.scr.refresh()

    def draw_footer(self, h, w):
        self.button = None
        if self.tab == 0:
            x = w - len(BUTTON) - 2
            self.button = (h - 2, x, x + len(BUTTON) - 1)
            self.put(h - 2, x, BUTTON, self.c("red", "alt") | curses.A_BOLD)
            if time.monotonic() < self.message_end:
                self.put(h - 3, 2, self.message, self.c(self.message_color))
        if self.typing:
            self.put(h - 2, 2, f"/{self.query}█", self.c("yellow"))
            return
        if self.tab == 0:
            keys = "j/k move   h/l sort   g/G top/bottom   / search   tab resources   q close"
        else:
            keys = "tab processes   q close"
        self.put(h - 2, 2, keys, self.c("dim"))

    def draw_procs(self, h, w):
        rows = self.rows()
        self.page = max(1, h - 7)
        sel = self.index(rows)
        if self.selected is not None and (not rows or rows[sel].pid != self.selected):
            self.selected = None  # the process has ended
            sel = 0
        shown = rows[sel] if rows else None
        if shown and self.shown and shown.pid != self.shown.pid and not self.moved:
            self.hold = time.monotonic() + HOLD
        self.shown, self.moved = shown, False
        self.offset = min(max(self.offset, sel - self.page + 1), sel, max(0, len(rows) - self.page))
        info = f"{len(rows)} processes" + (f"  /{self.query}" if self.query else "")
        self.put(1, w - len(info) - 2, info, self.c("dim"))

        name_w = max(10, w - 4 - sum(c[2] for c in COLUMNS))

        x = 2
        for i, (title, attr, width, _) in enumerate(COLUMNS):
            width = width or name_w
            if i == self.sort:
                title += " ▼" if self.reverse else " ▲"
            self.put(3, x, title.rjust(width) if attr in ("cpu", "mem") else title.ljust(width),
                     self.c("blue") | curses.A_BOLD if i == self.sort else self.c("dim"))
            x += width
        total = self.sampler.res["mem"].total
        for n, p in enumerate(rows[self.offset:self.offset + self.page]):
            chosen = self.offset + n == sel
            levels = {"mem": level(p.mem / total * 100, 3, 10), "cpu": level(p.cpu, 5, 25)}
            x = 2
            for _, attr, width, _ in COLUMNS:
                width = width or name_w
                value = getattr(p, attr)
                text = human(value) if attr == "mem" else f"{value:.1f}" if attr == "cpu" else str(value)
                text = text[:width - 1]
                self.put(4 + n, x, text.rjust(width) if attr in ("cpu", "mem") else text.ljust(width),
                         self.c("bg", "blue") | curses.A_BOLD if chosen else self.c(levels.get(attr, "white")))
                x += width

    def draw_resources(self, h, w):
        r, smp = self.sampler.res, self.sampler
        width, view = w - 4, h - 6
        wide = width >= 90
        ncores = len(r["cores"])
        # the remaining height goes to the graphs
        extra = max(0, view - 24) if wide else 0
        cpu_h, mid_h = 8 + (extra + 1) // 2, 8 + extra // 2

        # CPU: graph on the left, cores on the right
        cols = max(1, -(-ncores // cpu_h))
        cell = max(9, min(24, (width // 2) // cols))
        plot_w = width - 6 - cols * cell
        rows = -(-ncores // cols)
        body = graph(smp.cpu_hist, plot_w, cpu_h, 100, "blue", hot=True)
        for i, pct in enumerate(r["cores"]):
            x = plot_w + 2 + (i // rows) * cell
            segs = [(x, f"{i:>2}", "dim")]
            if cell >= 14:
                segs += meter(x + 3, cell - 10, pct, "blue")
            segs.append((x + cell - 6, f"{pct:3.0f}%", "white"))
            body[i % rows] += segs
        temp = f"{r['temp']:.0f}°C   " if r["temp"] is not None else ""
        cpu = box("CPU", f"{r['cpu']:.0f}%   {temp}load " + " ".join(f"{v:.2f}" for v in r["load"]), body, width, "blue")

        # Memory and network, side by side
        left = (width - 1) // 2 if wide else width
        right = width - left - 1 if wide else width
        mem, swap, disk = r["mem"], r["swap"], r["disk"]
        used = mem.total - mem.available

        def usage(label, pct, amount, total, base, inner):
            text = f"{pct:3.0f}%  {human(amount)} / {human(total)}"
            bar_w = inner - 6 - 25
            return [(0, label, "white"), *meter(6, bar_w, pct, base), (inner - 24, text.rjust(24), "white")]

        body = graph(smp.mem_hist, left - 4, mid_h - 3, 100, "green")
        body += [[], usage("RAM", mem.percent, used, mem.total, "green", left - 4),
                 usage("Swap", swap.percent, swap.used, swap.total, "green", left - 4)]
        memory = box("Memory", f"{human(used)} used   {human(mem.available)} free", body, left, "green")

        steps = [k * 1024 ** e for e in (1, 2, 3) for k in (10, 50, 100, 500)]
        body = []
        for label, hist, now, base, rows in (("↓ Download", smp.down_hist, r["down"], "blue", (mid_h - 1) // 2),
                                             ("↑ Upload", smp.up_hist, r["up"], "yellow", (mid_h - 2) // 2)):
            rate = human(now, "/s")
            body.append([(0, label, base), (right - 4 - len(rate), rate, "white")])
            body += graph(hist, right - 4, rows, scale(hist, right - 4, steps), base)
        network = box("Network", "", body, right, "blue")

        rates = f"read {human(r['read'], '/s')}   write {human(r['write'], '/s')}"
        storage = box("Disk", rates, [usage("/", disk.percent, disk.used, disk.total, "blue", width - 4)], width, "yellow")

        if wide:
            middle = [a + [(x + left + 1, text, name) for x, text, name in b] for a, b in zip(memory, network)]
        else:
            middle = memory + network
        lines = cpu + middle + storage
        self.scroll = min(self.scroll, max(0, len(lines) - view))
        for n, segs in enumerate(lines[self.scroll:self.scroll + view]):
            for x, text, name in segs:
                self.put(3 + n, 2 + x, text, self.c(name))

    def run(self):
        self.sampler.start()
        seen = -1
        dirty = True
        while True:
            dirty = self.check_ending() or dirty
            if dirty or seen != self.sampler.version:
                seen = self.sampler.version
                self.draw()
            dirty = True
            try:
                k = self.scr.get_wch()
            except curses.error:
                dirty = False
                continue
            if not self.key(k):
                return


if __name__ == "__main__":
    run(App)
