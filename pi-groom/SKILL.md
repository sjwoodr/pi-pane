---
name: pi-groom
description: Groom a Jira ticket for pi ahead of time. Do the research and design now, then post a [pi-brief v1] comment that the pi-task-run script starts pi from with no Claude tokens, and that /pi-verify checks against. Use when the user runs /pi-groom KEY or asks to groom or prep a ticket for pi.
---

<!--
  pi-groom — Author: Steve Woodruff (@sjwoodr)
  Licensed under the MIT License. See the LICENSE file in the repository root.
-->

# pi-groom

Groom when there is session capacity to spare, so the run itself
(`pi-task-run KEY`, a plain script) and the check (`/pi-verify KEY`) stay
cheap. Spend the thinking here. The brief must stand on its own, because pi
gets nothing else: no memory, no credentials, no network, no MCP unless the
brief names an `mcp__` tool, and only the repo's own context files.

## Steps

1. Read the ticket and ALL its comments. If a `[pi-brief v1]` comment exists,
   this is a re-groom: say what changed since it. When it is a refresh because
   `pi-task-run` refused the brief as stale, start from that brief, not from
   scratch: read only `git diff <groomed sha> origin/main -- <its files>`,
   change the lines of the brief that diff affects, and post it again with
   the new `groomed:` sha. Redo research only where the diff calls for it.
2. Decide whether pi fits. It does not, so say so and stop, when the work
   needs credentials, network, cloud or infrastructure commands, or the
   tracker mid-task; when a design question is still open (ask the user
   instead); or when it is too big for one session (split the ticket first).
3. Research, with your own access, everything pi would otherwise have to find
   out: where the code is (a code-mapping tool if you have one), the house
   pattern to copy, facts that need credentials. Put each finding in the brief
   as a fact with its evidence, so pi never has to look it up.
4. Make the design decisions. The brief tells pi what to do, not what to
   consider. Trade-offs go in the findings, not to pi as open questions.
5. Post ONE comment on the ticket with whichever Jira tool is connected: a
   short `## Findings` section for humans (what you checked, what you decided
   and why), then the brief as a code block (a fenced block in markdown). The
   script reads only code blocks, only in comments by the token's owner (the
   user), newest first, so a re-groom is just a new comment.
6. Dry-run it from the repo: `pi-task-run KEY --dry-run`. It must parse and
   print the message. Fix and re-post if not. Then log the groom:
   `pi-task-run KEY --log groom comment=<comment id> claude_session=$CLAUDE_CODE_SESSION_ID`.
7. Tell the user: the ticket is groomed, the one-line plan, and the command
   to run, `pi-task-run KEY`.

## Brief format

```
[pi-brief v1]
groomed: 2026-12-11 @ <short sha of the default branch you researched>
slug: kebab-case-branch-slug
tools: read,edit,grep,bash
thinking: medium
files: path/one.ts, path/two.yml
---
Task: <the goal, one sentence>
Details:
- <exact paths, symbols, values, the design decided in step 4>
- <the findings pi needs, as facts>
- <the tests or checks pi should run itself, as exact commands>
Done means: <the effect, as the verifier will check it>
Check:
  <commands /pi-verify runs, one per line, from the worktree root>
```

- `tools`: the fewest pi needs (`read,edit,grep` for an edit; add `bash` only
  to run tests or checks; `write` only for new files).
- `thinking`: `medium` for design (new logic, several files, tests), `low`
  for a mechanical edit.
- `files`: every file pi will change or depends on. The script refuses the
  brief when the default branch has changed one of them since `groomed`
  (`--force` overrides).
- No secrets and no customer data: the brief is a ticket comment.
- The script appends the tool limit, the "don't guess" rule and the four
  RESULT/CHANGED/CHECK/USER lines itself. Don't repeat them.
