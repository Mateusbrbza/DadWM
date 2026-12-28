#!/usr/bin/python3
"""Painel de processos e recursos, somente leitura. Aberto por sysmon.sh."""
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
TABS = ("Processos", "Recursos")

# titulo, atributo, largura, ordem decrescente por padrao
COLUMNS = (
    ("PID", "pid", 8, False),
    ("Nome", "name", 0, False),
    ("Usuário", "user", 14, False),
    ("CPU %", "cpu", 8, True),
    ("Memória", "mem", 11, True),
)

Proc = namedtuple("Proc", "pid name user cpu mem")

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
                                    p.cpu_percent() / NCPU, max(0, m.rss - m.shared)))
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
        self.res = {
            "cpu": cpu, "cores": cores, "temp": temp, "load": os.getloadavg(),
            "mem": mem, "swap": psutil.swap_memory(), "disk": psutil.disk_usage("/"),
            "down": rate(net, last[1], "bytes_recv"), "up": rate(net, last[1], "bytes_sent"),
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
        self.draw_border(h, w)
        x = 2
        for i, name in enumerate(TABS):
            label = f"  {name}  "
            self.put(1, x, label, self.c("bg", "blue") | curses.A_BOLD if i == self.tab else self.c("dim", "alt"))
            x += len(label) + 1
        if self.sampler.error:
            self.put(3, 2, "Erro ao ler o sistema: " + self.sampler.error, self.c("red"))
        elif not self.sampler.version:
            self.put(3, 2, "Lendo...", self.c("dim"))
        elif self.tab == 0:
            self.draw_procs(h, w)
        else:
            self.draw_resources(h, w)
        self.draw_footer(h)
        self.scr.refresh()

    def draw_border(self, h, w):
        blue = self.c("blue")
        self.scr.attron(blue)
        self.scr.box()
        self.scr.attroff(blue)
        for y, x, ch in ((0, 0, "╭"), (0, w - 1, "╮"), (h - 1, 0, "╰"), (h - 1, w - 1, "╯")):
            self.scr.insstr(y, x, ch, blue) if x else self.scr.addstr(y, x, ch, blue)

    def draw_footer(self, h):
        if self.typing:
            self.put(h - 2, 2, f"/{self.query}█", self.c("yellow"))
            return
        if self.tab == 0:
            keys = "j/k mover   h/l ordenar   g/G início/fim   / buscar   tab recursos   q fechar"
        else:
            keys = "j/k rolar   tab processos   q fechar"
        self.put(h - 2, 2, keys, self.c("dim"))

    def draw_procs(self, h, w):
        rows = self.rows()
        self.page = max(1, h - 7)
        sel = self.index(rows)
        if self.selected is not None and (not rows or rows[sel].pid != self.selected):
            self.selected = None  # o processo terminou
        self.offset = min(max(self.offset, sel - self.page + 1), sel, max(0, len(rows) - self.page))
        info = f"{len(rows)} processos" + (f"  /{self.query}" if self.query else "")
        self.put(1, w - len(info) - 2, info, self.c("dim"))

        name_w = max(10, w - 4 - sum(c[2] for c in COLUMNS))

        def line(cells):
            out = ""
            for (_, attr, width, _), text in zip(COLUMNS, cells):
                width = width or name_w
                text = text[:width - 1]
                out += text.rjust(width) if attr in ("cpu", "mem") else text.ljust(width)
            return out

        x = 2
        for i, (title, attr, width, _) in enumerate(COLUMNS):
            width = width or name_w
            if i == self.sort:
                title += " ▼" if self.reverse else " ▲"
            self.put(3, x, title.rjust(width) if attr in ("cpu", "mem") else title.ljust(width),
                     self.c("blue") | curses.A_BOLD if i == self.sort else self.c("dim"))
            x += width
        for n, p in enumerate(rows[self.offset:self.offset + self.page]):
            attr = self.c("white")
            if self.offset + n == sel:
                attr = self.c("bg", "blue") | curses.A_BOLD
            elif p.cpu >= 25:
                attr = self.c("red")
            elif p.cpu >= 5:
                attr = self.c("yellow")
            self.put(4 + n, 2, line((str(p.pid), p.name, p.user, f"{p.cpu:.1f}", human(p.mem))), attr)

    def draw_resources(self, h, w):
        r = self.sampler.res
        inner = w - 4
        lines = []  # cada linha: lista de (x, texto, cor)

        def bar(pct, width):
            n = round(min(pct, 100) / 100 * width)
            return "━" * n, "━" * (width - n)

        def color(pct, base):
            return "red" if pct >= 85 else "yellow" if pct >= 60 else base

        def meter(label, pct, detail, base):
            full, empty = bar(pct, max(10, inner - 48))
            lines.append([(0, label, "white"), (10, full, color(pct, base)), (10 + len(full), empty, "track"),
                          (12 + len(full + empty), f"{pct:3.0f}%  {detail}", "white")])

        def graph(hist, base, height):
            vals = list(hist)[-inner:]
            for row in range(height - 1, -1, -1):
                text = "".join(BLOCKS[max(1 if row == 0 else 0, min(8, round(v / 100 * height * 8 - row * 8)))]
                               for v in vals)
                lines.append([(inner - len(text), text, base)])

        temp = f"   {r['temp']:.0f}°C" if r["temp"] is not None else ""
        lines.append([(0, "CPU", "blue"), (10, f"{r['cpu']:.0f}%{temp}   carga {r['load'][0]:.2f} "
                                              f"{r['load'][1]:.2f} {r['load'][2]:.2f}", "white")])
        graph(self.sampler.cpu_hist, "blue", 4)
        lines.append([])
        cols = 4
        cell = inner // cols
        for i in range(0, len(r["cores"]), cols):
            segs = []
            for j, pct in enumerate(r["cores"][i:i + cols]):
                full, empty = bar(pct, max(4, cell - 11))
                x = j * cell
                segs += [(x, f"{i + j:>2}", "dim"), (x + 3, full, color(pct, "blue")),
                         (x + 3 + len(full), empty, "track"), (x + 4 + len(full + empty), f"{pct:3.0f}%", "white")]
            lines.append(segs)
        lines.append([])
        mem, swap, disk = r["mem"], r["swap"], r["disk"]
        lines.append([(0, "Memória", "green"), (10, f"{mem.percent:.0f}%", "white")])
        graph(self.sampler.mem_hist, "green", 3)
        lines.append([])
        meter("RAM", mem.percent, f"{human(mem.total - mem.available)} de {human(mem.total)}", "green")
        meter("Swap", swap.percent, f"{human(swap.used)} de {human(swap.total)}", "green")
        meter("Disco /", disk.percent, f"{human(disk.used)} de {human(disk.total)}", "blue")
        lines.append([])
        lines.append([(0, "Rede", "white"), (10, f"↓ recebendo {human(r['down'], '/s'):<14}↑ enviando {human(r['up'], '/s')}", "blue")])
        lines.append([(0, "E/S disco", "white"),
                      (10, f"↓ leitura   {human(r['read'], '/s'):<14}↑ escrita  {human(r['write'], '/s')}", "blue")])

        view = h - 6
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
