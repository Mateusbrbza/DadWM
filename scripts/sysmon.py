#!/usr/bin/python3
"""Painel de processos e recursos, somente leitura. Aberto por sysmon.sh.

Os textos da tela sao em ingles.
"""
import curses
import os
import threading
import time
from collections import deque, namedtuple

import psutil

INTERVAL = 1.5  # segundos entre leituras
HISTORY = 300
NCPU = psutil.cpu_count() or 1
BLOCKS = " ▁▂▃▄▅▆▇█"
TABS = ("Processes", "Resources")

# titulo, atributo, largura, ordem decrescente por padrao
COLUMNS = (
    ("PID", "pid", 8, False),
    ("Name", "name", 0, False),
    ("User", "user", 14, False),
    ("Memory", "mem", 11, True),
    ("CPU %", "cpu", 9, True),
)

Proc = namedtuple("Proc", "pid name user mem cpu")

# paleta do tema tundra: nome -> (hex, cor ANSI se o terminal nao redefinir cores)
PALETTE = {
    "bg": ("111827", curses.COLOR_BLACK),
    "alt": ("1e2534", curses.COLOR_BLACK),
    "dim": ("6b7385", curses.COLOR_WHITE),
    "track": ("2f3747", curses.COLOR_BLACK),
    "white": ("ffffff", curses.COLOR_WHITE),
    "blue": ("a5b4fc", curses.COLOR_BLUE),
    "green": ("b5e8b0", curses.COLOR_GREEN),
    "red": ("fca5a5", curses.COLOR_RED),
    "yellow": ("e8d4b0", curses.COLOR_YELLOW),
}


def human(n, suffix=""):
    for unit in ("B", "K", "M", "G", "T"):
        if n < 1024 or unit == "T":
            return f"{n:.0f} {unit}{suffix}" if unit in "BK" else f"{n:.1f} {unit}{suffix}"
        n /= 1024


def level(value, warn, high, base="white"):
    return "red" if value >= high else "yellow" if value >= warn else base


# Os blocos da aba Resources sao listas de linhas; cada linha, uma lista de (x, texto, cor).
def meter(x, width, pct, base):
    n = round(min(pct, 100) / 100 * width)
    return [(x, "━" * n, level(pct, 60, 85, base)), (x + n, "━" * (width - n), "track")]


def scale(hist, steps):
    """Menor escala que cabe o historico, para valores baixos tambem aparecerem."""
    top = max(hist, default=0)
    return next((s for s in steps if top <= s), steps[-1])


def graph(hist, width, height, top, base, unit=None, hot=False):
    vals = list(hist)[-width:]
    lines = []
    for row in range(height - 1, -1, -1):
        text = "".join(BLOCKS[max(int(row == 0), min(8, round(v / top * height * 8) - row * 8))] for v in vals)
        color = level(top * (row + 0.5) / height, 60, 85, base) if hot else base
        empty = width - len(text)
        segs = [(0, ("▁" if row == 0 else " ") * empty, "track"), (empty, text, color)]
        if unit and row == height - 1:
            segs.append((0, f"{top}{unit}", "dim"))
        lines.append(segs)
    return lines


def box(title, info, body, width, color):
    head = f"╭─ {title} "
    tail = f" {info} ─╮" if info else "─╮"
    lines = [[(0, head[:3], "track"), (3, title, color), (len(head), "─" * (width - len(head) - len(tail)), "track"),
              (width - len(tail), tail[:-2], "white"), (width - 2, "─╮", "track")]]
    for segs in body:
        lines.append([(0, "│", "track"), *((x + 2, text, name) for x, text, name in segs), (width - 1, "│", "track")])
    lines.append([(0, "╰" + "─" * (width - 2) + "╯", "track")])
    return lines


class Sampler(threading.Thread):
    """Le o sistema em segundo plano, para a navegacao nunca travar."""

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

    def run(self):
        try:
            psutil.cpu_percent(percpu=True)
            self.read_procs()  # primeira leitura so inicializa os contadores
            last = (time.monotonic(), psutil.net_io_counters(), psutil.disk_io_counters())
            time.sleep(0.4)
            while True:
                last = self.read_resources(last)
                self.procs = self.read_procs()
                self.version += 1
                time.sleep(INTERVAL)
        except Exception as e:  # mostrado na tela; nao ha terminal para ler o erro
            self.error = f"{type(e).__name__}: {e}"
            self.version += 1

    @staticmethod
    def read_procs():
        out = []
        for p in psutil.process_iter():
            try:
                with p.oneshot():
                    if p.pid == 2 or p.ppid() == 2:  # threads do kernel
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


