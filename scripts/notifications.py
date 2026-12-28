#!/usr/bin/python3
"""Servico de notificacoes do WM: popups e a lista aberta pela barra. Aberto por notifications.sh.

Ocupa o lugar do dunst (org.freedesktop.Notifications). Um popup que some continua
na lista, e o aplicativo so e avisado do fim quando ela e apagada: por isso o clique
ainda funciona depois. Enquanto o Pomodoro do eww roda, nada aparece na tela, so na
lista. Os textos da tela sao em ingles.
"""
import ctypes
import html
import os
import re
import signal
import sys
import time

os.environ["GDK_BACKEND"] = "x11"

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango

NAME, PATH = "org.freedesktop.Notifications", "/org/freedesktop/Notifications"
CONTROL = "org.chadwm.Notifications"
WM_CLASS = "chadwm-notifications"  # tem regra de overlay no config.def.h e cantos no picom.conf
EWW_DIR = os.path.expanduser("~/.config/eww")
COUNT_FILE = os.path.join(GLib.get_user_runtime_dir(), "chadwm-notifications")  # lido pelo bar.sh

WIDTH, GAP, BORDER, TOP = 420, 10, 3, 61  # TOP: logo abaixo da barra
MAX_POPUPS, MAX_KEPT, ICON = 5, 100, 40
TIMEOUTS = {0: 5, 1: 8, 2: 0}  # segundos por urgencia; 0 = fica ate clicar
EXPIRED, DISMISSED, CLOSED = 1, 2, 3  # motivos do NotificationClosed

XML = f"""<node>
<interface name="{NAME}">
<method name="Notify"><arg type="s" direction="in"/><arg type="u" direction="in"/><arg type="s" direction="in"/>
<arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="as" direction="in"/>
<arg type="a{{sv}}" direction="in"/><arg type="i" direction="in"/><arg type="u" direction="out"/></method>
<method name="CloseNotification"><arg type="u" direction="in"/></method>
<method name="GetCapabilities"><arg type="as" direction="out"/></method>
<method name="GetServerInformation"><arg type="s" direction="out"/><arg type="s" direction="out"/>
<arg type="s" direction="out"/><arg type="s" direction="out"/></method>
<signal name="NotificationClosed"><arg type="u"/><arg type="u"/></signal>
<signal name="ActionInvoked"><arg type="u"/><arg type="s"/></signal>
</interface>
<interface name="{CONTROL}"><method name="Toggle"/></interface>
</node>"""

CSS = b"""
* { all: unset; font-family: "JetBrainsMono Nerd Font"; font-size: 13px; color: #ffffff; }
window { background-color: #111827; }
.popup { border: 3px solid #a5b4fc; border-radius: 12px; }
.popup.low { border-color: #3e4554; }
.popup.critical { border-color: #fca5a5; }
.header { padding: 16px 18px 10px 18px; }
.header label { font-size: 16px; font-weight: bold; }
.header .total { color: #a5b4fc; }
.dim { color: #9ca3af; font-size: 11px; }
.list { padding: 0 12px; }
.card { padding: 12px 14px; }
.popup .card { margin: 3px; padding: 9px 11px; }
.list .card { background-color: #1e2534; border-radius: 12px; margin-bottom: 8px; border: 1px solid #1e2534; }
.list .card.critical { border-color: #fca5a5; }
.list .card:hover { background-color: #2a3347; }
.popup .card:hover { background-color: #1e2534; border-radius: 9px; }
.app { color: #a5b4fc; font-size: 11px; font-weight: bold; }
.summary { font-weight: bold; }
.body { color: #d1d5db; }
button { background-color: #2f3747; border-radius: 8px; padding: 6px 12px; }
button:hover, .footer button:hover { background-color: #a5b4fc; }
button:hover label { color: #111827; }
.footer { padding: 12px; }
.footer button { background-color: #1e2534; padding: 10px; }
.footer button:disabled label { color: #6b7385; }
scrollbar { background-color: transparent; }
scrollbar slider { background-color: #3e4554; border-radius: 4px; min-width: 4px; min-height: 30px; }
"""


class ClientMessage(ctypes.Structure):
    _fields_ = [("type", ctypes.c_int), ("serial", ctypes.c_ulong), ("send_event", ctypes.c_int),
                ("display", ctypes.c_void_p), ("window", ctypes.c_ulong), ("message_type", ctypes.c_ulong),
                ("format", ctypes.c_int), ("data", ctypes.c_long * 5), ("pad", ctypes.c_long * 24)]


