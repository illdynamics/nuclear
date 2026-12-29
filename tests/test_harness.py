import subprocess
import sys
import time
import unittest
from private_bus import child, line


class Harness(unittest.TestCase):
    def test_partial_and_silent_deadline(self):
        for prefix in ('', 'partial'):
            code = f'import time;print({prefix!r},end="",flush=True);time.sleep(30)'
            with self.assertRaisesRegex(TimeoutError, 'ready'):
                with child([sys.executable,'-c',code], stdout=subprocess.PIPE) as p:
                    line(p,time.monotonic()+.2,'ready')
            self.assertIsNotNone(p.poll())
            self.assertTrue(p.stdout.closed)

    def test_dead_worker(self):
        with self.assertRaisesRegex(RuntimeError,'EOF'):
            with child([sys.executable,'-c','exit(7)'],stdout=subprocess.PIPE) as p:
                line(p,time.monotonic()+3,'result')
        self.assertIsNotNone(p.poll())

    def test_parent_failure(self):
        with self.assertRaisesRegex(AssertionError,'deliberate'):
            with child([sys.executable,'-c','import time;time.sleep(30)']) as p:
                raise AssertionError('deliberate')
        self.assertIsNotNone(p.poll())
