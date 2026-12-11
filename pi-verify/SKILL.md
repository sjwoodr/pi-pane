---
name: pi-verify
description: Check the work pi did on a ticket started with pi-task-run, then commit, push and open the pull request, or send pi the rework. Meant for a fresh session, so it costs little. Use when the user runs /pi-verify KEY or asks to check, verify or ship pi's work on a ticket.
---

<!--
  pi-verify — Author: Steve Woodruff (@sjwoodr)
  Licensed under the MIT License. See the LICENSE file in the repository root.
-->

# pi-verify

`pi-task-run KEY` started pi in session `task-<key>` (the key in lower case,
no dash: `ABC-123` is `task-abc123`), in the worktree `.worktrees/KEY-<slug>`
of the repo. Keep this cheap: read only what the check needs. In Claude Code,
run these commands with the sandbox off (tmux, the token command, git metadata
of a worktree).

```bash
S=~/.claude/skills/pi-pane/scripts/pi-pane
```

1. **Brief:** `pi-task-run KEY --print-brief` from the repo. Its `Done
   means:` and `Check:` lines are the bar. Don't fetch the whole ticket.
2. **pi's report:** `$S read task-<key> | tail -15`. No `RESULT` line counts
   as failed. On `needs-user`, give the user the `USER:` command and stop.
3. **The change:** in the worktree, `git status --short` and `git diff`. Every
   changed file must trace to the brief; anything else is a finding.
4. **Run every `Check:` command yourself.** When pi says it ran tests, find
   the command and its output in its tool calls (`$S read task-<key> --all`),
   not its prose: pi has reported runs it never made.
5. **Fails:** send the rework to the same session (`$S send`, then `$S wait`
   in the background), then check again from step 3. After two failed rounds,
   stop and tell the user.
6. **Passes:** stop pi (`$S stop task-<key>`), commit, push and open the pull
   request the way this repo and user do it (their CLAUDE.md and memory:
   commit prefix, trailers, labels, assignee, draft or not, host CLI). With
   no convention to go on, open a draft whose body starts with the ticket
   link and says what you checked.
7. **Log it**, from the repo, before the worktree is removed (it reads pi's
   session stats by the worktree's path):
   `pi-task-run KEY --log verify outcome=<pass|fail|needs-user> rework_rounds=<n> pr=<pull request URL> claude_session=$CLAUDE_CODE_SESSION_ID`.
   `pass` means a pull request was opened; leave `pr` out when there is none.
8. **Report:** the pull request as a link, what you checked and saw, and
   whether pi needed rework.
