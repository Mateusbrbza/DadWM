"""Shared look of the terminal panels (sysmon.py, bluetooth.py), in the tundra theme."""
import curses
import os

# tundra palette: name -> (hex, ANSI color if the terminal cannot redefine colors)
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


def box(title, info, body, width, color):
    head = f"╭─ {title} "
    tail = f" {info} ─╮" if info else "─╮"
    lines = [[(0, head[:3], "track"), (3, title, color), (len(head), "─" * (width - len(head) - len(tail)), "track"),
              (width - len(tail), tail[:-2], "white"), (width - 2, "─╮", "track")]]
    for segs in body:
        lines.append([(0, "│", "track"), *((x + 2, text, name) for x, text, name in segs), (width - 1, "│", "track")])
    lines.append([(0, "╰" + "─" * (width - 2) + "╯", "track")])
    return lines


class Panel:
    tabs = ()

    def __init__(self, scr):
        self.scr = scr
        self.tab = 0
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
        pairs = [(n, "bg") for n in PALETTE] + [("bg", "blue"), ("dim", "alt"), ("red", "alt")]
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

    def draw_tabs(self):
        x = 2
        for i, name in enumerate(self.tabs):
            label = f"  {name}  "
            self.put(1, x, label, self.c("bg", "blue") | curses.A_BOLD if i == self.tab else self.c("dim", "alt"))
            x += len(label) + 1


def run(app):
    os.environ.setdefault("ESCDELAY", "25")
    try:
        curses.wrapper(lambda scr: app(scr).run())
    except KeyboardInterrupt:
        pass
