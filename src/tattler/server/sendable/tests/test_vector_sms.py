"""Tests for SMSSendable"""

import unittest
from unittest import mock
import os
from pathlib import Path

from tattler.server.sendable import vector_sms              # for patching
from tattler.server.sendable.vector_sms import SMSSendable, is_gsm7, sender_kind

tbase_originalnaming_path = Path(__file__).parent / 'fixtures' / 'templates_originalnaming'


class TestVectorSMS(unittest.TestCase):
    def test_construction(self):
        """Constructor succeeds if valid data is passed to it"""
        s = SMSSendable('event', ['+123456789'])
        self.assertIsNotNone(s)

    def test_assert_prefix_plus_zero_equivalent(self):
        """Constructor accepts mobile numbers with plus or 00 prefix"""
        sp = SMSSendable('event', ['+123456789'])
        self.assertIsNotNone(sp)
        s0 = SMSSendable('event', ['00123456789'])
        self.assertIsNotNone(s0)
        self.assertEqual(s0.recipients, sp.recipients)

    def test_invalid_recipient_rejected(self):
        """SMSSendable constructor raises iff given recipient is malformed"""
        with self.assertRaises(ValueError):
            SMSSendable('event', ['asd'])

    def test_validate_configuration_requires_a_configured_backend(self):
        """validate_configuration() raises iff no sms delivery backend is configured, and propagates why"""
        with mock.patch('tattler.server.sendable.vector_sms.delivery_backend.get_backends') as mgetbackends:
            mgetbackends.side_effect = ValueError("No sms backend is configured. bulksms: Required setting 'TATTLER_BULKSMS_TOKEN' is missing.")
            with self.assertRaises(ValueError) as err:
                SMSSendable.validate_configuration()
            self.assertIn('TATTLER_BULKSMS_TOKEN', str(err.exception))

    def test_validate_configuration_accepts_configured_backends(self):
        """validate_configuration() succeeds once at least one sms delivery backend is configured"""
        with mock.patch('tattler.server.sendable.vector_sms.delivery_backend.get_backends') as mgetbackends:
            mgetbackends.return_value = [mock.Mock(), mock.Mock()]
            SMSSendable.validate_configuration()

    def test_send_failover_to_next_backend(self):
        """send() tries backends in order and delivers with the first that accepts the message"""
        with mock.patch('tattler.server.sendable.vector_sms.delivery_backend.get_backends') as mgetbackends:
            with mock.patch('tattler.server.sendable.vector_sms.vector_sendable.Sendable.content'):
                failing, working = mock.MagicMock(), mock.MagicMock()
                failing.send.side_effect = RuntimeError('gateway down')
                mgetbackends.return_value = [failing, working]
                snd = SMSSendable('event', ['+123456789'])
                snd.send()
                failing.send.assert_called_once()
                working.send.assert_called_once()

    def test_send_all_backends_fail(self):
        """send() raises iff no configured backend accepts the message"""
        with mock.patch('tattler.server.sendable.vector_sms.delivery_backend.get_backends') as mgetbackends:
            with mock.patch('tattler.server.sendable.vector_sms.vector_sendable.Sendable.content'):
                failing1, failing2 = mock.MagicMock(), mock.MagicMock()
                failing1.send.side_effect = RuntimeError('gateway down')
                failing2.send.side_effect = RuntimeError('auth rejected')
                mgetbackends.return_value = [failing1, failing2]
                snd = SMSSendable('event', ['+123456789'])
                with self.assertRaises(ValueError):
                    snd.send()
                failing1.send.assert_called_once()
                failing2.send.assert_called_once()

    def test_sender_kind(self):
        """sender_kind() tells international numbers from alphanumeric names, and returns None for anything else"""
        want_kinds = {
            '+16315551234': 'number', '0016315551234': 'number',
            'Acme': 'name', '4YOU': 'name', 'ElevenChars': 'name',
            '12345': None, '016315551234': None, '+0163155': None, '+1631 555': None, '+1631555a': None,
            'TwelveChars1': None, 'Acme Inc': None, 'Acme!': None, '': None,
        }
        for sender, want_kind in want_kinds.items():
            self.assertEqual(sender_kind(sender), want_kind, msg=sender)

    def test_is_gsm7(self):
        """is_gsm7() holds iff every character belongs to the 7-bit SMS alphabet or its extension table"""
        want_gsm7 = {
            '': True, 'Hello, world!': True, 'Glückwunsch! Schöne Grüße': True, 'Ça coûte 5€ [net]': False,
            'Ça va? 5€ [net] {x} ~^|': True, 'C:\\path': False, 'ΔΦΓΛΩΠΨΣΘΞ @£$¥ ¡¿': True, 'line1\nline2\r': True,
            'Děkujeme': False, 'Olá': False, 'Привет': False, 'hi 🎉': False, 'tab\there': False, 'a\u0308': False,
        }
        for text, want in want_gsm7.items():
            self.assertEqual(is_gsm7(text), want, msg=text)

    def test_validate_configuration_accepts_valid_senders(self):
        """validate_configuration() accepts numbers, names and lists mixing them as sender setting"""
        with mock.patch('tattler.server.sendable.vector_sms.delivery_backend.get_backends'):
            with mock.patch('tattler.server.sendable.vector_sms.vector_sendable.getenv') as mgetenv:
                for want_valid in ['+12345678', '0012345678', 'Acme', '+12345678,Acme,0041234567', 'Acme,+12345678']:
                    mgetenv.side_effect = lambda x, y=None, v=want_valid: {'TATTLER_SMS_SENDER': v}.get(x, y)
                    SMSSendable.validate_configuration()

    def test_validate_configuration_rejects_invalid_senders(self):
        """validate_configuration() raises iff any entry of the sender setting is neither a number nor a name"""
        with mock.patch('tattler.server.sendable.vector_sms.delivery_backend.get_backends'):
            with mock.patch('tattler.server.sendable.vector_sms.vector_sendable.getenv') as mgetenv:
                for want_invalid in ['12345', 'AcmeCorporation', '+12345678,12345', '+12345678,', '+12345678, Acme']:
                    mgetenv.side_effect = lambda x, y=None, v=want_invalid: {'TATTLER_SMS_SENDER': v}.get(x, y)
                    with self.assertRaises(ValueError, msg=want_invalid):
                        SMSSendable.validate_configuration()

    def test_sender_name_among_multiple_values(self):
        """sender() returns a name listed first for recipients sharing no prefix with any listed number"""
        with mock.patch('tattler.server.sendable.vector_sms.vector_sendable.getenv') as mgetenv:
            mgetenv.side_effect = lambda x, y=None: {'TATTLER_SMS_SENDER': 'Acme,+41234567'}.get(x, os.getenv(x, y))
            self.assertEqual(SMSSendable.sender('+1674590832'), 'Acme')
            self.assertEqual(SMSSendable.sender('+41432'), '+41234567')

    def test_sender_multiple_values_default(self):
        """sender() returns the first entry of multiple if no recipient or no shared prefix with it"""
        with mock.patch('tattler.server.sendable.vector_sms.vector_sendable.getenv') as mgetenv:
            mgetenv.side_effect = lambda x, y=None: {'TATTLER_SMS_SENDER': '+12345678,+41234567'}.get(x, os.getenv(x, y))
            self.assertEqual(SMSSendable.sender(), '+12345678')
            self.assertEqual(SMSSendable.sender('+23456'), '+12345678')

    def test_sender_multiple_values_longest_prefix(self):
        """sender() returns the entry with longest shared prefix if matching recipient given"""
        with mock.patch('tattler.server.sendable.vector_sms.vector_sendable.getenv') as mgetenv:
            mgetenv.side_effect = lambda x, y=None: {'TATTLER_SMS_SENDER': '+12345678,+41234567,+41987654311'}.get(x, os.getenv(x, y))
            self.assertEqual(SMSSendable.sender('+1674590832'), '+12345678')
            self.assertEqual(SMSSendable.sender('+34569871'), '+12345678')
            self.assertEqual(SMSSendable.sender('+432145'), '+41234567')
            self.assertEqual(SMSSendable.sender('+4191'), '+41987654311')
            self.assertEqual(SMSSendable.sender('+41432'), '+41234567')

    def test_send_splits_by_senderid(self):
        """send() calls one delivery for each different sender_id, when multiple are required"""
        with mock.patch('tattler.server.sendable.vector_sms.vector_sendable.getenv') as mgetenv:
            with mock.patch('tattler.server.sendable.vector_sms.delivery_backend.get_backends') as mgetbackends:
                with mock.patch('tattler.server.sendable.vector_sms.vector_sendable.Sendable.content'):
                    mgetenv.side_effect = lambda x, y=None: {
                        'TATTLER_SMS_SENDER': '+12345678,+41234567,+41987654311',
                        'TATTLER_BULKSMS_TOKEN': '12:aas'
                    }.get(x, os.getenv(x, y))
                    mbackend = mock.MagicMock()
                    mgetbackends.return_value = [mbackend]
                    snd = SMSSendable('event', ['+123456789', '+16548351', '+4156894562'])
                    snd.send()
                    self.assertEqual(2, mbackend.send.call_count)
                    self.assertIn('sender', mbackend.send.call_args_list[0].kwargs)
                    self.assertIn('sender', mbackend.send.call_args_list[1].kwargs)
                    senders = {x.kwargs['sender']: x[0][0] for x in mbackend.send.call_args_list}
                    self.assertEqual(senders, {
                        '+12345678': {'+123456789', '+16548351'},
                        '+41234567': {'+4156894562'}
                    })

    def test_new_filename_scheme_prevails(self):
        """If both files body.html and body_plain exist, the former (newer) is picked"""
        e = SMSSendable('event_with_old_and_new_filename_schemes', ['+123456789'], template_base=tbase_originalnaming_path)
        self.assertIn('new filename scheme', e.content(context={'one': '#1234#'}))
        self.assertNotIn('old filename scheme', e.content(context={'one': '#1234#'}))


if __name__ == '__main__':
    unittest.main()
