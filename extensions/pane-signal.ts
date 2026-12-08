// pi-pane's run signal. pi-pane starts pi with `-e` pointing here and with
// PI_PANE_SIGNAL set to <pi-pane state folder>/<session name>. When pi
// finishes a run (agent_end), this records the time in <base>.state and
// writes a line to the <base>.fifo named pipe if `pi-pane wait` has it open,
// so the wait blocks on the pipe instead of watching the screen.
import { closeSync, constants, openSync, writeFileSync, writeSync } from 'node:fs';

export default function (pi: { on(event: string, handler: () => unknown): void }) {
  const base = process.env.PI_PANE_SIGNAL;
  if (!base) return;
  const state = (s: string) => {
    try { writeFileSync(`${base}.state`, `${s} ${Date.now()}\n`); } catch { /* folder gone: stopped */ }
  };
  state('ready');
  pi.on('agent_start', async () => state('working'));
  pi.on('agent_end', async () => {
    state('done');
    try {
      // Non-blocking: with no waiter on the pipe the open fails, and the state
      // file is enough for the next wait.
      const fd = openSync(`${base}.fifo`, constants.O_WRONLY | constants.O_NONBLOCK);
      try { writeSync(fd, 'done\n'); } finally { closeSync(fd); }
    } catch { /* no waiter */ }
  });
}
