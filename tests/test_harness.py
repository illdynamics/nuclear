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


class Endurance(unittest.TestCase):
    def test_partial_batch_never_retries(self):
        import endurance, io, json
        from contextlib import redirect_stdout, redirect_stderr
        from unittest.mock import patch
        stream=io.StringIO()
        with patch.dict('os.environ',BUS_WORKERS='2'), patch.object(
                endurance,'attempt',side_effect=[None,ValueError('bad trial')]) as trial:
            with redirect_stdout(stream), redirect_stderr(stream), self.assertRaises(ValueError):
                endurance.run(5)
        row=json.loads(stream.getvalue().splitlines()[-1])
        self.assertEqual((row['attempted'],row['passed'],row['failed'],trial.call_count),(2,1,1,2))
