#!/usr/bin/python3
"""Campo de senha da tela de bloqueio (modulo do xsecurelock, que exige o prefixo auth_).

So cuida da tela: quem confere a senha e o authproto_pam, do proprio xsecurelock.
Sair com 0 desbloqueia, e isso so acontece quando o authproto sai com 0. Qualquer
erro aqui sai com outro valor e a tela continua bloqueada.

  auth_pill.py --check              confere se as dependencias carregam
  auth_pill.py --idle FUNDO SAIDA   desenha o campo vazio sobre a imagem de fundo
"""
import codecs
import math
import os
import select
import subprocess
import sys
import time

import cairo

W, H = 460, 90  # area redesenhada, no centro do monitor
PILL_W, PILL_H = 380, 60
MAX_DOTS = 16
IDLE_TIMEOUT = 60
PLACEHOLDER = "Digite sua senha"
AUTHPROTO = os.environ.get("XSECURELOCK_AUTHPROTO") or "/usr/libexec/xsecurelock/authproto_pam"

BG, BLUE, WHITE, DIM, YELLOW, RED = ("#111827", "#a5b4fc", "#ffffff", "#9ca3af", "#e8d4b0", "#fca5a5")


def rgb(color):
    return [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def draw_pill(cr, cx, cy, border=BLUE, dots=0, text="", text_color=DIM):
    r = PILL_H / 2
    x, y = cx - PILL_W / 2, cy - r
    cr.new_path()
    cr.arc(x + r, cy, r, math.pi / 2, 3 * math.pi / 2)
    cr.arc(x + PILL_W - r, cy, r, -math.pi / 2, math.pi / 2)
    cr.close_path()
    cr.set_source_rgba(*rgb(BG), 0.9)
    cr.fill_preserve()
    cr.set_source_rgb(*rgb(border))
    cr.set_line_width(3)
    cr.stroke()
    if dots:
        n = min(dots, MAX_DOTS)
        cr.set_source_rgb(*rgb(WHITE))
        for i in range(n):
            cr.arc(cx + (i - (n - 1) / 2) * 19, cy, 5.5, 0, 2 * math.pi)
            cr.fill()
    elif text:
        cr.select_font_face("JetBrainsMono Nerd Font", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(18)
        cr.set_source_rgb(*rgb(text_color))
        ext = cr.text_extents(text)
        fe = cr.font_extents()
        cr.move_to(cx - ext.x_advance / 2, cy + (fe[0] - fe[1]) / 2)
        cr.show_text(text)


class AuthProto:
    """Conversa com o authproto: pacotes "<tipo> <tamanho>\\n<texto>\\n"."""

    def __init__(self):
        self.proc = subprocess.Popen([AUTHPROTO], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.fd = self.proc.stdout.fileno()
        self.buf = b""

    def read(self):
        """Pacotes recebidos, ou None quando o authproto fecha a saida."""
        data = os.read(self.fd, 4096)
        if not data:
            return None
        self.buf += data
        out = []
        while b"\n" in self.buf:
            head, rest = self.buf.split(b"\n", 1)
            kind, size = head.split(b" ")
            size = int(size)
            if len(rest) < size + 1:
                break
            out.append((kind.decode(), rest[:size].decode(errors="replace")))
            self.buf = rest[size + 1:]
        return out

    def send(self, kind, text=""):
        data = text.encode()
        self.proc.stdin.write(b"%s %d\n%s\n" % (kind.encode(), len(data), data))
        self.proc.stdin.flush()

    def close(self):
        self.proc.stdin.close()
        self.proc.terminate()
        self.proc.wait()


class Screen:
    def __init__(self):
        from gi.repository import Gdk, GdkX11, GLib
        self.Gdk, self.GLib = Gdk, GLib
        self.display = Gdk.Display.get_default()
        _, px, py = self.display.get_default_seat().get_pointer().get_position()
        geo = self.display.get_monitor_at_point(px, py).get_geometry()
        self.win = GdkX11.X11Window.foreign_new_for_display(self.display, int(os.environ["XSCREENSAVER_WINDOW"]))
        # recorta do fundo o pedaco que fica atras do campo, para as curvas nao terem serrilhado
        self.back = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        cr = cairo.Context(self.back)
        cr.set_source_rgb(*rgb(BG))
        cr.paint()
        try:
            image = cairo.ImageSurface.create_from_png(
                os.path.join(os.environ["LOCK_CACHE"], f"lock-{geo.width}x{geo.height}.png"))
            cr.set_source_surface(image, -(geo.width - W) // 2, -(geo.height - H) // 2)
            cr.paint()
        except (KeyError, OSError, cairo.Error):
            pass
        self.win.move_resize(geo.x + (geo.width - W) // 2, geo.y + (geo.height - H) // 2, W, H)
        self.shown = False

    def caps_lock(self):
        while self.GLib.MainContext.default().iteration(False):
            pass
        return self.Gdk.Keymap.get_for_display(self.display).get_caps_lock_state()

    def draw(self, **state):
        frame = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        cr = cairo.Context(frame)
        cr.set_source_surface(self.back)
        cr.paint()
        draw_pill(cr, W / 2, H / 2, **state)
        if not self.shown:
            self.win.show()
            self.shown = True
        cr = self.Gdk.cairo_create(self.win)
        cr.set_source_surface(frame)
        cr.paint()
        del cr
        self.display.flush()


def authenticate():
    screen = Screen()
    proto = AuthProto()
    decoder = codecs.getincrementaldecoder("utf-8")("ignore")
    password, message = "", ""
    prompt = None       # tipo do pedido em aberto ("P" ou "U")
    checking = False    # senha enviada, esperando resposta
    enter = False       # Enter apertado antes de o authproto pedir a senha
    last_input = time.monotonic()
    try:
        while True:
            if enter and prompt:
                proto.send(prompt.lower(), password)
                password, message, prompt, enter, checking = "", "", None, False, True

            if checking:
                screen.draw(border=YELLOW, text="Verificando...")
            elif screen.caps_lock():
                screen.draw(border=YELLOW, dots=len(password), text=message or "Caps Lock ativado", text_color=YELLOW)
            elif message and not password:
                screen.draw(border=RED, text=message, text_color=RED)
            else:
                screen.draw(dots=len(password), text=PLACEHOLDER)

            ready = select.select([0, proto.fd], [], [], 0.3)[0]

            if proto.fd in ready:
                packets = proto.read()
                if packets is None:
                    if proto.proc.wait() == 0:
                        return True
                    message = message or "Senha incorreta"
                    checking, prompt = False, None
                    time.sleep(0.3)  # nao gira sem parar se o authproto quebrar
                    proto = AuthProto()
                    continue
                for kind, text in packets:
                    if kind in "PU":
                        if checking:
                            message = message or "Senha incorreta"
                        prompt, checking = kind, False
                    elif kind == "e":
                        message = text.strip()[:32]

            if 0 in ready:
                data = os.read(0, 64)
                if not data:
                    return False
                last_input = time.monotonic()
                for ch in decoder.decode(data):
                    if ch == "\x1b":
                        return False
                    if ch in "\r\n":
                        enter = enter or bool(password) and not checking
                    elif ch in "\b\x7f":
                        password = password[:-1]
                    elif ch in "\x01\x15":  # Ctrl+A, Ctrl+U: limpa
                        password = ""
                    elif ch.isprintable() and not enter and len(password) < 512:
                        password += ch
            elif not checking and time.monotonic() - last_input > IDLE_TIMEOUT:
                return False
    finally:
        proto.close()


def main():
    if sys.argv[1:2] == ["--idle"]:
        image = cairo.ImageSurface.create_from_png(sys.argv[2])
        draw_pill(cairo.Context(image), image.get_width() / 2, image.get_height() / 2, text=PLACEHOLDER)
        image.write_to_png(sys.argv[3])
        return 0
    os.environ["GDK_SCALE"] = "1"
    os.environ["GDK_BACKEND"] = "x11"
    import gi
    gi.require_version("Gdk", "3.0")
    gi.require_version("GdkX11", "3.0")
    gi.require_foreign("cairo")
    from gi.repository import Gdk, GdkX11  # noqa: F401
    if sys.argv[1:2] == ["--check"]:
        return 0 if Gdk.Display.get_default() and os.access(AUTHPROTO, os.X_OK) else 1
    return 0 if authenticate() is True else 1


if __name__ == "__main__":
    sys.exit(main())
