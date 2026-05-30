from __future__ import annotations

import os
import signal
import subprocess
import sys
import uuid


class Executor:
    def __init__(self, shell: str = "/bin/bash") -> None:
        self._process = subprocess.Popen(
            [shell, "--noprofile", "--norc"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            start_new_session=True,
        )

    def run(self, command: str) -> None:
        if self._process.stdin is None or self._process.stdout is None:
            raise RuntimeError("shell pipes are closed")

        marker = f"__VOICESHELL_DONE_{uuid.uuid4().hex}__"
        self._process.stdin.write(command)
        self._process.stdin.write("\n")
        self._process.stdin.write(f"printf '\\n{marker}:%s\\n' \"$?\"\n")
        self._process.stdin.flush()

        for line in self._process.stdout:
            if marker in line:
                before_marker = line.split(marker, 1)[0]
                if before_marker:
                    sys.stdout.write(before_marker)
                    sys.stdout.flush()
                return
            sys.stdout.write(line)
            sys.stdout.flush()

    def request_stop(self) -> None:
        if self._process.poll() is not None:
            return

        try:
            os.killpg(self._process.pid, signal.SIGTERM)
        except ProcessLookupError:
            return

    def close(self) -> None:
        if self._process.poll() is not None:
            return

        if self._process.stdin is not None:
            try:
                self._process.stdin.write("exit\n")
                self._process.stdin.flush()
            except (BrokenPipeError, OSError):
                pass

        try:
            self._process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            self.request_stop()
            try:
                self._process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                os.killpg(self._process.pid, signal.SIGKILL)
                self._process.wait(timeout=1)