class Windows:
    """As janelas do WM, direto pelo Xlib: classe, processo e pedido de foco."""

    def __init__(self):
        self.x = x = ctypes.CDLL("libX11.so.6")
        ulong, ptr, num = ctypes.c_ulong, ctypes.c_void_p, ctypes.c_int
        x.XOpenDisplay.restype = ptr
        x.XDefaultRootWindow.argtypes, x.XDefaultRootWindow.restype = [ptr], ulong
        x.XInternAtom.argtypes, x.XInternAtom.restype = [ptr, ctypes.c_char_p, num], ulong
        x.XGetWindowProperty.argtypes = [ptr, ulong, ulong, ctypes.c_long, ctypes.c_long, num, ulong] + [ptr] * 5
        x.XSendEvent.argtypes = [ptr, ulong, num, ctypes.c_long, ptr]
        x.XFree.argtypes = x.XFlush.argtypes = [ptr]
        # uma janela pode fechar no meio da consulta; o padrao do Xlib seria encerrar o programa
        self.on_error = ctypes.CFUNCTYPE(num, ptr, ptr)(lambda *_: 0)
        x.XSetErrorHandler(self.on_error)
        self.display = x.XOpenDisplay(None)
        self.root = x.XDefaultRootWindow(self.display)

    def atom(self, name):
        return self.x.XInternAtom(self.display, name.encode(), False)

    def prop(self, window, name):
        """Texto em bytes, ou lista de numeros."""
        kind, size, n, left, data = (ctypes.c_ulong(), ctypes.c_int(), ctypes.c_ulong(), ctypes.c_ulong(),
                                     ctypes.c_void_p())
        failed = self.x.XGetWindowProperty(self.display, window, self.atom(name), 0, 4096, False, 0,
                                           *(ctypes.byref(v) for v in (kind, size, n, left, data)))
        if failed or not data.value:
            return b""
        if size.value == 32:
            value = list(ctypes.cast(data, ctypes.POINTER(ctypes.c_ulong))[:n.value])
        else:
            value = ctypes.string_at(data, n.value)
        self.x.XFree(data)
        return value

    def all(self):
        """(janela, classes, pid), das mais novas para as mais antigas."""
        for window in reversed(self.prop(self.root, "_NET_CLIENT_LIST")):
            classes = self.prop(window, "WM_CLASS").decode(errors="replace").lower().split("\0")
            if WM_CLASS not in classes:
                yield window, classes, (self.prop(window, "_NET_WM_PID") or [0])[0]

    def focus(self, window):
        event = ClientMessage(type=33, window=window, message_type=self.atom("_NET_ACTIVE_WINDOW"), format=32)
        event.data[0] = 2  # pedido do usuario: e o unico que o WM obedece
        self.x.XSendEvent(self.display, self.root, False, 1 << 19 | 1 << 20, ctypes.byref(event))
        self.x.XFlush(self.display)


def plain(text):
    """Tira as marcacoes que alguns aplicativos mandam mesmo sem serem pedidas."""
    return html.unescape(re.sub(r"</?(b|i|u|a|img)\b[^>]*>", "", text)).strip()


