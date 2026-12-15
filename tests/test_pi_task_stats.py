# pi-task-stats tests — Author: Steve Woodruff (@sjwoodr)
# Licensed under the MIT License. See the LICENSE file in the repository root.
"""Run: python3 tests/test_pi_task_stats.py (from the repo root)."""
import importlib.machinery, importlib.util, json, os, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
loader = importlib.machinery.SourceFileLoader("stats", os.path.join(HERE, "..", "scripts", "pi-task-stats"))
spec = importlib.util.spec_from_loader("stats", loader)
stats = importlib.util.module_from_spec(spec)
loader.exec_module(stats)

SID = "11111111-2222-3333-4444-555555555555"


def typed(t, text):
    return {"type": "user", "timestamp": t, "message": {"role": "user", "content": text}}


def skill_call(t, skill, args):
    return {"type": "assistant", "timestamp": t, "message": {"id": f"m-{t}", "content": [
        {"type": "tool_use", "name": "Skill", "input": {"skill": skill, "args": args}}],
        "usage": {"input_tokens": 1, "output_tokens": 1}}}


def work(t, n):
    return {"type": "assistant", "timestamp": t, "message": {"id": f"m-{t}", "content": [
        {"type": "text", "text": "..."}], "usage": {"input_tokens": n, "output_tokens": 0}}}


class ClaudeUsage(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        os.environ["HOME"] = self.home
        self.dir = os.path.join(self.home, ".claude", "projects", "p")
        os.makedirs(self.dir)

    def write(self, rows):
        with open(os.path.join(self.dir, f"{SID}.jsonl"), "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)

    def test_typed_command_still_counts(self):
        self.write([typed("2026-01-01T00:00:00Z", "<command-name>/pi-groom</command-name> AB-1"),
                    work("2026-01-01T00:01:00Z", 10), typed("2026-01-01T00:05:00Z", "next")])
        u = stats.claude_usage(SID, "pi-groom", "AB-1", stats.ts("2026-01-01T00:02:00Z"))
        self.assertEqual(u["input"], 10)

    def test_skill_call_for_two_tickets_is_split_at_the_first_logged_event(self):
        self.write([typed("2026-01-01T00:00:00Z", "groom both of those"),
                    skill_call("2026-01-01T00:00:01Z", "pi-groom", "AB-1 AB-2"),
                    work("2026-01-01T00:01:00Z", 10),   # AB-1's groom, logged at 00:02
                    work("2026-01-01T00:03:00Z", 100),  # AB-2's groom, logged at 00:04
                    work("2026-01-01T00:04:30Z", 1000),  # AB-2's follow-ups
                    typed("2026-01-01T00:05:00Z", "next"),
                    work("2026-01-01T00:06:00Z", 9999)])
        a, b = stats.ts("2026-01-01T00:02:00Z"), stats.ts("2026-01-01T00:04:00Z")
        first = stats.claude_usage(SID, "pi-groom", "AB-1", a, [("AB-2", b)])
        second = stats.claude_usage(SID, "pi-groom", "AB-2", b, [("AB-1", a)])
        self.assertEqual(first["input"], 1 + 10)
        self.assertEqual(second["input"], 100 + 1000)

    def test_unrelated_skill_and_key_are_ignored(self):
        self.write([skill_call("2026-01-01T00:00:00Z", "pi-verify", "AB-1"),
                    skill_call("2026-01-01T00:00:01Z", "pi-groom", "AB-9")])
        self.assertIsNone(stats.claude_usage(SID, "pi-groom", "AB-1", stats.ts("2026-01-01T00:02:00Z")))


class ReviewRound(unittest.TestCase):
    """/prr in the /pi-rework session counts toward the round; /pi-rework may name only the PR."""

    def setUp(self):
        self.home = tempfile.mkdtemp()
        os.environ["HOME"] = self.home
        self.dir = os.path.join(self.home, ".claude", "projects", "p")
        os.makedirs(self.dir)
        with open(os.path.join(self.dir, f"{SID}.jsonl"), "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in [
                typed("2026-01-01T00:00:00Z", "<command-name>/prr</command-name> <command-args>77</command-args>"),
                work("2026-01-01T00:01:00Z", 10),
                typed("2026-01-01T00:02:00Z", "post them"),  # prr's approval gate: still the review
                work("2026-01-01T00:03:00Z", 100),
                typed("2026-01-01T00:10:00Z",
                      "<command-name>/pi-rework</command-name> <command-args>/tmp/prr-findings-77.md</command-args>"),
                work("2026-01-01T00:11:00Z", 1000),          # triage, logged at 00:12
                typed("2026-01-01T00:13:00Z", "next"),
                work("2026-01-01T00:14:00Z", 9999)])
        self.g = {"ts": "2026-01-01T00:12:00Z", "claude_session": SID}

    def test_prr_is_counted_up_to_the_rework_call(self):
        u = stats.prr_usage("AB-1", self.g, "https://forge.example/o/r/pulls/77")
        self.assertEqual(u["input"], 10 + 100)

    def test_rework_started_with_the_findings_file_is_found_by_pr_number(self):
        u = stats.claude_usage(SID, "pi-rework", "AB-1", stats.ts(self.g["ts"]), also=("77",))
        self.assertEqual(u["input"], 1000)

    def test_another_pr_number_is_not_matched(self):
        self.assertIsNone(stats.prr_usage("AB-1", self.g, "https://forge.example/o/r/pulls/7"))


class Gaps(unittest.TestCase):
    def row(self, key, groom, verify, logged_groom=True, logged_verify=True):
        return {"key": key, "claude_groom": groom, "claude_verify": verify,
                "logged": {"groom": logged_groom, "verify": logged_verify}}

    def test_not_verified_is_not_a_gap(self):
        unverified, missing = stats.gaps([self.row("AB-1", {"total": 5}, None, logged_verify=False)])
        self.assertEqual(unverified, ["AB-1"])
        self.assertEqual(missing, [])

    def test_a_logged_run_without_numbers_is_named_with_its_phase(self):
        unverified, missing = stats.gaps([self.row("AB-1", None, {"total": 5}),
                                          self.row("AB-2", {"total": 5}, None)])
        self.assertEqual(unverified, [])
        self.assertEqual(missing, ["AB-1 (groom)", "AB-2 (verify)"])


if __name__ == "__main__":
    unittest.main()
