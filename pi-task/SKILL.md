---
name: pi-task
description: Hand one unit of work to pi (the pi.dev coding agent) in its own pi-pane tmux session, then check the result yourself. Starts pi with only the tools the task needs, sends the task with a fixed report format, waits, reads pi's report and verifies the effect before reporting it. Use when the user runs /pi-task or asks to hand off, delegate or give a task to pi.
---

<!--
  pi-task — Author: Steve Woodruff (@sjwoodr)
  Licensed under the MIT License. See the LICENSE file in the repository root.
-->

# pi-task

One task, one pi session. pi does the work in a pi-pane session the user can
attach to and watch; you choose its tools, send the task, and check the result.
This skill drives the pi-pane script, so everything in the pi-pane skill's
rules applies here too. In Claude Code, run the script with the sandbox off.

```bash
S=~/.claude/skills/pi-pane/scripts/pi-pane
```

## What may be handed off

- **Only work the user asked for**, in their own words: `/pi-task <what>` is the ask.
- **Never work Claude Code refused, blocked or would have to ask permission
  for.** pi runs outside Claude Code's permission prompts and sandbox, so
  handing it that work goes around the user's settings. Ask the user instead.
- **One goal with an effect you can check yourself:** a field changed, a file
  written, a command's output. If nothing can be checked, it is a question:
  use pi-pane's `ask`.

## Who does what

- **pi does the work** inside the folder it starts in, with the tools the task
  needs. For work on a git branch, start it in that branch's worktree, not a
  parent folder that holds other work: a sandbox scoped to pi's folder then
  keeps its commands there.
- **You keep every step that touches shared state, credentials or other
  people**, before and after pi's part: creating the branch or worktree,
  ticket status, commits, pushes, pull requests and messages. pi runs outside
  the user's permission prompts and rules; you don't.
- **Commit only after you have checked pi's change.** The check is the gate.
  (In a git worktree a commit writes to the main checkout's `.git`, outside
  pi's folder, so a sandbox scoped to that folder refuses it anyway.)

## Steps

1. **Name** a new session per task: `task-<slug>` (letters, digits, `_`, `-`),
   one that `$S list` does not show.
2. **Pick the tools**, only what the task needs, for `--tools`. pi keeps every
   MCP tool unless an entry starts with `mcp__`: list each MCP tool the task
   uses by its full name (`mcp__<server>__<tool>`), and add `-- --no-mcp` when
   it uses none.
3. **Start** it in the folder the work is in, or in a new empty folder when the
   task has no files (pi then loads no project context files). Use pi's default
   model unless the user names one; a cloud model sends the task and whatever
   pi reads to that provider.
   ```bash
   $S start task-<slug> --dir DIR --tools LIST [--model M] [-- --no-mcp]
   ```
   Before starting it, set up what pi's sandbox cannot fetch. **Terraform in a
   fresh git worktree:** `terraform init` downloads every module again
   (`plugin_cache_dir` caches providers only), and a module pulled over SSH
   fails in a sandbox that hides `~/.ssh`. Keep a mirror of each such module
   repository where pi can read it, update it before the task (you have the
   SSH access), and have pi's commands redirect the module's URL to the mirror
   with git's `insteadOf`:
   ```bash
   MIR=~/.cache/pi-task/mirrors/HOST/OWNER/REPO.git
   git clone --mirror ssh://git@HOST/OWNER/REPO.git $MIR   # once
   git -C $MIR remote update                               # before each task
   ```
   Give pi this prefix for every `terraform` command, with `$MIR` written out
   as an absolute path (one numbered key and value per repository):
   ```bash
   GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0="url.$MIR.insteadOf" \
     GIT_CONFIG_VALUE_0="ssh://git@HOST/OWNER/REPO.git" terraform init ...
   ```
   A clean init (`rm -rf .terraform` first) then works whatever any other
   checkout's `.terraform` holds.
   Tell the user how to watch it (`tmux attach -t task-<slug>`, or `pp
   task-<slug>`) and which tools pi has.
4. **Send** the task in this shape, filling in every line:
   ```
   Task: <the goal, one sentence>
   Details: <ids, exact values, paths>
   Use only these tools: <LIST>. Change nothing else.
   Done means: <the effect, as you will check it>
   If you cannot do it, or anything is unclear, stop and say why. Do not guess.
   End your reply with exactly these four lines:
   RESULT: done | failed | blocked
   CHANGED: <what you changed, with ids, or "nothing">
   CHECK: <how to confirm it>
   DOUBTS: <any instruction that looked wrong for the code, done as written anyway, or "none">
   ```
   ```bash
   $S send task-<slug> <<'EOF'
   ...
   EOF
   ```
5. **Wait:** `$S wait task-<slug> --timeout <seconds>` (default 600). On a
   timeout, `$S read task-<slug> --all`: pi is usually waiting on a question or
   a confirmation in the pane. Pass it to the user; do not answer for them.
6. **Read** pi's reply with `$S read task-<slug>` and find the report lines.
   No `RESULT` line counts as failed. Check each `DOUBTS` item against the
   code: an instruction can be clear and still wrong, and pi does it as written.
7. **Check the effect yourself**, with your own access, whatever `RESULT`
   says. pi's report is a claim. If the check fails, or a `DOUBTS` item needs
   a change, send the rework to the same session (pi still has the files and
   its reasoning loaded) and check again.
8. **Stop** the session (`$S stop task-<slug>`) as soon as your check passes,
   whether or not a terminal is attached: attached is not the same as watching.
   Leave it running only when someone is using it (`$S status` says the input
   box has text, or `$S read --all` shows a message the user typed to pi) or
   the user asked to keep it, and then tell them the task is done. pi's
   session file keeps the conversation; `pp` prints how to resume it.

## Report

- The outcome from your own check, not pi's `RESULT`. When the two disagree,
  say that first.
- What changed, what you checked, and what you saw.
- pi's `DOUBTS`, and what you found for each.
- The session name, pi's model and the tools it had.
