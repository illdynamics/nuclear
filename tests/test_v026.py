"""Release regressions isolated from the hardware and the desktop bus."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from nuclear.broker import fixture, Request, Grant, Refused
from nuclear.decode import decode
from nuclear.profiles import resolve, validate_board
from nuclear.safe import blob

MOTION = Grant(frozenset(['motion']),frozenset(['accel']))
ROT = Request('orientation',('accel',),'rotate')


class Boundaries(unittest.TestCase):
    def test_operation_permission_independent_of_provider(self):
        broker=fixture()
        broker.grant('a',Grant(frozenset(), MOTION.sources))
        # Even a misdeclared provider cannot remove the operation requirement.
        broker.ps['iio']['permissions']=[]
        with self.assertRaises(Refused):
            broker.acquire('a',ROT)

    def test_restart_requires_new_observation(self):
        broker=fixture()
        self.assertIn('iio',broker.observations)
        broker.restart('iio')
        self.assertNotIn('iio',broker.observations)

    def test_delayed_drop_survives_history_wrap(self):
        broker=fixture(clock=lambda:0)
        broker.grant('a',MOTION)
        first=broker.acquire('a',ROT)
        for _ in range(256):
            broker.release('a',broker.acquire('a',ROT).handle)
        broker.release('a',first.handle)
        self.assertEqual(broker.reasons[first.generation],'released')
        self.assertLessEqual(len(broker.reasons),256)

    def test_config_preserves_malformed_record_errors(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'kernel'
            p.write_bytes(b'CONFIG_GOOD=y\n# CONFIG_BAD unknown\n')
            with self.assertRaisesRegex(ValueError,'malformed disabled'):
                decode('config',p,'lab/alpha')
            with self.assertRaisesRegex(ValueError,'unsafe path'):
                blob(Path(d)/'..'/Path(d).name/'kernel')

    def test_identity_before_composition(self):
        b=resolve('lab/alpha')['board']
        with patch('nuclear.profiles.migrate',return_value=dict(b,board='lab/beta')):
            with self.assertRaisesRegex(ValueError,'wrong board'):
                resolve('lab/alpha')
        with self.assertRaisesRegex(ValueError,'wrong profile type'):
            validate_board(dict(b,board='other/alpha',manufacturer='other'))

    def test_decode_invalid_utf8_reports_value_error(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'usb'
            p.write_bytes(b'1234:5678\n\xff\xfe\n')
            with self.assertRaisesRegex(ValueError,'not valid UTF-8'):
                decode('usb',p,'lab/alpha')
