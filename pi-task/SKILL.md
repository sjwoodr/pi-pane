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
- **Some commands only the user runs:** Terraform plan and apply, and anything
  else that needs the user's credentials. pi never runs them, and you don't
  set it up to (a sandbox that blocks Unix sockets cannot start Terraform's
  providers anyway). When a task reaches one, pi asks the user (step 6).

## First: check your own context

Each of your turns re-reads your whole context. In a long session, a turn that
only reads pi's report costs as much as one that writes the code, and the
handoff saves little. When the task arrives and your context is large (about
150K tokens or more; if you can't tell, a long session with many tool results
counts), ask the user before step 1 with a question card (Claude Code:
`AskUserQuestion`). Say roughly how large the context is, and offer:

- **Compact first,** when the task continues work from this session: the
  summary keeps its decisions. Suggest a focus, such as
  `/compact keep <the task's state>`.
- **Clear first,** when the task is new work: the user runs `/clear`, then
  repeats the request. Before you offer this, save anything this session
  still has to follow up on (to memory, if you have it), so it survives.
- **Go ahead as is.**

Mark the option that fits as recommended. You cannot run `/compact` or
`/clear` yourself: on either answer, stop and let the user run it.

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
   pi reads to that provider. Pick the thinking level for the task: `medium`
   when it needs design (new logic, several files, tests, a workflow or
   infrastructure change), `low` for a mechanical edit (rewording, a rename, a
   one-line fix). On a local model medium costs only time. When a thinking cap
   is set (pi-tacklebox's think-budget), pi's footer reports each turn it cut
   (`think cap: N cut`): cuts on a design task mean the level is too low.
   ```bash
   $S start task-<slug> --dir DIR --tools LIST [--model M] -- --thinking medium [--no-mcp]
   ```
   Tell the user how to watch it (`tmux attach -t task-<slug>`, or `pp
   task-<slug>`) and which tools pi has.
4. **Send** the task in this shape, filling in every line:
   ```
   Task: <the goal, one sentence>
   Details: <ids, exact values, paths>
   Use only these tools: <LIST>. Change nothing else.
   Done means: <the effect, as you will check it>
   If you cannot do it, or anything is unclear, stop and say why. Do not guess.
   If a step needs a command only the user may run (terraform plan or apply,
   or anything that needs their credentials), do not run it or work around it:
   stop and ask the user to run it, with the exact command and its folder.
   End your reply with exactly these four lines:
   RESULT: done | failed | blocked | needs-user
   CHANGED: <what you changed, with ids, or "nothing">
   CHECK: <how to confirm it>
   USER: <the command the user must run, and its folder, or "none">
   ```
   ```bash
   $S send task-<slug> <<'EOF'
   ...
   EOF
   ```
   If `send` refuses because the input box has text, read it
   (`$S read task-<slug> --screen`). A copy of a message you sent (pi's Up key
   recalls the last one into an empty box) you may clear: `$S clear
   task-<slug>`, send again, and say so in your report. Anything else is the
   user's: leave it and tell them.
5. **Wait:** `$S wait task-<slug> --timeout <seconds>` (default 600), in the
   background (Claude Code: `run_in_background`), so the user can talk to you
   while pi works and you are told when it finishes. It blocks on pi-pane's
   run signal, not a poll. On a timeout, `$S read task-<slug> --all`: pi is usually waiting on a question or
   a confirmation in the pane. Pass it to the user; do not answer for them.
6. **Read** pi's reply with `$S read task-<slug>` and find the report lines.
   No `RESULT` line counts as failed. On `needs-user`, tell the user now, with
   the command from `USER:`. They can run it in pi's pane as `!<command>`: a
   `!` command runs outside pi's sandbox, and pi reads its output and carries
   on. If they are not around, go on with whatever does not depend on it, and
   list the command in your final report for them to run. Never run it
   yourself through pi, and never answer for them.
7. **Check the effect yourself**, with your own access, whatever `RESULT`
   says. pi's report is a claim, and pi does an instruction as written even
   when it is wrong for the code. So is a report that pi ran something (a
   test, a check, a build): find the command and its output in pi's session
   (`$S read task-<slug> --all` lists its tool calls) before you believe it.
   pi has reported runs it never made. If the check fails, send the rework to the
   same session (pi still has the files and its reasoning loaded) and check
   again.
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
- The session name, pi's model and the tools it had.
- Last, every command still waiting on the user (pi's `USER:` lines), each
  with its folder.