class App:
    def __init__(self, scr):
        self.scr = scr
        self.sampler = Sampler()
        self.tab = 0
        self.sort = 3
        self.reverse = True
        self.selected = None  # PID; None = acompanha o topo da lista
        self.offset = 0
        self.scroll = 0  # aba Recursos
        self.query = ""
        self.typing = False
        self.page = 1
        self.init_colors()
        curses.curs_set(0)
        scr.timeout(150)

    def init_colors(self):
        curses.start_color()
        custom = curses.can_change_color() and curses.COLORS >= 256
        ids = {}
        for i, (name, (rgb, ansi)) in enumerate(PALETTE.items()):
            ids[name] = ansi
            if custom:
                ids[name] = 200 + i
                curses.init_color(200 + i, *(int(rgb[j:j + 2], 16) * 1000 // 255 for j in (0, 2, 4)))
        self.colors = {}
        pairs = [(n, "bg") for n in PALETTE] + [("bg", "blue"), ("dim", "alt")]
        for i, (fg, bg) in enumerate(pairs, 1):
            curses.init_pair(i, ids[fg], ids[bg])
            self.colors[fg, bg] = curses.color_pair(i)
        self.scr.bkgd(" ", self.c("white"))

    def c(self, fg, bg="bg"):
        return self.colors[fg, bg]

    def put(self, y, x, text, attr=None):
        h, w = self.scr.getmaxyx()
        if 0 <= y < h and 0 <= x < w - 1:
            self.scr.addnstr(y, x, text, w - 1 - x, self.c("white") if attr is None else attr)

    # --- dados -----------------------------------------------------------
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

    # --- teclado ---------------------------------------------------------
    def key(self, k):
        """Devolve False para fechar."""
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
        return True

    def key_query(self, k):
        if k in ("\n", "\r", "\x1b"):
            self.typing = False
            if k == "\x1b":
                self.query = ""
        elif k in ("\x7f", "\b", curses.KEY_BACKSPACE):
            self.query = self.query[:-1]
        elif isinstance(k, str) and k.isprintable():
            self.query += k

    # --- tela ------------------------------------------------------------
    def draw(self):
        self.scr.erase()
        h, w = self.scr.getmaxyx()
        x = 2
        for i, name in enumerate(TABS):
            label = f"  {name}  "
            self.put(1, x, label, self.c("bg", "blue") | curses.A_BOLD if i == self.tab else self.c("dim", "alt"))
            x += len(label) + 1
        if self.sampler.error:
            self.put(3, 2, "Error reading the system: " + self.sampler.error, self.c("red"))
        elif not self.sampler.version:
            self.put(3, 2, "Loading...", self.c("dim"))
        elif self.tab == 0:
            self.draw_procs(h, w)
        else:
            self.draw_resources(h, w)
        self.draw_footer(h)
        self.scr.refresh()

    def draw_footer(self, h):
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
            self.selected = None  # o processo terminou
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
        # a altura que sobra vai para os graficos
        extra = max(0, view - 24) if wide else 0
        cpu_h, mid_h = 8 + (extra + 1) // 2, 8 + extra // 2

        # CPU: grafico a esquerda, nucleos a direita
        cols = max(1, -(-ncores // cpu_h))
        cell = max(9, min(24, (width // 2) // cols))
        plot_w = width - 6 - cols * cell
        rows = -(-ncores // cols)
        body = graph(smp.cpu_hist, plot_w, cpu_h, scale(smp.cpu_hist, (10, 25, 50, 100)), "blue", "%", hot=True)
        for i, pct in enumerate(r["cores"]):
            x = plot_w + 2 + (i // rows) * cell
            segs = [(x, f"{i:>2}", "dim")]
            if cell >= 14:
                segs += meter(x + 3, cell - 10, pct, "blue")
            segs.append((x + cell - 6, f"{pct:3.0f}%", "white"))
            body[i % rows] += segs
        temp = f"{r['temp']:.0f}°C   " if r["temp"] is not None else ""
        cpu = box("CPU", f"{r['cpu']:.0f}%   {temp}load " + " ".join(f"{v:.2f}" for v in r["load"]), body, width, "blue")

        # Memoria e rede, lado a lado
        left = (width - 1) // 2 if wide else width
        right = width - left - 1 if wide else width
        mem, swap, disk = r["mem"], r["swap"], r["disk"]
        used = mem.total - mem.available

        def usage(label, pct, amount, total, base, inner):
            text = f"{pct:3.0f}%  {human(amount)} / {human(total)}"
            bar_w = inner - 6 - 25
            return [(0, label, "white"), *meter(6, bar_w, pct, base), (inner - 24, text.rjust(24), "white")]

        body = graph(smp.mem_hist, left - 4, mid_h - 3, 100, "green", "%")
        body += [[], usage("RAM", mem.percent, used, mem.total, "green", left - 4),
                 usage("Swap", swap.percent, swap.used, swap.total, "green", left - 4)]
        memory = box("Memory", f"{human(used)} used   {human(mem.available)} free", body, left, "green")

        steps = [k * 1024 ** e for e in (1, 2, 3) for k in (10, 50, 100, 500)]
        body = []
        for label, hist, now, base, rows in (("↓ Download", smp.down_hist, r["down"], "blue", (mid_h - 1) // 2),
                                             ("↑ Upload", smp.up_hist, r["up"], "yellow", (mid_h - 2) // 2)):
            rate = human(now, "/s")
            body.append([(0, label, base), (right - 4 - len(rate), rate, "white")])
            body += graph(hist, right - 4, rows, scale(hist, steps), base)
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
    os.environ.setdefault("ESCDELAY", "25")
    try:
        curses.wrapper(lambda scr: App(scr).run())
    except KeyboardInterrupt:
        pass
