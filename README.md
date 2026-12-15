# pi-pane

A Claude Code skill that runs an interactive [pi](https://pi.dev) session in a
named tmux session. You attach to it from any terminal and use pi as usual,
while Claude sends it prompts and reads its replies. It's one pi process with
one session history, so both of you see every turn.

## Requirements

- [tmux](https://github.com/tmux/tmux) (tested with 3.7)
- [pi](https://pi.dev) on `PATH` (tested with 1.8.0)
- Claude Code, to use it as a skill; the script also works on its own

## Install

```bash
git clone https://github.com/sjwoodr/pi-pane.git ~/.claude/skills/pi-pane
```

Claude Code picks it up as the `pi-pane` skill (`/pi-pane`).

`scripts/pp` lists every running pi, in tmux or not, and attaches you to the
tmux ones. To have it on your `PATH`:

```bash
ln -s ~/.claude/skills/pi-pane/scripts/pp ~/bin/pp
```

## Use

```bash
S=~/.claude/skills/pi-pane/scripts/pi-pane
$S start review --dir ~/src/myrepo --tools read,grep,find,ls -- --no-mcp
tmux attach -t review             # you: drive it, detach with ctrl+b d
$S ask review "Where is the retry logic for uploads?"
$S status review                  # working | idle | idle, input box has text
$S read review --all              # the whole conversation
$S stop review
```

| Command | What it does |
|---|---|
| `start <name> [--model M] [--dir D] [--tools LIST] [--login] [-- pi args]` | Starts `pi -n <name>` in a tmux session also named `<name>` and waits until it's ready. `--login` starts pi from a login shell, so it and its bash tool get what your profile sets (API tokens, say) when the tmux server's environment doesn't have it |
| `send <name> [message]` | Sends a message (argument or stdin, multi-line fine) as a bracketed paste, then Enter. Refuses while pi is working or someone is typing in its input box |
| `wait <name> [--timeout S]` | Waits for the turn to finish (default 600 s) |
| `read <name> [--all\|--screen]` | Prints pi's turn after the last message sent (tool calls, output, answer), the whole conversation, or the raw pane. Reads pi's session file, so a resized pane doesn't matter |
| `ask <name> [message]` | `send`, `wait` and `read` |
| `clear <name>` | Empties the input box with one ctrl+c, only when pi is idle and the box has text (a second ctrl+c would quit pi), and prints what it cleared. For a copy of your own last message that pi's Up key recalled, never for someone's typing |
| `status <name>`, `list`, `stop <name>` | What its names say |

The name is used as given, for both the tmux session and pi (letters, digits, `_` and `-`). `start` marks the tmux session as pi-pane's (the tmux option `@pi_pane`), and the other commands refuse any session without that mark, so `stop` can't end one of your other tmux sessions.

## pp: list and attach

```bash
pp                # menu of running pi sessions (fzf with a live preview, or a numbered list)
pp ls             # list them: name, tmux pane or terminal, working/idle, last active, model, directory
pp review         # attach straight to one: its pi name, its tmux session, or its number
pp kill review    # stop one, after asking (-f: no question, and even mid-turn)
```

In the fzf menu, `enter` attaches, `ctrl-x` stops the highlighted session,
`ctrl-r` refreshes the list and `esc` quits. In the numbered menu, type `N` to
attach, `k N` to stop or `r` to refresh. After a stop, the menu comes back.
`PP_NO_FZF=1` gives the numbered menu even when fzf is installed.

Stopping is careful:
- it refuses a pi that's mid-turn unless you add `-f`;
- it sends SIGTERM, and SIGKILL only if pi hasn't exited after 5 s;
- a pi-pane session's tmux session ends with it, but a pi in a pane of another
  tmux session, or outside tmux, leaves its shell behind;
- pi saves the conversation as it goes, so `pp` prints how to resume it
  (`pi --session <id>`).

It finds pi by process, so it also lists pi started outside pi-pane. For a pi
outside tmux it shows the terminal it's on (there's nothing to attach to).
Names and models come from pi's session files. A pi that hasn't been sent a
message yet has no file, so its name comes from its pi-pane tmux session
(which has pi's name) or the `-n` it was started with.

## pp-watch: follow a pi without attaching

```bash
pp-watch review         # last 10 steps, then each new one as pi writes it; ctrl-c stops
pp-watch 2 -n 0         # by number from `pp ls`, new steps only
pp-watch -v             # the only pi running, nothing shortened
```

Like `tail -f` on the conversation: user messages, pi's answers, its thinking
(shortened), tool calls (`$ command` for bash) and their output (the first few
lines; `-v` for all). It reads pi's session file, not the pane, so it never
touches the tmux session, a resize can't garble it, and it works for a pi
outside tmux too. pi writes a step once it's complete, so a long answer appears
all at once. It waits for the file if pi hasn't been sent a message yet, and
stops when pi exits. After `/new` or `/resume` in pi, run it again. To link it:
`ln -s ~/.claude/skills/pi-pane/scripts/pp-watch ~/bin/pp-watch`.

## pi-task: hand pi a task

The repo has a second skill, `pi-task`, for handing pi one unit of work and
checking that it was done. Claude starts a new pi-pane session with only the
tools the task needs, sends the task with a fixed report format, waits, then
checks the effect itself before telling you. To install it:

```bash
ln -s ~/.claude/skills/pi-pane/pi-task ~/.claude/skills/pi-task
```

Claude Code then picks it up as `/pi-task`.

`--tools` keeps pi's MCP tools unless an entry starts with `mcp__`, so a task
that needs one MCP tool lists it by its full name (`mcp__<server>__<tool>`),
and a session that must not reach MCP servers adds `-- --no-mcp`. pi-task also
picks pi's thinking level per task: `-- --thinking medium` for design work,
`low` for mechanical edits.

pi saves Claude tokens only when Claude's own turns are cheap: each one
re-reads Claude's whole context, so checking pi's work from a long session can
cost as much as doing the work. When Claude's context is large as a task
arrives, it asks first whether to `/compact`, `/clear` or go ahead.

## Groom ahead, run without Claude, verify fresh

pi-task spends Claude tokens on setup: reading the ticket, researching,
writing the brief. Three more pieces move that work to a day with capacity to
spare and leave only a cheap check for the day the work runs. They need Jira:
the brief lives in a ticket comment.

1. `/pi-groom KEY` (skill): Claude researches the ticket, decides the design
   and posts a `[pi-brief v1]` code block on it, with the tools pi gets, the
   files it touches and the commands that check the result.
2. `pi-task-run KEY` (script, run it yourself from the repo): reads the newest
   brief, moves the ticket to its start status, makes the worktree, starts pi
   with the brief's tools, sends the brief, waits and prints pi's report. No
   Claude involved. It reads only briefs posted by the account that owns the
   Jira token, since pi works outside Claude Code's permission prompts, and it
   refuses a brief when the files it names have changed on the default branch
   since it was groomed (`--force` overrides). `--dry-run` shows the plan.
3. `/pi-verify KEY` (skill, in a fresh session): reads the brief and pi's
   report, checks the diff, runs the brief's checks, then commits, pushes and
   opens the pull request, or sends pi the rework.
4. `/pi-rework KEY` (skill, in a fresh session, once the pull request has
   review comments): decides each comment (fix, decline or ask, checked
   first), and posts a rework brief (`rework:` and `round:` in its header)
   and the drafted replies (`[pi-replies v1]`) on the ticket. `pi-task-run
   KEY` then runs pi in the pull request's worktree, refusing one with
   uncommitted changes or whose branch moved since the triage, and leaves the
   ticket's status alone. `/pi-verify KEY` checks the fixes, pushes them and
   posts each reply in its comment's thread.

```bash
ln -s ~/.claude/skills/pi-pane/pi-groom ~/.claude/skills/pi-groom
ln -s ~/.claude/skills/pi-pane/pi-verify ~/.claude/skills/pi-verify
ln -s ~/.claude/skills/pi-pane/pi-rework ~/.claude/skills/pi-rework
ln -s ~/.claude/skills/pi-pane/scripts/pi-task-run ~/bin/pi-task-run
```

`pi-task-run` reads its settings from the environment (`pi-task-run --help`
lists them all):

| Variable | |
|---|---|
| `JIRA_BASE_URL` | required, e.g. `https://example.atlassian.net` |
| `JIRA_EMAIL` | required, the token owner's login |
| `JIRA_API_TOKEN` or `JIRA_TOKEN_CMD` | the token, or a command that prints it (a keyring helper, say) |
| `PI_JIRA_START_STATUS` | status to move the ticket to; default `In Progress`, `none` skips it |
| `PI_JIRA_START_TRANSITION` | transition id, when several lead to that status |
| `PI_WT_NEW` | command that creates `.worktrees/{key}-{slug}`; default `git worktree add -b {key}-{slug}` off origin's default branch |
| `PI_WT_SETUP` | command run in the worktree, with network, before pi starts (pi has none), e.g. a package install; a failure stops the run before pi starts |
| `PI_TASK_LOG` | the run log; default `$XDG_DATA_HOME/pi-task/runs.jsonl`, or `~/.local/share/pi-task/runs.jsonl` |

### The run log

Each ticket adds JSON lines to the run log, for analytics later: `groom`
(pi-groom: the brief's size, tools and thinking, the comment and the Claude
session), `start`, `end` when `pi-task-run` waits, and `verify` (pi-verify:
outcome, rework rounds, pull request, the Claude session). `end` and `verify`
also carry pi's stats from its own session files: model, turns, tool calls,
input, cache-read and output tokens, peak context, model and wall time. The
Claude session id names that session's transcript, for its own token use.
A review round adds `rework-groom`, `rework-start`, `rework-end` and
`rework-verify`, each with its `round` and pull request; their pi stats count
only the sessions that round started.

`pi-task-stats` (link it into your PATH like `pi-task-run`) prints one row per
ticket and the totals: outcome, rework, pi's model, turns, tokens and time,
and Claude's tokens for the groom and the verify. Claude's are read from the
transcripts, counted only from the `/pi-groom` or `/pi-verify` invocation to
the next prompt you typed. Review rounds are their own phase (`rev`, and
`review` for Claude's triage and verify tokens), added to pi's totals, so a
pull request that passed verify but needed review fixes shows that cost.
`--json` gives the joined records.

## How it knows a turn is done

`start` loads a small extension of pi-pane's own, `extensions/pane-signal.ts`.
When pi finishes a run, it writes the time to a state file and a line to a
named pipe in pi-pane's state folder (`$XDG_RUNTIME_DIR/pi-pane`), and `wait`
blocks reading that pipe, so it wakes as soon as pi is done without polling.
Run `wait` in the background and you are told when pi finishes.

If pi did not load the extension, `start` says so and `wait` watches the screen
instead: pi draws `── <spinner> Working ───` above its input box while it
works, and a turn is done when that's gone and the screen has been steady for
2 seconds after the footer's turn timer (`⏱ ...`, from a turn-timer extension
such as pi-tacklebox's) changed, or for 4 seconds without a timer.

pi works best when tmux sets `extended-keys-format csi-u`
(`set -g extended-keys-format csi-u` in your tmux config); pi warns when it
doesn't.

## See also

- [pi-tacklebox](https://github.com/sjwoodr/pi-tacklebox): extensions for pi, mostly for local
  models on Ollama: a thinking-token cap, a turn timer, nudges for broken tool calls, background
  jobs, a sandbox and more. Its turn-timer is the footer timer pi-pane watches.

## License

MIT, see [LICENSE](LICENSE).
