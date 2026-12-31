"""Execution budgets for the journal's local learning workers on POSIX hosts."""
import math
import os
import selectors
import signal
import subprocess
import time


LEARNING_OPERATIONS = frozenset(("journal.preference", "journal.graph", "journal.learning-lineage"))


class NodeBudget:
    """One deadline and two byte allowances shared by every worker in a node."""

    def __init__(self, limits, clock=time.monotonic):
        seconds = limits["timeout_seconds"]
        if type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds <= 0:
            raise ValueError("INVALID_NODE_DEADLINE")
        self._clock = clock
        self._expires = clock() + seconds
        self.input_left = limits["input_bytes_max"]
        self.output_left = limits["output_bytes_max"]
        for count in (self.input_left, self.output_left):
            if type(count) is not int or count < 0:
                raise ValueError("INVALID_NODE_BYTE_LIMIT")

    def remaining_time(self):
        seconds = self._expires - self._clock()
        if seconds <= 0:
            raise ValueError("NODE_DEADLINE_EXCEEDED")
        return seconds

    def admit_request(self, request):
        self.remaining_time()
        if len(request) > self.input_left:
            raise ValueError("NODE_REQUEST_BYTES_EXCEEDED")
        self.input_left -= len(request)

    def capture(self, argv, cwd, env):
        """Bound the two pipes while reading them. A single lookahead byte detects overflow."""
        self.remaining_time()
        if os.name != "posix":
            raise ValueError("LEARNING_WORKER_PLATFORM_REQUIRES_POSIX")
        with subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              start_new_session=True) as process:
            stdout, stderr = bytearray(), bytearray()
            try:
                with selectors.DefaultSelector() as streams:
                    streams.register(process.stdout, selectors.EVENT_READ, stdout)
                    streams.register(process.stderr, selectors.EVENT_READ, stderr)
                    while streams.get_map():
                        for key, _ in streams.select(self.remaining_time()):
                            self.remaining_time()
                            chunk = os.read(key.fd, min(64 * 1024, self.output_left + 1))
                            if not chunk:
                                streams.unregister(key.fileobj)
                            else:
                                if len(chunk) > self.output_left:
                                    raise ValueError("NODE_CAPTURE_BYTES_EXCEEDED")
                                key.data.extend(chunk)
                                self.output_left -= len(chunk)
                try:
                    code = process.wait(timeout=self.remaining_time())
                except subprocess.TimeoutExpired as error:
                    raise ValueError("NODE_DEADLINE_EXCEEDED") from error
                self.remaining_time()
                return subprocess.CompletedProcess(argv, code, bytes(stdout), bytes(stderr))
            except BaseException:
                # A worker may have spawned donor subprocesses sharing its pipes and session.
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                raise
