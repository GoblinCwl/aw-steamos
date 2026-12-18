"""KDE Plasma 6 foreground class and compositor input-idle notifications."""
import os
import socket
import struct
import time
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

KW = 'org.kde.KWin'
NAME = 'aw-steamos-focus'
IFACE = 'org.activitywatch.SteamOS'
SCRIPT = """
function report() {
    const w = workspace.activeWindow;
    callDBus("DEST", "/Focus", "org.activitywatch.SteamOS", "Changed",
             w ? String(w.resourceClass || w.desktopFileName || "") : "", String(w ? w.pid : 0));
}
workspace.windowActivated.connect(report);
report();
"""


class InputIdle:
    """Small Wayland client. Bind only wl_seat and ext_idle_notifier_v1."""
    def __init__(self, path):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(1)
        self.sock.connect(path)
        self.buf = bytearray()
        self.globals = {}
        self.idled = False
        self.last = time.monotonic()
        self.send(1, 1, struct.pack('I', 2))  # wl_display.get_registry
        self.send(1, 0, struct.pack('I', 3))  # wl_display.sync
        while True:
            obj, op, payload = self.read()
            if obj == 3:
                break
            if obj == 2 and op == 0:
                key, n = struct.unpack_from('II', payload)
                self.globals[payload[8:7+n]] = (key, struct.unpack('I', payload[-4:])[0])
        self.bind(b'wl_seat', 4, 1)
        version = self.bind(b'ext_idle_notifier_v1', 5, 2)
        # v2 ignores idle inhibitors, so games cannot permanently suppress AFK.
        self.send(5, version, struct.pack('III', 6, 4000, 4))
        self.sock.setblocking(False)

    def bind(self, name, obj, maximum):
        key, version = self.globals[name]
        version = min(version, maximum)
        data = struct.pack('II', key, len(name)+1) + name + bytes(4-len(name)%4)
        self.send(2, 0, data + struct.pack('II', version, obj))
        return version

    def send(self, obj, opcode, payload):
        self.sock.sendall(struct.pack('II', obj, (8+len(payload)) << 16 | opcode) + payload)

    def read(self):
        while len(self.buf) < 8 or len(self.buf) < struct.unpack_from('I', self.buf, 4)[0] >> 16:
            chunk = self.sock.recv(8192)
            if not chunk:
                raise ConnectionError('Wayland disconnected')
            self.buf.extend(chunk)
        obj, word = struct.unpack_from('II', self.buf)
        size, op = word >> 16, word & 65535
        if size < 8 or (obj == 1 and op == 0):
            raise ConnectionError('Wayland protocol error')
        data = bytes(self.buf[8:size])
        del self.buf[:size]
        return obj, op, data

    def seconds(self):
        now = time.monotonic()
        try:
            while True:
                obj, op, _ = self.read()
                if obj == 6:
                    self.idled = op == 0
                    self.last = now - 4 if self.idled else now
        except BlockingIOError:
            pass
        return now-self.last if self.idled else 0


class Desktop(dbus.service.Object):
    def __init__(self, root):
        bus = dbus.SessionBus(private=True, mainloop=DBusGMainLoop())
        self.owner = bus.get_name_owner(KW)
        super().__init__(bus, '/Focus')
        self.app = None
        env = bus.get_object('org.freedesktop.systemd1','/org/freedesktop/systemd1')
        values = env.Get('org.freedesktop.systemd1.Manager','Environment',
                         dbus_interface='org.freedesktop.DBus.Properties')
        display = next((str(s).split('=',1)[1] for s in values if s.startswith('WAYLAND_DISPLAY=')), 'wayland-0')
        self.idle = InputIdle(os.path.join(os.environ['XDG_RUNTIME_DIR'],display))
        self.manager = dbus.Interface(bus.get_object(KW,'/Scripting'), 'org.kde.kwin.Scripting')
        if self.manager.isScriptLoaded(NAME):
            self.manager.unloadScript(NAME)
        path = root/'focus.js'
        path.write_text(SCRIPT.replace('DEST',bus.get_unique_name()))
        ident = self.manager.loadScript(str(path), NAME, signature='ss')
        if ident < 0:
            raise RuntimeError('KWin script failed to load')
        script = bus.get_object(KW, '/Scripting/Script'+str(ident))
        script.run(dbus_interface='org.kde.kwin.Script',timeout=3)
        self.started = time.monotonic()

    @dbus.service.method(IFACE, in_signature='ss', out_signature='', sender_keyword='sender')
    def Changed(self, app, pid, sender=None):
        if sender == self.owner:
            self.pid = int(pid) if pid.isdigit() else 0
            self.app = str(app).strip()[:256] or 'KDE Plasma'

    def poll(self):
        ctx = GLib.MainContext.default()
        while ctx.pending():
            ctx.iteration(False)
        if self.app is None and time.monotonic()-self.started > 12:
            raise RuntimeError('No KWin focus event')
        return self.app, self.idle.seconds()

    def close(self):
        try:
            self.manager.unloadScript(NAME,timeout=1)
        finally:
            self.idle.sock.close()
            self.connection.close()
