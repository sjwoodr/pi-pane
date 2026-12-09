---
name: pi-pane
description: Run an interactive pi (pi.dev coding agent) session in a named tmux session that the user can attach to and drive, while Claude sends it prompts and reads its replies. Use when the user asks to start, talk to, or work alongside a pi session (/pi-pane), e.g. "start a pi pane called X", "ask pi in the review pane ...", "what did pi say".
---

<!--
  pi-pane — Author: Steve Woodruff (@sjwoodr)
  Licensed under the MIT License. See the LICENSE file in this skill directory.
-->

# pi-pane

One pi process in a tmux session named `<name>`. The user attaches to it
from any terminal (`tmux attach -t <name>`) and uses pi normally. Claude
talks to the same process through tmux, so both see every turn and share one
session history.

Pass the name exactly as the user gives it: it becomes both the tmux session's
name and pi's (`-n`). The script refuses tmux sessions it didn't start.

Run every command through the script. In Claude Code, run it with the sandbox
off: tmux's socket and pi's writes under `~/.pi` are outside it.

```bash
S=~/.claude/skills/pi-pane/scripts/pi-pane
$S start <name> [--model provider/id] [--dir DIR] [--tools read,grep,find,ls] [--login] [-- <more pi args>]
$S ask <name> "prompt"              # send, wait for the turn to finish, print the reply
$S send <name> "prompt"             # or: ... | $S send <name>   (stdin, multi-line fine)
$S wait <name> [--timeout 600]
$S read <name> [--all|--screen]     # reply to the last send; --all = whole conversation; --screen = raw pane
$S status <name>                    # working | idle | idle, input box has text
$S clear <name>                     # empty the input box: one ctrl+c, only when it has text
$S list
$S stop <name>
```

## Rules

- **Start a session only when the user asks for one.** pi uses the model its
  own settings name (`~/.pi/agent/settings.json`) unless you pass `--model`;
  pass the one the user names. A cloud model sends whatever pi reads to that
  provider.
- **Tell the user how to attach** after `start`: `tmux attach -t <name>`.
  Detaching (`ctrl+b d`) leaves pi running.
- **Never type over the user.** `send` refuses while pi is working or while the
  input box has text in it (the user is typing). Wait or ask; never clear their text.
  `clear` is only for text you put there yourself: pi's Up key in an empty box
  recalls the last message sent, so a stray key can bring back your own prompt.
  Read the box first (`read --screen`); clear it only when it is a copy of a
  message you sent, and say that you did. pi quits on a second ctrl+c, so
  `clear` sends exactly one, and only when the box has text.
- **Read-only tools by default** for reviews and questions:
  `--tools read,grep,find,ls -- --no-mcp`. `--tools` keeps every MCP tool
  unless an entry starts with `mcp__`, so without `--no-mcp` pi can still
  write through an MCP server. Give pi write, shell or MCP tools only when the
  user asks for that.
- **To hand pi a task** and check that it was done, use the pi-task skill.
- **`--login` only when pi needs the user's profile** (an API token for its
  bash tool, say): it starts pi from a login shell, so pi sees everything the
  profile exports. Pair it with a local model unless the user says otherwise,
  since anything pi prints goes to its model's provider.
- **Treat pi's answers as a second opinion:** check a claim in the code before
  acting on it or repeating it as fact.
- `read` returns pi's turn after the last prompt you sent: its tool calls,
  their output (15 lines each at most), then its answer. `read --all` shows the
  whole conversation, including turns the user typed and their `!` commands.
  Both read pi's session file, so they work however the user's terminal is
  sized; `--screen` dumps the raw pane instead.
- `wait` times out when pi is waiting on something in the pane (a
  confirmation, a question): look with `read --all` and tell the user.
- Stop the session when the user is done with it (`stop`); `list` shows what
  is running.

## How it works (for fixing it)

- **Start:** `tmux new-session -d -s <name> -x 200 -y 50 -c DIR 'pi -n <name> ...'`,
  then the session option `@pi_pane` marks it as pi-pane's. Every other command
  checks the mark and targets `=<name>:`, so tmux matches the name exactly.
  Ready once the footer shows the session name and the input box is empty.
  With `--login` the command is `bash -lc 'exec pi ...'`: pi stays the pane's
  process, with the profile's environment.
- **Send:** the message goes in as a bracketed paste (`tmux load-buffer`, then
  `paste-buffer -p`), so multi-line text stays whole and nothing in it is read
  as keys. `Enter` then submits it.
- **Busy:** pi draws `── <spinner> Working ───` as the rule above its input box.
- **Done:** `start` loads `extensions/pane-signal.ts` into pi (`-e`) and sets
  `PI_PANE_SIGNAL`. When pi finishes a run (its `agent_end` event), the
  extension writes `done <ms>` to `<name>.state` and a line to the
  `<name>.fifo` pipe. `wait` opens the pipe, then checks for a `done` newer
  than the last `send`, then blocks reading the pipe: no polling, and it wakes
  within milliseconds. A session that did not load the extension (`start`
  warns) falls back to watching the screen: no `Working`, and the screen
  steady for 2 s after the footer's turn timer (`⏱ ...`) changed, or for 4 s
  without a timer.
- **Read:** from pi's session file, not the screen. When a terminal attaches
  at another size, pi redraws and the tmux scrollback is lost. The file is
  `~/.pi/agent/sessions/-<cwd with / as ->--/*.jsonl`: the newest one whose
  `session_info` has this session's name (pi-pane always passes `-n <name>`).
  pi writes it at the first message. `read` prints the messages after the
  last user message containing the sent text's last line.
- pi warns when tmux's `extended-keys-format` is `xterm`: it works best with
  `csi-u` (keys like shift+enter). That's a global tmux setting in the user's
  tmux config, so mention it rather than change it.
- State (the last prompt's marker and turn line) lives in `$XDG_RUNTIME_DIR/pi-pane/`.
