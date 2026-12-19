"""Run only on a disposable private session bus. No contact with system BlueZ."""
import tempfile
from pathlib import Path
from unittest.mock import patch
import reconnect as r
from test_reconnect import fixture

Gio, GLib = r.Gio, r.GLib
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
xml = '''<node><interface name="org.bluez.Device1"><method name="Connect"/></interface></node>'''
info = Gio.DBusNodeInfo.new_for_xml(xml)
trace = []
loop = GLib.MainLoop()


def connect(connection, sender, path, interface, method, params, invocation):
    trace.append((path, method))
    if len(trace) == 1:
        invocation.return_dbus_error('org.bluez.Error.Failed', 'fixture endpoint starting')
    else:
        invocation.return_value(None)
    if len(trace) >= 2:
        GLib.timeout_add(500, loop.quit)


bus.register_object('/a/d', info.interfaces[0], connect, None, None)
with tempfile.TemporaryDirectory() as root:
    state = Path(root)/'devices.json'
    r.save(state, {next(r.devices(fixture()))[0]})
    agent = r.Agent(bus, state)
    with patch.object(r, 'BLUEZ', bus.get_unique_name()), patch.object(agent, 'active', return_value=True), \
            patch.object(agent, 'call', side_effect=lambda *args: fixture(len(trace) >= 2)):
        agent.schedule()
        GLib.timeout_add_seconds(16, loop.quit)
        loop.run()
        assert trace == [('/a/d', 'Connect')] * 2, trace
        assert not agent.busy and not agent.policy.pending and not agent.timer
        assert agent.policy.connected == r.load(state)
        print('PASS private D-Bus: one failed Connect, one successful retry, no further calls')
