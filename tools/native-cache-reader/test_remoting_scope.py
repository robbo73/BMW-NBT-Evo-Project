import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from nbt_native_cache import CacheGraph, Refuse, main
from remoting_scope import observe_remoting_scope
from test_native_cache import BASES, LAYOUT, fixture


class RemotingScopeTests(unittest.TestCase):
    def setUp(self):
        self.memory, self.address = fixture()
        self.graph = CacheGraph(self.memory, BASES, LAYOUT)
        self.provider = self.address['provider']
        self.node, self.session, self.client = 0x2020000, 0x2021000, 0x2022000
        self.property_node, self.key = 0x2023000, 0x202400c
        self.header, self.property_header = self.provider + 0x3c, self.client + 0x5c
        self.handler = self.session + 0x18
        for address, size in ((self.header, 20), (self.node, 24), (self.session, 0x180),
                              (self.client, 0xc0), (self.property_node, 24), (self.key - 12, 64)):
            self.memory.add(address, size)
        self.memory.words(self.header, 0, self.node, self.node, self.node, 1)
        self.memory.words(self.node, 1, self.header, 0, 0, self.handler, self.client)
        self.memory.words(self.session, BASES['remoting'] + 0x6b09e0)
        self.memory.words(self.handler, BASES['remoting'] + 0x6b0ab4)
        self.memory.words(self.session + 0x148, self.address['tls'])
        self.memory.words(self.client, BASES['remoting'] + 0x69ccc0)
        self.set_property(b'engine.RPMSpeed')
        code = b'synthetic instruction fingerprint'
        self.code_address = BASES['remoting'] + 0x2f1538
        self.memory.add(self.code_address, len(code))
        self.memory.put(self.code_address, code)
        fingerprint = (0x2f1538, len(code), hashlib.sha256(code).hexdigest())
        fingerprints = patch('remoting_scope.FINGERPRINTS', (fingerprint,))
        fingerprints.start()
        self.addCleanup(fingerprints.stop)

    def set_property(self, name):
        self.memory.words(self.property_header, 0, self.property_node,
                          self.property_node, self.property_node, 1)
        self.memory.words(self.property_node, 1, self.property_header, 0, 0, self.key, 0x2030000)
        self.memory.words(self.key - 12, len(name), len(name), 1)
        self.memory.put(self.key, name + b'\0')

    def observe(self):
        return observe_remoting_scope(self.graph)

    def test_subscribed_session_reports_scope_without_session_address(self):
        result = self.observe()
        self.assertEqual(result['scopes'], [
            {'scope_address': '0x123400', 'remoting_session_count': 1, 'rpm_subscription_count': 1}
        ])
        self.assertNotIn(hex(self.session), json.dumps(result))
        self.assertFalse(result['aaidrive_attribution_verified'])
        self.assertFalse(result['live_rpm_verified'])

    def test_absent_or_near_match_subscription(self):
        self.set_property(b'engine.RPMSpeedX')
        self.assertEqual(self.observe()['scopes'][0]['rpm_subscription_count'], 0)
        self.memory.words(self.property_header, 0, 0, self.property_header, self.property_header, 0)
        self.assertEqual(self.observe()['scopes'][0]['remoting_session_count'], 1)
        self.assertEqual(self.observe()['scopes'][0]['rpm_subscription_count'], 0)

    def test_non_remoting_and_no_session(self):
        self.memory.words(self.handler, BASES['remoting'] + 0x6b0abc)
        self.assertEqual(self.observe()['scopes'][0]['remoting_session_count'], 0)
        self.assertNotIn((self.session + 0x148, 4), self.memory.reads)
        self.memory.words(self.header, 0, 0, self.header, self.header, 0)
        self.assertEqual(self.observe()['scopes'][0]['remoting_session_count'], 0)

    def test_shared_provider_attributes_session_to_its_tls_only(self):
        other_scope, other_tls = 0x2025000, 0x2026000
        self.memory.add(other_scope, 12)
        self.memory.add(other_tls, 12)
        self.memory.words(self.address['cache'] + 0x20, 2)
        self.memory.words(self.address['scope_node'] + 8, other_scope)
        self.memory.words(other_scope, 0x123800, other_tls, 0)
        self.memory.words(other_tls, BASES['plugin'] + LAYOUT['tls_vtable'], 0, self.provider)
        self.memory.words(self.session + 0x148, other_tls)
        self.assertEqual([scope['rpm_subscription_count'] for scope in self.observe()['scopes']], [0, 1])
        self.memory.words(other_scope + 4, self.address['tls'])
        self.memory.words(self.session + 0x148, self.address['tls'])
        with self.assertRaisesRegex(Refuse, 'unique scope'):
            self.observe()

    def test_mismatched_tls_is_refused(self):
        self.memory.words(self.session + 0x148, 0x2011000)
        with self.assertRaisesRegex(Refuse, 'unique scope'):
            self.observe()

    def test_bad_session_vtable_is_refused(self):
        self.memory.words(self.session, 0)
        with self.assertRaisesRegex(Refuse, 'remoting session vtable'):
            self.observe()

    def test_bad_per_session_provider_vtable_is_refused(self):
        self.memory.words(self.client, 0)
        with self.assertRaisesRegex(Refuse, 'per-session CDS provider vtable'):
            self.observe()

    def test_session_count_limit_precedes_node_reads(self):
        self.memory.words(self.header + 16, 17)
        with self.assertRaisesRegex(Refuse, 'audited bound'):
            self.observe()
        self.assertNotIn((self.node, 24), self.memory.reads)

    def test_session_tree_cycle_is_refused(self):
        self.memory.words(self.header + 16, 2)
        self.memory.words(self.node + 8, self.node)
        with self.assertRaisesRegex(Refuse, 'cycle or count mismatch'):
            self.observe()

    def test_subscriptions_changing_during_recheck_are_refused(self):
        read = self.memory.read

        def changing(address, size):
            if address == self.property_header and (address, size) in self.memory.reads:
                self.memory.words(self.property_header, 0, 0, self.property_header,
                                  self.property_header, 0)
            return read(address, size)

        self.memory.read = changing
        with self.assertRaisesRegex(Refuse, 'changed during final recheck'):
            self.observe()

    def test_main_uses_verified_scope_only_path(self):
        self.memory.bases = BASES
        self.memory.close = lambda: None
        self.memory.calls = self.memory.total = 0
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'capture.json'
            arguments = ['nbt_native_cache.py', '--pid', '42', '--read-cache',
                         '--inspect-remoting-scope', '--output', str(output)]
            with patch('sys.argv', arguments), contextlib.redirect_stdout(io.StringIO()):
                with patch('nbt_native_cache.SSHMemory', return_value=self.memory):
                    with patch.object(CacheGraph, 'verify_images') as verify:
                        self.assertEqual(main(), 0)
                        verify.assert_called_once_with()
            report = json.loads(output.read_text())
        self.assertEqual(report['mode'], 'remoting-scope')
        self.assertEqual(report['remoting_scope']['scopes'][0]['rpm_subscription_count'], 1)
        self.assertNotIn('providers', report)

    def test_mode_constraints_refuse_before_ssh(self):
        for flags in ([], ['--read-cache', '--inspect-property']):
            with self.subTest(flags=flags):
                arguments = ['nbt_native_cache.py', '--pid', '42', '--inspect-remoting-scope'] + flags
                with patch('sys.argv', arguments), contextlib.redirect_stderr(io.StringIO()):
                    with patch('nbt_native_cache.SSHMemory') as ssh:
                        with self.assertRaises(SystemExit) as error:
                            main()
                        self.assertEqual(error.exception.code, 2)
                        ssh.assert_not_called()

    def test_unexpected_instructions_refused_before_registry_lookup(self):
        self.memory.put(self.code_address, b'X')
        with self.assertRaisesRegex(Refuse, 'instruction fingerprint mismatch'):
            self.observe()
        self.assertNotIn((self.address['root'], 20), self.memory.reads)


if __name__ == '__main__':
    unittest.main()
