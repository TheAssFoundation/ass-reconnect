import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import reconnect as r


def fixture(connected=False, powered=True, **props):
    dev = dict(Adapter='/a', Address='test-device', Paired=True, Trusted=True, Blocked=False, Connected=connected)
    dev.update(props)
    return {'/a': {r.ADAPTER: dict(Address='test-adapter', Powered=powered)}, '/a/d': {r.DEVICE: dev}}


class Restore(unittest.TestCase):
    def setUp(self):
        self.key = next(r.devices(fixture()))[0]
        self.policy = r.Policy({self.key}, 0)

    def test_boot_with_delayed_adapter_and_endpoint(self):
        self.assertFalse(self.policy.update({}, 3))
        self.assertFalse(self.policy.update(fixture(powered=False), 15))
        self.assertEqual(self.policy.update(fixture(), 31), [('/a/d', 1)])
        self.assertEqual(self.policy.update(fixture(), 37), [('/a/d', 2)])
        self.assertFalse(self.policy.update(fixture(True), 38))
        self.assertEqual(self.policy.connected, {self.key})
        self.assertIsNone(self.policy.next_delay(38))

    def test_existing_and_manual_disconnect(self):
        self.assertFalse(self.policy.update(fixture(True), 0))
        self.assertFalse(self.policy.update(fixture(), 2))
        self.assertFalse(self.policy.update(fixture(), 30))
        self.assertFalse(self.policy.connected)
        self.assertFalse(self.policy.pending)

    def test_no_first_login_dial(self):
        policy = r.Policy(set(), 0)
        self.assertFalse(policy.update(fixture(), 3))
        self.assertFalse(policy.update(fixture(True), 10))
        self.assertEqual(policy.connected, {self.key})

    def test_not_allowed(self):
        for prop in [dict(Paired=False), dict(Trusted=False), dict(Blocked=True)]:
            policy = r.Policy({self.key}, 0)
            self.assertFalse(policy.update(fixture(**prop), 5))
            self.assertFalse(policy.pending)
            self.assertFalse(policy.update(fixture(), 10))

    def test_different_device(self):
        self.assertFalse(self.policy.update(fixture(Address='other'), 7))

    def test_offline_stops(self):
        attempts = [n for n in range(301) if self.policy.update(fixture(), n)]
        self.assertEqual(attempts, [3, 9, 21, 41, 71, 111])
        self.assertIsNone(self.policy.next_delay(300))

    def test_shutdown_does_not_erase_last_connection(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'state'
            agent = r.Agent(None, path)
            with patch.object(agent, 'call', return_value=fixture(True)), patch.object(agent, 'active', return_value=True):
                agent.refresh()
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertNotIn('test-device', path.read_text())
            agent.frozen = True
            with patch.object(agent, 'schedule'):
                agent.refresh()
            self.assertEqual(r.load(path), {self.key})

    def test_changed_adapter_index(self):
        snap = fixture(Adapter='/new')
        snap['/new'] = snap.pop('/a')
        self.assertEqual(self.policy.update(snap, 4), [('/a/d', 1)])
