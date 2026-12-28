#!/usr/bin/python3
"""Painel de Bluetooth: conectar, desconectar, parear e esquecer dispositivos.

Aberto por bluetooth.sh. Fala direto com o BlueZ por D-Bus. Os textos da tela sao
em ingles.
"""
import curses
import time

from gi.repository import Gio, GLib

from panel import Panel, run

BLUEZ = "org.bluez"
ADAPTER, DEVICE, BATTERY = "org.bluez.Adapter1", "org.bluez.Device1", "org.bluez.Battery1"
AGENT_PATH = "/dadwm/agent"
REFRESH = 0.5  # segundos, no minimo, entre leituras; a busca gera muitos sinais

KINDS = {  # Icon do BlueZ -> (icone, nome)
    "audio-headset": ("󰋎", "Headset"), "audio-headphones": ("󰋋", "Headphones"), "audio-card": ("󰓃", "Speaker"),
    "phone": ("󰏲", "Phone"), "computer": ("󰟀", "Computer"), "input-keyboard": ("󰌌", "Keyboard"),
    "input-mouse": ("󰍽", "Mouse"), "input-tablet": ("󰓶", "Tablet"), "input-gaming": ("󰊴", "Controller"),
}

ERRORS = (  # trecho do erro do BlueZ -> texto na tela
    ("page-timeout", "device not responding. Is it on and in range?"),
    ("host-down", "device not responding. Is it on and in range?"),
    ("br-connection-canceled", "canceled"),
    ("profile-unavailable", "no usable profile. Is the audio service running?"),
    ("AuthenticationFailed", "pairing was refused"),
    ("AuthenticationRejected", "pairing was refused"),
    ("AuthenticationCanceled", "pairing canceled"),
    ("AuthenticationTimeout", "pairing timed out"),
    ("InProgress", "already in progress"),
    ("NotReady", "Bluetooth is off"),
    ("Blocked", "Bluetooth is blocked (rfkill)"),
    ("Timeout", "timed out"),
)

AGENT_XML = """<node><interface name="org.bluez.Agent1">
<method name="Release"/><method name="Cancel"/>
<method name="RequestPinCode"><arg type="o" direction="in"/><arg type="s" direction="out"/></method>
<method name="DisplayPinCode"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
<method name="RequestPasskey"><arg type="o" direction="in"/><arg type="u" direction="out"/></method>
<method name="DisplayPasskey"><arg type="o" direction="in"/><arg type="u" direction="in"/>
<arg type="q" direction="in"/></method>
<method name="RequestConfirmation"><arg type="o" direction="in"/><arg type="u" direction="in"/></method>
<method name="RequestAuthorization"><arg type="o" direction="in"/></method>
<method name="AuthorizeService"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
</interface></node>"""


class Bluez:
    """Estado do BlueZ, atualizado pelos sinais dele."""

    def __init__(self):
        self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
        self.adapter, self.adapter_path = None, None
        self.devices = {}
        self.loaded = False
        self.error = None
        self.stale, self.reading, self.last = True, False, 0
        self.bus.signal_subscribe(BLUEZ, None, None, None, None, Gio.DBusSignalFlags.NONE, self.on_signal)

    def on_signal(self, *_):
        self.stale = True

    def poll(self):
        """Processa o que chegou do D-Bus; nunca bloqueia."""
        while GLib.MainContext.default().iteration(False):
            pass
        if self.stale and not self.reading and time.monotonic() - self.last > REFRESH:
            self.stale, self.reading, self.last = False, True, time.monotonic()
            self.call("/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects", None, self.on_objects)

    def call(self, path, iface, method, args=None, done=None, timeout=5):
        """done(resultado, erro) e chamado depois, dentro de poll()."""
        def finish(bus, res):
            try:
                result, error = bus.call_finish(res).unpack(), None
            except GLib.Error as e:
                result, error = None, e.message
            if done:
                done(result, error)
        self.bus.call(BLUEZ, path, iface, method, args, None, Gio.DBusCallFlags.NONE, timeout * 1000, None, finish)

    def set(self, path, iface, prop, value, done=None):
        self.call(path, "org.freedesktop.DBus.Properties", "Set", GLib.Variant("(ssv)", (iface, prop, value)), done)

    def on_objects(self, result, error):
        self.reading, self.loaded, self.error = False, True, error
        if error:
            self.adapter, self.devices, self.stale = None, {}, True
            return
        objects = result[0]
        adapters = sorted(p for p, i in objects.items() if ADAPTER in i)
        # com mais de um adaptador, prefere um que esteja ligado
        self.adapter_path = next((p for p in adapters if objects[p][ADAPTER]["Powered"]), adapters[0] if adapters else None)
        self.adapter = objects[self.adapter_path][ADAPTER] if adapters else None
        self.devices = {}
        for path, ifaces in objects.items():
            if DEVICE in ifaces and ifaces[DEVICE].get("Adapter") == self.adapter_path:
                self.devices[path] = dict(ifaces[DEVICE], path=path, Battery=ifaces.get(BATTERY, {}).get("Percentage"))


