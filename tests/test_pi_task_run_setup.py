# pi-task-run tests — Author: Steve Woodruff (@sjwoodr)
# Licensed under the MIT License. See the LICENSE file in the repository root.
"""Run: python3 tests/test_pi_task_run_setup.py (from the repo root)."""
import importlib.machinery, importlib.util, io, os, tempfile, unittest
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
loader = importlib.machinery.SourceFileLoader("ptr", os.path.join(HERE, "..", "scripts", "pi-task-run"))
spec = importlib.util.spec_from_loader("ptr", loader)
ptr = importlib.util.module_from_spec(spec)
loader.exec_module(ptr)


class SetupWorktree(unittest.TestCase):
    def setUp(self):
        self.wt = tempfile.mkdtemp()
        os.environ.pop("PI_WT_SETUP", None)

    def test_unset_does_nothing(self):
        self.assertFalse(ptr.setup_worktree(self.wt))

    def test_runs_in_the_worktree(self):
        os.environ["PI_WT_SETUP"] = "touch ran-here"
        with redirect_stdout(io.StringIO()):
            self.assertTrue(ptr.setup_worktree(self.wt))
        self.assertTrue(os.path.exists(os.path.join(self.wt, "ran-here")))

    def test_failure_stops_before_pi(self):
        os.environ["PI_WT_SETUP"] = "exit 3"
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err), self.assertRaises(SystemExit) as e:
            ptr.setup_worktree(self.wt)
        self.assertEqual(e.exception.code, 1)
        self.assertIn("exit 3", err.getvalue())


if __name__ == "__main__":
    unittest.main()
