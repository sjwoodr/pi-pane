# pp-watch tests — Author: Steve Woodruff (@sjwoodr)
# Licensed under the MIT License. See the LICENSE file in the repository root.
"""Run: python3 tests/test_pp_watch.py (from the repo root)."""
import importlib.machinery, importlib.util, io, json, os, shutil, subprocess, sys, tempfile, threading, time, unittest
from contextlib import redirect_stdout

os.environ["NO_COLOR"] = "1"
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
loader = importlib.machinery.SourceFileLoader("ppwatch", os.path.join(HERE, "..", "scripts", "pp-watch"))
spec = importlib.util.spec_from_loader("ppwatch", loader)
w = importlib.util.module_from_spec(spec)
loader.exec_module(w)


def msg(role, content, **extra):
    return {"type": "message", "timestamp": "2026-12-15T01:30:17.190Z",
            "message": {"role": role, "content": content, **extra}}


class Render(unittest.TestCase):
    def test_assistant_parts(self):
        s = w.render(msg("assistant", [
            {"type": "thinking", "thinking": "a\nb\nc\nd\ne"},
            {"type": "text", "text": "Looking."},
            {"type": "toolCall", "name": "bash", "arguments": {"command": "ls"}},
            {"type": "toolCall", "name": "read", "arguments": {"path": "x.ts"}},
        ], stopReason="error", errorMessage="boom"), False)
        self.assertIn("## pi", s)
        self.assertIn("  a\n  b\n  c\n  ... (2 more lines)", s)
        self.assertIn("Looking.\n$ ls\n[read x.ts]\n! error: boom", s)

    def test_tool_result_clipped_unless_verbose(self):
        e = msg("toolResult", [{"type": "text", "text": "\n".join(map(str, range(10)))}])
        self.assertIn("... (4 more lines)", w.render(e, False))
        self.assertNotIn("more lines", w.render(e, True))

    def test_skips_system_and_unknown(self):
        self.assertIsNone(w.render(msg("system", ""), False))
        self.assertIsNone(w.render({"type": "context_edit"}, False))


class Follow(unittest.TestCase):
    def test_backlog_then_new_lines_then_exit(self):
        d = tempfile.mkdtemp()
        fake = os.path.join(d, "pi")  # comm "pi", which is what pp and pp-watch look for
        shutil.copy("/bin/sleep", fake)
        proc = subprocess.Popen([fake, "30"])
        path = os.path.join(d, "s.jsonl")
        with open(path, "w") as f:
            for i in range(5):
                f.write(json.dumps(msg("user", f"old {i}")) + "\n")
            f.write(json.dumps(msg("user", "half"))[:10])  # pi mid-write

        def later():
            time.sleep(0.5)
            with open(path, "a") as f:
                f.write(json.dumps(msg("user", "half"))[10:] + "\n")
                f.write(json.dumps(msg("assistant", [{"type": "text", "text": "new reply"}])) + "\n")
            time.sleep(0.5)
            proc.kill()
            proc.wait()

        threading.Thread(target=later).start()
        out = io.StringIO()
        with redirect_stdout(out):
            rc = w.follow({"pid": proc.pid, "name": "t", "file": path}, 2, False)
        text = out.getvalue()
        self.assertEqual(rc, 0)
        self.assertNotIn("old 2", text)
        self.assertIn("old 3", text)
        self.assertIn("old 4", text)
        self.assertLess(text.index("old 4"), text.index("half"))
        self.assertLess(text.index("half"), text.index("new reply"))
        self.assertTrue(text.rstrip().endswith("-- t exited"))
        shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