class App(Panel):
    tabs = ("Devices", "Nearby")

    def __init__(self, scr):
        super().__init__(scr)
        self.bz = Bluez()
        self.selected = None  # caminho do dispositivo no BlueZ
        self.offset = 0
        self.busy = {}  # caminho -> "Connecting..."
        self.message, self.message_color = "", "dim"
        self.ask = None  # pergunta na tela: dict com text, yes(valor), no() e input
        self.scanning = False
        self.start_agent()

    def say(self, text, color="dim"):
        self.message, self.message_color = text, color

    # --- dados -----------------------------------------------------------
    def rows(self):
        devices = self.bz.devices.values()
        if self.tab == 0:
            rows = [d for d in devices if d["Paired"] or d["Connected"]]
            return sorted(rows, key=lambda d: (not d["Connected"], d["Alias"].lower()))
        # sem nome, o BlueZ usa o endereco como Alias; esses so poluem a lista
        rows = [d for d in devices if not d["Paired"] and not d["Connected"] and d.get("Name")
                and ("RSSI" in d or d["path"] in self.busy)]
        return sorted(rows, key=lambda d: d["Alias"].lower())

    def index(self, rows):
        return next((i for i, d in enumerate(rows) if d["path"] == self.selected), 0)

    # --- acoes -----------------------------------------------------------
    def act(self, dev, label, method, ok, timeout=40, then=None):
        path, name = dev["path"], dev["Alias"]
        self.busy[path] = label
        self.say("")

        def done(_, error):
            self.busy.pop(path, None)
            self.bz.stale = True
            if error:
                self.ask = None
                reason = next((text for key, text in ERRORS if key.lower() in error.lower()), error.split(": ")[-1])
                self.say(f"{name}: {reason}", "red")
            else:
                self.say(f"{name}: {ok}", "green")
                if then:
                    then()
        self.bz.call(path, DEVICE, method, None, done, timeout)

    def connect(self, dev):
        self.act(dev, "Connecting...", "Connect", "connected")

    def pair(self, dev):
        def paired():
            self.ask = None
            self.tab, self.selected = 0, dev["path"]
            self.scan(False)
            # confiavel: pode se reconectar sozinho, sem perguntar
            self.bz.set(dev["path"], DEVICE, "Trusted", GLib.Variant("b", True))
            self.connect(dev)
        self.act(dev, "Pairing...", "Pair", "paired", 60, paired)

    def forget(self, dev):
        def yes(_):
            self.bz.call(self.bz.adapter_path, ADAPTER, "RemoveDevice", GLib.Variant("(o)", (dev["path"],)),
                         lambda _, e: self.say(f"{dev['Alias']}: {e or 'removed'}", "red" if e else "green"))
        self.ask = {"text": f"Forget {dev['Alias']}? You will need to pair it again.", "yes": yes, "no": lambda: None}

    def power(self):
        on = not self.bz.adapter["Powered"]
        self.say("")
        if not on:
            self.scanning, self.tab, self.selected = False, 0, None

        def done(_, error):
            self.bz.stale = True
            if error:
                self.say("Could not change the power state: " + next(
                    (text for key, text in ERRORS if key.lower() in error.lower()), error.split(": ")[-1]), "red")
        self.bz.set(self.bz.adapter_path, ADAPTER, "Powered", GLib.Variant("b", on), done)

    def scan(self, on):
        """O BlueZ tambem encerra a busca sozinho quando o painel fecha."""
        if on == self.scanning or not self.bz.adapter:
            return
        self.scanning = on

        def done(_, error):
            if error and on:
                self.scanning = False
                self.say("Could not search for devices: " + error.split(": ")[-1], "red")
        self.bz.call(self.bz.adapter_path, ADAPTER, "StartDiscovery" if on else "StopDiscovery", None, done)

    # --- pareamento: o BlueZ faz as perguntas a este agente ---------------
    def start_agent(self):
        info = Gio.DBusNodeInfo.new_for_xml(AGENT_XML).interfaces[0]
        self.bz.bus.register_object(AGENT_PATH, info, self.on_agent, None, None)
        self.bz.call("/org/bluez", "org.bluez.AgentManager1", "RegisterAgent",
                     GLib.Variant("(os)", (AGENT_PATH, "KeyboardDisplay")))

    def on_agent(self, _bus, sender, _path, _iface, method, params, call):
        args = params.unpack()
        if method in ("Release", "Cancel"):
            self.ask = None
            call.return_value(None)
            return
        dev = self.bz.devices.get(args[0], {})
        name = dev.get("Alias", "device")

        def reject():
            call.return_dbus_error("org.bluez.Error.Rejected", "Rejected")

        if self.busy.get(args[0]) is None:
            reject()  # so responde ao que foi pedido neste painel
        elif method in ("DisplayPinCode", "DisplayPasskey"):
            code = args[1] if method == "DisplayPinCode" else f"{args[1]:06d}"
            self.say(f"Type {code} on {name}, then press Enter there", "yellow")
            call.return_value(None)
        elif method == "RequestConfirmation":
            self.ask = {"text": f"Does {name} show the code {args[1]:06d}?",
                        "yes": lambda _: call.return_value(None), "no": reject}
        elif method == "RequestPinCode":
            self.ask = {"text": f"PIN for {name}:", "input": "", "no": reject,
                        "yes": lambda v: call.return_value(GLib.Variant("(s)", (v,)))}
        elif method == "RequestPasskey":
            self.ask = {"text": f"Code shown on {name}:", "input": "", "no": reject,
                        "yes": lambda v: call.return_value(GLib.Variant("(u)", (int(v),))) if v.isdigit() else reject()}
        else:  # RequestAuthorization, AuthorizeService
            call.return_value(None)

    # --- teclado ---------------------------------------------------------
    def key(self, k):
        """Devolve False para fechar."""
        if self.ask:
            self.key_ask(k)
            return True
        if k in ("q", "\x1b"):
            return False
        if k == "p" and self.bz.adapter:
            self.power()
        if not self.bz.adapter or not self.bz.adapter["Powered"]:
            return True
        if k in ("\t", curses.KEY_BTAB):
            self.tab, self.selected, self.offset = 1 - self.tab, None, 0
            self.say("")
            self.scan(self.tab == 1)
            return True
        rows = self.rows()
        if not rows:
            return True
        i = self.index(rows)
        moves = {"j": 1, curses.KEY_DOWN: 1, "k": -1, curses.KEY_UP: -1, "g": -10**6, "G": 10**6}
        if k in moves:
            self.selected = rows[min(max(i + moves[k], 0), len(rows) - 1)]["path"]
            return True
        dev = rows[i]
        if dev["path"] in self.busy:
            return True
        if k in ("\n", "\r"):
            self.selected = dev["path"]
            if self.tab == 1:
                self.pair(dev)
            elif dev["Connected"]:
                self.act(dev, "Disconnecting...", "Disconnect", "disconnected")
            else:
                self.connect(dev)
        elif k == "x" and self.tab == 0:
            self.forget(dev)
        return True

    def key_ask(self, k):
        ask = self.ask
        if k == "\x1b" or ("input" not in ask and k in ("n", "q")):
            self.ask = None
            ask["no"]()
        elif "input" not in ask:
            if k == "y":
                self.ask = None
                ask["yes"](None)
        elif k in ("\n", "\r"):
            if ask["input"]:
                self.ask = None
                ask["yes"](ask["input"])
        elif k in ("\x7f", "\b", curses.KEY_BACKSPACE):
            ask["input"] = ask["input"][:-1]
        elif isinstance(k, str) and k.isprintable() and len(ask["input"]) < 16:
            ask["input"] += k

    # --- tela ------------------------------------------------------------
    def draw(self):
        self.scr.erase()
        h, w = self.scr.getmaxyx()
        self.draw_tabs()
        adapter = self.bz.adapter
        on = bool(adapter and adapter["Powered"])
        if adapter:
            state = "󰂯 on" if on else "󰂲 off"
            self.put(1, w - len(state) - 2, state, self.c("blue" if on else "dim"))
        if self.bz.error:
            self.put(3, 2, "Bluetooth service is not available", self.c("red"))
            self.put(4, 2, self.bz.error, self.c("dim"))
        elif not self.bz.loaded:
            self.put(3, 2, "Loading...", self.c("dim"))
        elif not adapter:
            self.put(3, 2, "No Bluetooth adapter found", self.c("dim"))
        elif not on:
            self.put(3, 2, "Bluetooth is off. Press p to turn it on.", self.c("dim"))
        else:
            self.draw_devices(h, w)

        if self.ask:
            typed = f" {self.ask['input']}█" if "input" in self.ask else ""
            self.put(h - 4, 2, self.ask["text"] + typed, self.c("yellow"))
            keys = "enter confirm   esc cancel" if "input" in self.ask else "y yes   n no"
        else:
            self.put(h - 4, 2, self.message, self.c(self.message_color))
            if not on:
                keys = "p power   q close" if adapter else "q close"
            elif self.tab == 0:
                keys = "j/k move   enter connect/disconnect   x forget   p power   tab nearby   q close"
            else:
                keys = "j/k move   enter pair   p power   tab devices   q close"
        self.put(h - 2, 2, keys, self.c("dim"))
        self.scr.refresh()

    def draw_devices(self, h, w):
        rows = self.rows()
        last = "Battery" if self.tab == 0 else "Signal"
        type_x, state_x, last_x = w - 42, w - 28, w - 9
        for x, title in ((2, "Name"), (type_x, "Type"), (state_x, "Status"), (last_x, last)):
            self.put(3, x, title, self.c("dim"))
        if not rows:
            text = "Searching for devices..." if self.tab else "No paired devices. Press tab to find one."
            self.put(4, 2, text, self.c("dim"))
            return
        page = max(1, h - 9)
        sel = self.index(rows)
        self.offset = min(max(self.offset, sel - page + 1), sel, max(0, len(rows) - page))
        for n, d in enumerate(rows[self.offset:self.offset + page]):
            y = 4 + n
            icon, kind = KINDS.get(d.get("Icon"), ("󰂯", "Other"))
            if d["path"] in self.busy:
                state, color = self.busy[d["path"]], "yellow"
            elif d["Connected"]:
                state, color = "Connected", "green"
            else:
                state, color = ("Paired", "dim") if d["Paired"] else ("Available", "dim")
            if self.tab == 0:
                extra = f"{d['Battery']}%" if d["Battery"] is not None else ""
            else:
                bars = sum(d.get("RSSI", -100) > limit for limit in (-90, -75, -65, -55))
                extra = "●" * bars + "○" * (4 - bars)
            chosen = self.offset + n == sel
            attr = self.c("bg", "blue") | curses.A_BOLD
            if chosen:
                self.put(y, 2, " " * (w - 4), attr)
            for x, text, name in ((2, f"{icon}  {d['Alias']}"[:type_x - 4], "white"), (type_x, kind, "dim"),
                                  (state_x, state, color), (last_x, extra, "white")):
                self.put(y, x, text, attr if chosen else self.c(name))

    def run(self):
        while True:
            self.bz.poll()
            self.draw()
            try:
                k = self.scr.get_wch()
            except curses.error:
                continue
            if not self.key(k):
                return


if __name__ == "__main__":
    run(App)
