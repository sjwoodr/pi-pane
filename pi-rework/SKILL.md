---
name: pi-rework
description: Hand a pull request's review back to pi. Triage the review comments on a pull request /pi-verify opened (fix, decline or ask, each checked), post a rework brief and drafted replies on the ticket, so pi-task-run gives pi the fixes and /pi-verify checks them and answers the reviewers. Use when the user runs /pi-rework KEY [PR] or asks to send review feedback to pi.
---

<!--
  pi-rework — Author: Steve Woodruff (@sjwoodr)
  Licensed under the MIT License. See the LICENSE file in the repository root.
-->

# pi-rework

Review comments on a pull request that pi built go back to pi the way the
ticket did: Claude makes the calls here, pi makes the edits
(`pi-task-run KEY`), and `/pi-verify KEY` checks them and answers the
reviewers. Run this in a FRESH session: a triage is cheap with a small
context, and every turn of a long session re-reads all of it. In Claude Code,
run the commands below with the sandbox off (the token command, git metadata
of a worktree).

## Steps

1. **The pull request:** the argument, else `pi-task-run KEY --print-pr`
   from the repo. With the host's CLI, as the repo's own instructions say
   (gh, tea, glab), read its review threads and review bodies. Note for each
   comment its id, file, line, the commit it was made on, and who wrote it.
   Skip threads already resolved or answered. Read the pull request's diff,
   not the whole ticket. The round is one more than the newest rework brief's
   `round:` on the ticket, or 1.
2. **Worktree:** `.worktrees/KEY-<slug>` (the original brief's slug) must be
   on the pull request's branch, pushed, with no uncommitted changes. Its
   HEAD is what you triage. If it is gone, check the branch out there again,
   or stop and tell the user.
3. **Decide every comment.** Each gets one of:
   - **fix:** the finding holds. Write exactly what changes, and name a test
     that fails before the change and passes after it, or say why there can
     be none (a comment, a doc).
   - **decline:** it does not hold, or is out of scope. Write why, with the
     evidence.
   - **ask:** you cannot tell. The reply is the question.

   Check each claim before deciding: open the code, run a probe when it is
   cheap. Check here anything pi cannot reach (production data, a deployed
   system, a probe its sandbox blocks). Make any design choice a comment
   needs here: pi gets the decision, not the question. When reviewers repeat
   each other, decide once and answer in each thread.
4. **Does pi fit?** Give pi the fixes that are edits plus tests it can run.
   When nothing is left to fix, or the fixes need credentials or cloud
   commands, skip pi: make the fixes or post the replies yourself and stop.
   If the review asks for a redesign, stop and tell the user: that is a new
   groom, not a rework.
5. **Post ONE comment on the ticket** with whichever Jira tool is connected:
   a short `## Review round N` section for people (each comment, its decision
   and why), then the rework brief and the replies block, each as a code
   block.
6. **Dry-run** from the repo: `pi-task-run KEY --dry-run` must print
   `rework: round N of <pull request>` and the message. Fix and re-post if
   not. Then log it:
   `pi-task-run KEY --log rework-groom comment=<comment id> claude_session=$CLAUDE_CODE_SESSION_ID`.
7. **Tell the user** each decision in a line, and the command to run,
   `pi-task-run KEY`.

## Rework brief

The /pi-groom brief format, with `rework:` and `round:` added to the header.
`groomed:` is the pull request head you triaged: the script refuses the run
when the branch has moved since. `slug:` is the original brief's, so the
script finds the worktree.

```
[pi-brief v1]
groomed: 2026-12-12 @ <the pull request's head, short sha>
slug: <the original brief's slug>
tools: read,edit,grep,bash
thinking: medium
files: <every file the fixes touch or depend on>
rework: <pull request URL>
round: 1
---
Task: Fix the review findings below on the open pull request. Change nothing else.
Details:
- [<comment id>] <path>:<line>: <the decided fix, exact>. Test: <the test>; it must fail without the fix.
- <one line per fix>
Done means: <each fix's effect, as the verifier will check it>
Check:
  <commands /pi-verify runs, one per line, from the worktree root>
```

Only the fixes go to pi. Declines and questions stay out of the brief.

## Replies block

```
[pi-replies v1]
pr: <pull request URL>
== <comment id> <path>:<line>
<the reply, plain text, written for the fix landing as decided>
== <comment id> <path>:<line>
<the next reply>
```

One entry per comment, declines and questions included. pi never sees this
block. /pi-verify adjusts each reply to what actually landed before it posts
them.
