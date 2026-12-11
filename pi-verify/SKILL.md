---
name: pi-verify
description: Check the work pi did on a ticket started with pi-task-run, then commit, push and open the pull request, or send pi the rework. After a /pi-rework round, push the fixes and answer the reviewers instead. Meant for a fresh session, so it costs little. Use when the user runs /pi-verify KEY or asks to check, verify or ship pi's work on a ticket.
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

A brief whose header has `rework:` is a review round (see /pi-rework) on an
open pull request: the steps marked **Rework** replace their usual form.

```bash
S=~/.claude/skills/pi-pane/scripts/pi-pane
```

1. **Brief:** `pi-task-run KEY --print-brief` from the repo. Its `Done
   means:` and `Check:` lines are the bar. Don't fetch the whole ticket.
   **Rework:** also `pi-task-run KEY --print-replies`, the drafted replies.
2. **pi's report:** `$S read task-<key> | tail -15`. No `RESULT` line counts
   as failed. On `needs-user`, give the user the `USER:` command and stop.
3. **The change:** in the worktree, `git status --short` and `git diff`. Every
   changed file must trace to the brief; anything else is a finding.
   **Rework:** every change must trace to one of the brief's fixes.
4. **Run every `Check:` command yourself.** When pi says it ran tests, find
   the command and its output in its tool calls (`$S read task-<key> --all`),
   not its prose: pi has reported runs it never made. A test the brief says
   must fail without its fix: put that production change back to the
   committed version, run the test, see it fail, restore the change.
5. **Fails:** send the rework to the same session (`$S send`, then `$S wait`
   in the background), then check again from step 3. After two failed rounds,
   stop and tell the user.
6. **Passes:** stop pi (`$S stop task-<key>`), commit, push and open the pull
   request the way this repo and user do it (their CLAUDE.md and memory:
   commit prefix, trailers, labels, assignee, draft or not, host CLI). With
   no convention to go on, open a draft whose body starts with the ticket
   link and says what you checked. If their workflow moves the ticket when a
   pull request opens or is marked ready, move it too.
   **Rework:** stop pi, commit the round and push it to the same branch; no
   new pull request, and the ticket stays where it is. Then post each reply
   from the replies block, changed to match what landed (the commit, a fix
   that went differently), in its own comment's thread: a reply where the
   host has them, else a review comment at that comment's commit and line.
   Check each one landed in its thread, then update the pull request's
   description if the round changed what it says.
7. **Log it**, from the repo, before the worktree is removed (it reads pi's
   session stats by the worktree's path):
   `pi-task-run KEY --log verify outcome=<pass|fail|needs-user> rework_rounds=<n> pr=<pull request URL> claude_session=$CLAUDE_CODE_SESSION_ID`.
   `pass` means a pull request was opened; leave `pr` out when there is none.
   **Rework:** `--log rework-verify outcome=<pass|fail|needs-user> rework_rounds=<n> claude_session=$CLAUDE_CODE_SESSION_ID`
   (the round and the pull request come from the run log). `pass` means the
   fixes were pushed and the replies posted.
8. **Report:** the pull request as a link, what you checked and saw, and
   whether pi needed rework. **Rework:** each comment and what happened to it.