def ancestors(pid):
    """O processo e os pais dele, do mais proximo ao mais distante."""
    pids = []
    while pid > 1 and len(pids) < 20:
        pids.append(pid)
        try:
            with open(f"/proc/{pid}/stat") as f:
                pid = int(f.read().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
    return pids


def fit(pixbuf):
    size = max(pixbuf.get_width(), pixbuf.get_height())
    if size <= ICON:
        return pixbuf
    return pixbuf.scale_simple(max(1, pixbuf.get_width() * ICON // size), max(1, pixbuf.get_height() * ICON // size),
                               GdkPixbuf.InterpType.BILINEAR)


def pixbuf_from_data(value):
    w, h, stride, alpha, bits, channels = (value.get_child_value(i).unpack() for i in range(6))
    data = value.get_child_value(6).get_data_as_bytes()
    if bits != 8 or channels != (4 if alpha else 3) or not (0 < w <= 4096 and 0 < h <= 4096):
        return None
    if stride < w * channels or data.get_size() < stride * (h - 1) + w * channels:
        return None
    return GdkPixbuf.Pixbuf.new_from_bytes(data, GdkPixbuf.Colorspace.RGB, alpha, 8, w, h, stride).copy()


def pixbuf_from_name(name):
    """Arquivo ou nome de icone do tema."""
    if name.startswith("file://"):
        name = Gio.File.new_for_uri(name).get_path() or ""
    try:
        if name.startswith("/"):
            return GdkPixbuf.Pixbuf.new_from_file_at_size(name, ICON, ICON)
        if name:
            return Gtk.IconTheme.get_default().load_icon(name, ICON, Gtk.IconLookupFlags.FORCE_SIZE)
    except GLib.Error:
        pass
    return None


class Note:
    def __init__(self, nid, sender, params, pid):
        self.id, self.sender = nid, sender
        self.app, _, icon, summary, body, actions = (params.get_child_value(i).unpack() for i in range(6))
        self.expire = params.get_child_value(7).unpack()
        self.summary, self.body = plain(summary), plain(body)
        self.actions = dict(zip(actions[::2], actions[1::2]))
        self.time = time.time()
        self.live = True  # o aplicativo ainda responde aos cliques
        hints = params.get_child_value(6)

        def hint(name, default, types):
            value = hints.lookup_value(name, None)
            return value.unpack() if value and value.get_type_string() in types else default

        self.urgency = min(hint("urgency", 1, "yiu"), 2)
        self.transient = bool(hint("transient", False, "biuy"))
        self.desktop = hint("desktop-entry", "", "s").removesuffix(".desktop")
        self.pids = ancestors(hint("sender-pid", pid, "iuxt"))
        self.icon = self.load_icon(hints, hint, icon)

    def load_icon(self, hints, hint, icon):
        for key in ("image-data", "image_data", "icon_data"):
            value = hints.lookup_value(key, GLib.VariantType("(iiibiiay)"))
            pixbuf = pixbuf_from_data(value) if value else None
            if pixbuf:
                return fit(pixbuf)
        names = [hint("image-path", "", "s"), icon]
        for entry in (self.desktop, f"{self.app.lower()}_{self.app.lower()}", self.app.lower()):
            info = self.app_info(entry)
            if info and info.get_icon():
                names.append(info.get_icon().to_string())
        names += [self.app.lower(), "dialog-information"]
        return next((p for p in map(pixbuf_from_name, names) if p), None)

    @staticmethod
    def app_info(entry):
        try:
            return Gio.DesktopAppInfo.new(entry + ".desktop") if entry else None
        except TypeError:  # nao existe
            return None

    def age(self):
        minutes = int(time.time() - self.time) // 60
        if minutes < 1:
            return "now"
        return f"{minutes}m ago" if minutes < 60 else f"{minutes // 60}h ago" if minutes < 1440 else f"{minutes // 1440}d ago"

    def window(self, windows):
        """Janela de onde veio: pelo nome do aplicativo ou, na falta, pelo processo."""
        windows = list(windows.all())
        names = {n.lower() for n in (self.app, self.desktop, self.desktop.split(".")[-1], self.desktop.split("_")[0])}
        names = {re.sub(r"[^a-z0-9]", "", n) for n in names} - {""}

        def score(entry):
            if any(re.sub(r"[^a-z0-9]", "", c) in names for c in entry[1]):
                return 2
            return int(any(token in names for c in entry[1] for token in re.split(r"[^a-z0-9]+", c)))

        best = max(windows, key=score, default=None)
        if best and score(best):
            return best[0]
        return next((w for pid in self.pids for w, _, owner in windows if owner == pid), None)


def label(text, *classes, lines=1):
    w = Gtk.Label(label=text, xalign=0, ellipsize=Pango.EllipsizeMode.END, hexpand=True, max_width_chars=1)
    if lines > 1:
        w.set_line_wrap(True)
        w.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        w.set_lines(lines)
    for c in classes:
        w.get_style_context().add_class(c)
    return w


class Card(Gtk.EventBox):
    def __init__(self, note, server, lines):
        super().__init__(visible_window=False)
        self.note = note
        self.row = row = Gtk.Box(spacing=12)  # a EventBox ignora padding e margin do CSS
        ctx = row.get_style_context()
        ctx.add_class("card")
        if note.urgency == 2:
            ctx.add_class("critical")
        if note.icon:
            row.add(Gtk.Image(pixbuf=note.icon, valign=Gtk.Align.START))
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        top = Gtk.Box(spacing=8)
        top.add(label(note.app or "Unknown", "app"))
        self.age = Gtk.Label(label=note.age())
        self.age.get_style_context().add_class("dim")
        top.add(self.age)
        text.add(top)
        if note.summary:
            text.add(label(note.summary, "summary", lines=2))
        if note.body:
            text.add(label(note.body, "body", lines=lines))
        extra = [(k, v) for k, v in note.actions.items() if k != "default" and v][:3]
        if extra and note.live:
            buttons = Gtk.Box(spacing=8, margin_top=6)
            for key, name in extra:
                b = Gtk.Button(label=name)
                b.connect("clicked", lambda _, k=key: server.open(note, k))
                buttons.add(b)
            text.add(buttons)
        row.pack_start(text, True, True, 0)
        self.add(row)
        self.add_events(Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.hover = False
        self.connect("enter-notify-event", self.on_hover, True)
        self.connect("leave-notify-event", self.on_hover, False)
        self.connect("button-release-event", self.on_click, server)

    def on_hover(self, _, event, inside):
        if event.detail == Gdk.NotifyType.INFERIOR:
            return
        self.hover = inside
        if inside:
            self.row.set_state_flags(Gtk.StateFlags.PRELIGHT, False)
        else:
            self.row.unset_state_flags(Gtk.StateFlags.PRELIGHT)

    def on_click(self, _, event, server):
        if event.button == 1:
            server.open(self.note)
        elif event.button == 3:
            server.remove(self.note)
        return True


class Popup(Gtk.Window):
    def __init__(self, note, server):
        super().__init__(type=Gtk.WindowType.POPUP)
        self.note, self.server, self.timer = note, server, 0
        ctx = self.get_style_context()
        ctx.add_class("popup")
        ctx.add_class(("low", "normal", "critical")[note.urgency])
        self.card = Card(note, server, 4)
        self.add(self.card)
        self.set_size_request(WIDTH, -1)
        self.card.show_all()
        seconds = note.expire / 1000 if note.expire >= 0 else TIMEOUTS[note.urgency]
        if seconds:
            self.timer = GLib.timeout_add(int(max(seconds, 1) * 1000), self.expire)
        self.connect("destroy", self.on_destroy)

    def expire(self):
        if self.card.hover:  # nao some embaixo do mouse
            self.timer = GLib.timeout_add(1500, self.expire)
            return False
        self.timer = 0
        self.server.hide_popup(self.note)
        if self.note.transient:
            self.server.remove(self.note, EXPIRED)
        return False

    def on_destroy(self, _):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0


class Center(Gtk.Window):
    """A lista, na direita da tela. O WM a mantem na frente e a fecha ao clicar fora."""

    def __init__(self, server):
        super().__init__(title="Notifications", decorated=False, skip_taskbar_hint=True)
        self.server = server
        area = work_area()
        self.set_default_size(WIDTH, area.height - TOP - GAP - 2 * BORDER)
        self.move(area.x + area.width - WIDTH - 2 * BORDER - GAP, area.y + TOP)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        header = Gtk.Box()
        header.get_style_context().add_class("header")
        header.add(label("Notifications", "title"))
        self.total = Gtk.Label()
        self.total.get_style_context().add_class("total")
        header.add(self.total)
        box.add(header)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.list.get_style_context().add_class("list")
        self.empty = Gtk.Label(label="No notifications", margin_top=40, no_show_all=True)
        self.empty.get_style_context().add_class("dim")
        self.list.add(self.empty)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        scroll.add(self.list)
        box.add(scroll)
        footer = Gtk.Box()
        footer.get_style_context().add_class("footer")
        self.clear = Gtk.Button(label="Clear all", hexpand=True)
        self.clear.connect("clicked", lambda _: server.clear())
        footer.add(self.clear)
        box.add(footer)
        self.add(box)
        self.cards = {}
        for note in server.notes.values():
            self.put(note)
        self.refresh()
        self.connect("key-press-event", self.on_key)
        self.connect("destroy", server.on_center_closed)
        self.ticker = GLib.timeout_add_seconds(30, self.tick)
        self.show_all()

    def put(self, note):
        """Mais novas em cima."""
        self.drop(note)
        card = self.cards[note.id] = Card(note, self.server, 8)
        self.list.pack_start(card, False, False, 0)
        self.list.reorder_child(card, 0)
        card.show_all()

    def drop(self, note):
        card = self.cards.pop(note.id, None)
        if card:
            card.destroy()

    def refresh(self):
        n = len(self.cards)
        self.total.set_text(str(n) if n else "")
        self.clear.set_sensitive(n > 0)
        self.empty.set_visible(n == 0)

    def tick(self):
        for card in self.cards.values():
            card.age.set_text(card.note.age())
        return True

    def on_key(self, _, event):
        if event.keyval in (Gdk.KEY_Escape, Gdk.KEY_q):
            self.destroy()
        return True


def work_area():
    display = Gdk.Display.get_default()
    _, x, y = display.get_default_seat().get_pointer().get_position()
    return display.get_monitor_at_point(x, y).get_geometry()


class Server:
    def __init__(self):
        self.bus = None
        self.windows = Windows()
        self.notes = {}  # id -> Note, da mais antiga para a mais nova
        self.popups = {}  # id -> Popup
        self.center, self.center_closed = None, 0
        self.last_id = 0
        self.held, self.watch = 0, 0  # guardadas durante o Pomodoro

    # --- D-Bus -----------------------------------------------------------
    def on_bus(self, bus, _name):
        self.bus = bus
        for iface in Gio.DBusNodeInfo.new_for_xml(XML).interfaces:
            bus.register_object(PATH, iface, self.on_call, None, None)

    def on_call(self, _bus, sender, _path, _iface, method, params, call):
        if method == "Notify":
            call.return_value(GLib.Variant("(u)", (self.notify(sender, params),)))
        elif method == "CloseNotification":
            call.return_value(None)
            self.close(params.unpack()[0])
        elif method == "GetCapabilities":
            call.return_value(GLib.Variant("(as)", (["actions", "body", "icon-static", "persistence"],)))
        elif method == "GetServerInformation":
            call.return_value(GLib.Variant("(ssss)", ("chadwm", "dadwm", "1.0", "1.2")))
        elif method == "Toggle":
            call.return_value(None)
            self.toggle()

    def signal(self, note, name, args):
        if note.live and note.sender:
            self.bus.emit_signal(note.sender, PATH, NAME, name, args)

    def sender_pid(self, sender):
        try:
            return self.bus.call_sync("org.freedesktop.DBus", "/", "org.freedesktop.DBus", "GetConnectionUnixProcessID",
                                      GLib.Variant("(s)", (sender,)), None, Gio.DBusCallFlags.NONE, 500, None).unpack()[0]
        except GLib.Error:
            return 0

    def notify(self, sender, params):
        nid = params.get_child_value(1).unpack()
        if nid not in self.notes:
            self.last_id += 1
            nid = self.last_id
        old = self.notes.pop(nid, None)
        note = Note(nid, sender, params, self.sender_pid(sender))
        self.notes[nid] = note
        for extra in list(self.notes.values())[:-MAX_KEPT]:
            self.remove(extra, EXPIRED)
        self.changed(note)
        if self.center:
            self.hide_popup(note)
        else:
            self.pomodoro(lambda active: self.present(note, active, bool(old)))
        return nid

    def close(self, nid):
        """O aplicativo encerrou a notificacao: sai da tela, mas continua na lista."""
        note = self.notes.get(nid)
        if note:
            self.hide_popup(note)
            self.signal(note, "NotificationClosed", GLib.Variant("(uu)", (nid, CLOSED)))
            note.live = False
            if note.transient:
                self.remove(note)

    # --- Pomodoro --------------------------------------------------------
    def pomodoro(self, done):
        """done(True) se o timer do menu estiver rodando. Sem resposta do eww, mostra normalmente."""
        try:
            proc = Gio.Subprocess.new(["eww", "-c", EWW_DIR, "get", "timer"],
                                      Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE)
        except GLib.Error:
            done(False)
            return
        limit = [GLib.timeout_add(1000, lambda: (limit.clear(), proc.force_exit()) and False)]

        def finish(_, result):
            if limit:
                GLib.source_remove(limit[0])
            try:
                out = proc.communicate_utf8_finish(result)[1] or ""
            except GLib.Error:
                out = ""
            done(out.strip() == "true")
        proc.communicate_utf8_async(None, None, finish)

    def present(self, note, active, replaced):
        if self.notes.get(note.id) is not note or self.center:
            return
        if active:
            self.hide_popup(note)
            self.held += not replaced
            if not self.watch:
                self.watch = GLib.timeout_add_seconds(2, lambda: self.pomodoro(self.check_end) or True)
        else:
            self.show_popup(note)

    def check_end(self, active):
        if active or not self.watch:
            return
        GLib.source_remove(self.watch)
        self.watch = 0
        n, self.held = min(self.held, len(self.notes)), 0
        if n and not self.center:
            text = f"{n} notification{'s' if n > 1 else ''} while you were focusing"
            params = GLib.Variant("(susssasa{sv}i)", ("Pomodoro", 0, "alarm-symbolic", text, "Click to see",
                                                      [], {}, -1))
            note = Note(0, None, params, 0)  # id 0: so um aviso, nao entra na lista
            self.show_popup(note)

    # --- acoes -----------------------------------------------------------
    def open(self, note, action="default"):
        if note.id == 0:
            self.hide_popup(note)
            self.toggle()
            return
        window = note.window(self.windows)
        if self.center:
            self.center.destroy()
        invoked = action in note.actions and note.live
        if invoked:
            self.signal(note, "ActionInvoked", GLib.Variant("(us)", (note.id, action)))
        self.remove(note)
        Gdk.Display.get_default().sync()  # a lista precisa sair antes: ela prende o foco
        if window:
            self.windows.focus(window)
        elif not invoked:
            info = note.app_info(note.desktop)
            if info:
                try:
                    info.launch([], None)
                except GLib.Error as e:
                    print("notifications:", e.message, file=sys.stderr)

    def remove(self, note, reason=DISMISSED):
        self.hide_popup(note)
        if self.notes.pop(note.id, None):
            self.signal(note, "NotificationClosed", GLib.Variant("(uu)", (note.id, reason)))
            self.changed()
            if self.center:
                self.center.drop(note)
                self.center.refresh()

    def clear(self):
        for note in list(self.notes.values()):
            self.remove(note)

    def changed(self, added=None):
        self.save_count()
        if added and self.center:
            self.center.put(added)
            self.center.refresh()

    def save_count(self):
        try:
            with open(COUNT_FILE + ".tmp", "w") as f:
                f.write(f"{len(self.notes)}\n")
            os.replace(COUNT_FILE + ".tmp", COUNT_FILE)
        except OSError as e:
            print("notifications:", e, file=sys.stderr)

    # --- tela ------------------------------------------------------------
    def toggle(self):
        if self.center:
            self.center.destroy()
        # o proprio clique na barra ja fecha a lista pelo WM; nao reabre em seguida
        elif time.monotonic() - self.center_closed > 0.4:
            for popup in list(self.popups.values()):
                self.hide_popup(popup.note)
            self.center = Center(self)
            self.center.present()

    def on_center_closed(self, center):
        GLib.source_remove(center.ticker)
        self.center, self.center_closed = None, time.monotonic()

    def show_popup(self, note):
        self.hide_popup(note)
        self.popups[note.id] = Popup(note, self)
        while len(self.popups) > MAX_POPUPS:
            self.hide_popup(next(iter(self.popups.values())).note)
        self.place_popups()

    def hide_popup(self, note):
        popup = self.popups.pop(note.id, None)
        if popup:
            popup.destroy()
            self.place_popups()

    def place_popups(self):
        area = work_area()
        y = area.y + TOP
        for popup in reversed(self.popups.values()):
            popup.move(area.x + area.width - WIDTH - GAP, y)
            popup.show()
            y += popup.get_preferred_height_for_width(WIDTH)[1] + GAP


def main():
    GLib.set_prgname(WM_CLASS)
    Gdk.set_program_class(WM_CLASS)
    if not Gtk.init_check()[0]:
        sys.exit("notifications: sem acesso a tela")
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    status = []

    def lost(*_):
        print("notifications: outro programa ja cuida das notificacoes", file=sys.stderr)
        status.append(1)
        Gtk.main_quit()

    server = Server()
    Gio.bus_own_name(Gio.BusType.SESSION, NAME, Gio.BusNameOwnerFlags.NONE, server.on_bus,
                     lambda *_: server.save_count(), lost)
    for sig in (signal.SIGTERM, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sig, Gtk.main_quit)
    Gtk.main()
    sys.exit(1 if status else 0)


if __name__ == "__main__":
    main()
