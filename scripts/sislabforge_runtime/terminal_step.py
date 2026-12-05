#!/usr/bin/env python3
"""Run a native command in a PTY and optionally send its real terminal VINTR byte."""
import argparse
import errno
import json
import math
import os
from pathlib import Path
import pty
import select
import shutil
import signal
import sys
import termios
import time


def run(command, log, control, after):
    if not math.isfinite(after) or after <= 0:
        raise ValueError('El intervalo de interrupción debe ser finito y positivo.')
    fish = shutil.which('fish')
    if not fish:
        raise RuntimeError('No se encontró fish.')
    log, control = Path(log), Path(control)
    log.parent.mkdir(parents=True, exist_ok=True)
    pid, master = pty.fork()
    if pid == 0:
        # Child has its own session and controlling terminal. Fish executes the unmodified command.
        attrs = termios.tcgetattr(0)
        attrs[3] |= termios.ISIG
        attrs[6][termios.VINTR] = b'\x03'
        termios.tcsetattr(0, termios.TCSANOW, attrs)
        os.execv(fish, [fish, '--no-config', '-c', command])
    deadline = time.monotonic() + after
    interrupt_sent = False
    escalated = False
    ended = None
    eof = False
    try:
        with log.open('ab') as stream:
            while ended is None or not eof:
                if ended is None:
                    child, status = os.waitpid(pid, os.WNOHANG)
                    if child:
                        ended = os.waitstatus_to_exitcode(status)
                now = time.monotonic()
                if ended is None and not interrupt_sent and now >= deadline:
                    # Equivalent to pressing Ctrl+C: the PTY line discipline delivers SIGINT
                    # to its foreground process group and echoes ^C itself when configured.
                    os.write(master, b'\x03')
                    interrupt_sent = True
                if ended is None and interrupt_sent and not escalated and now >= deadline + 2:
                    os.killpg(pid, signal.SIGKILL)
                    escalated = True
                if not eof:
                    ready, _, _ = select.select([master], [], [], .02)
                    if ready:
                        try:
                            data = os.read(master, 65536)
                        except OSError as error:
                            if error.errno != errno.EIO:
                                raise
                            data = b''
                        if data:
                            stream.write(data)
                            os.write(sys.stdout.fileno(), data)
                        else:
                            eof = True
                elif ended is None:
                    time.sleep(.02)
        code = ended if ended >= 0 else 128 - ended
        control.parent.mkdir(parents=True, exist_ok=True)
        control.write_text(json.dumps({'exit_code': code, 'interrupt_sent': interrupt_sent,
                                       'interruption': 'ctrl-c' if interrupt_sent else None,
                                       'escalated': escalated}, indent=2))
        return code
    finally:
        os.close(master)
        if ended is None:
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            os.waitpid(pid, 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--command', required=True)
    parser.add_argument('--log', required=True)
    parser.add_argument('--control', required=True)
    parser.add_argument('--after', type=float, required=True)
    args = parser.parse_args()
    return run(args.command, args.log, args.control, args.after)


if __name__ == '__main__':
    raise SystemExit(main())
