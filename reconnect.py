#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Restore the previous graphical session's connected, trusted BlueZ devices."""
import hashlib
import json
import os
from pathlib import Path
import signal
import tempfile
import time

from gi.repository import Gio, GLib, GLibUnix

BLUEZ = 'org.bluez'
DEVICE = 'org.bluez.Device1'
ADAPTER = 'org.bluez.Adapter1'
MANAGER = 'org.freedesktop.DBus.ObjectManager'
PROPERTIES = 'org.freedesktop.DBus.Properties'
LOGIN = 'org.freedesktop.login1'
LOGIN_PATH = '/org/freedesktop/login1'
DELAYS = (3, 6, 12, 20, 30, 40)
WINDOW = 150


def log(message):
    print(message, flush=True)


def load(path):
    try:
        data = json.loads(path.read_text())
        if isinstance(data, list) and all(isinstance(item, str) and len(item) == 64 for item in data):
            return set(data)
    except FileNotFoundError:
        return set()
    except ValueError:
        pass
    raise ValueError('Unrecognized state file, refusing to overwrite it')


def save(path, keys):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode='w') as out:
        try:
            json.dump(sorted(keys), out)
            out.flush()
            os.fsync(out.fileno())
            os.replace(out.name, path)
        finally:
            Path(out.name).unlink(missing_ok=True)


def devices(objects):
    for path, interfaces in objects.items():
        dev = interfaces.get(DEVICE, {})
        adapter = objects.get(dev.get('Adapter'), {}).get(ADAPTER, {})
        if not dev.get('Address') or not adapter.get('Address'):
            continue
        identity = adapter['Address'] + '/' + dev['Address']
        key = hashlib.sha256(identity.encode()).hexdigest()
        allowed = dev.get('Paired') and dev.get('Trusted') and dev.get('Blocked') is False
        yield key, path, allowed, adapter.get('Powered'), dev.get('Connected')


class Policy:
    def __init__(self, saved, now):
        self.pending = {key: (now + DELAYS[0], 0) for key in saved}
        self.end = now + WINDOW
        self.connected = set()

    def update(self, objects, now):
        """Only the startup set may be dialled. A connection retires its retry permanently."""
        if now >= self.end and self.pending:
            log(f'Restore window ended with {len(self.pending)} unavailable')
            self.pending.clear()
        current = set()
        requests = []
        for key, path, allowed, powered, connected in devices(objects):
            if not allowed:
                self.pending.pop(key, None)
                continue
            if not powered:
                # Radio off is never an instruction to enable it.
                continue
            if connected:
                current.add(key)
                if self.pending.pop(key, None) is not None:
                    log('Previous device connected')
            elif key in self.pending:
                due, attempt = self.pending[key]
                if now >= due and attempt < len(DELAYS):
                    requests.append((path, attempt + 1))
                    next_due = now + DELAYS[attempt + 1] if attempt + 1 < len(DELAYS) else self.end
                    self.pending[key] = (next_due, attempt + 1)
        self.connected = current
        return requests

    def next_delay(self, now):
        if not self.pending:
            return None
        due = min(self.end, *(t for t, _ in self.pending.values()))
        return max(1, min(10, int(due - now + 0.99)))


class Agent:
    def __init__(self, bus, path):
        self.bus = bus
        self.path = path
        self.saved = load(path)
        self.policy = Policy(self.saved, time.monotonic())
        self.busy = set()
        self.timer = 0
        self.frozen = False
        log(f'Starting with {len(self.saved)} previous connection(s)')

    def call(self, name, path, interface, method, args=None):
        return self.bus.call_sync(name, path, interface, method, args, None,
                                  Gio.DBusCallFlags.NO_AUTO_START, 3000, None).unpack()[0]

    def schedule(self, delay=0):
        if self.timer:
            GLib.source_remove(self.timer)
        self.timer = GLib.timeout_add(max(100, delay * 1000), self.refresh)

    def changed(self, bus, sender, path, interface, member, params):
        if member in ('PrepareForShutdown', 'PrepareForSleep'):
            self.frozen = params.unpack()[0]
            if not self.frozen:
                self.schedule()
        elif member == 'PropertiesChanged':
            kind, changes, invalid = params.unpack()
            if kind in (DEVICE, ADAPTER) and {'Connected', 'Paired', 'Trusted', 'Blocked', 'Powered'} & (set(changes) | set(invalid)):
                self.schedule()
        else:
            self.schedule()

    def watch(self):
        for name, interface, member, arg in [
            (BLUEZ, PROPERTIES, 'PropertiesChanged', None),
            (BLUEZ, MANAGER, 'InterfacesAdded', None),
            (BLUEZ, MANAGER, 'InterfacesRemoved', None),
            ('org.freedesktop.DBus', 'org.freedesktop.DBus', 'NameOwnerChanged', BLUEZ),
            (LOGIN, LOGIN + '.Manager', 'PrepareForShutdown', None),
            (LOGIN, LOGIN + '.Manager', 'PrepareForSleep', None),
        ]:
            self.bus.signal_subscribe(name, interface, member, None, arg, Gio.DBusSignalFlags.NONE, self.changed)
        self.schedule()

    def active(self):
        def prop(path, interface, key):
            return self.call(LOGIN, LOGIN_PATH + path, PROPERTIES, 'Get', GLib.Variant('(ss)', (LOGIN + interface, key)))
        return (not self.frozen and not prop('', '.Manager', 'PreparingForShutdown')
                and not prop('', '.Manager', 'PreparingForSleep')
                and prop('/user/_' + str(os.getuid()), '.User', 'State') == 'active')

    def refresh(self):
        self.timer = 0
        try:
            if not self.active():
                self.schedule(10)
                return False
            objects = self.call(BLUEZ, '/', MANAGER, 'GetManagedObjects')
            if not any(ADAPTER in item for item in objects.values()):
                self.schedule(10)
                return False
            requests = self.policy.update(objects, time.monotonic())
            keys = self.policy.connected.union(self.policy.pending)
            if keys != self.saved:
                save(self.path, keys)
                self.saved = keys
                log(f'Saved {len(keys)} device(s) for next login')
            for path, attempt in requests:
                if path not in self.busy and self.active():
                    self.busy.add(path)
                    log(f'Restore attempt {attempt}/{len(DELAYS)}')
                    self.bus.call(BLUEZ, path, DEVICE, 'Connect', None, None,
                                  Gio.DBusCallFlags.NO_AUTO_START, 25000, None, self.finished, path)
            delay = self.policy.next_delay(time.monotonic())
            if delay is not None:
                self.schedule(delay)
        except GLib.Error as error:
            log('Waiting for desktop or Bluetooth service: ' + (Gio.DBusError.get_remote_error(error) or 'unavailable'))
            self.schedule(10)
        except OSError:
            log('Cannot persist state, retrying')
            self.schedule(10)
        return False

    def finished(self, bus, result, path):
        self.busy.discard(path)
        try:
            bus.call_finish(result)
        except GLib.Error as error:
            log('Connect result: ' + (Gio.DBusError.get_remote_error(error) or 'timeout or local error'))
        self.schedule()


if __name__ == '__main__':
    loop = GLib.MainLoop()
    agent = Agent(Gio.bus_get_sync(Gio.BusType.SYSTEM, None), Path(os.environ['STATE_DIRECTORY']) / 'devices.json')
    GLibUnix.signal_add(GLib.PRIORITY_HIGH, signal.SIGTERM, loop.quit)
    agent.watch()
    loop.run()
