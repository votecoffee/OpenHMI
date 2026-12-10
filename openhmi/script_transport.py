"""Length-prefixed private socket transport with a shared absolute deadline."""

import select
import struct
import time

from .script_protocol import MAX_FRAME, ProtocolError, decode, encode


class WorkerCancelled(RuntimeError):
    pass


def _wait(connection, *, writing, deadline, cancelled):
    while True:
        if cancelled is not None and cancelled():
            raise WorkerCancelled('Worker operation cancelled')
        remaining = None if deadline is None else deadline - time.monotonic()
        if remaining is not None and remaining <= 0:
            raise TimeoutError('Worker deadline exceeded')
        timeout = remaining
        if cancelled is not None:
            timeout = 0.05 if remaining is None else min(0.05, remaining)
        readable, writable, _ = select.select([] if writing else [connection],
                                             [connection] if writing else [], [], timeout)
        if readable or writable:
            return


def send_message(connection, message, *, deadline=None, cancelled=None):
    raw = encode(message)
    data = memoryview(struct.pack('!I', len(raw)) + raw)
    while data:
        _wait(connection, writing=True, deadline=deadline, cancelled=cancelled)
        try:
            count = connection.send(data)
        except BlockingIOError:
            continue
        if not count:
            raise EOFError('Worker socket closed during send')
        data = data[count:]


def _receive(connection, size, deadline, cancelled):
    result = bytearray()
    while len(result) < size:
        _wait(connection, writing=False, deadline=deadline, cancelled=cancelled)
        try:
            data = connection.recv(size - len(result))
        except BlockingIOError:
            continue
        if not data:
            raise EOFError('Worker socket closed during receive')
        result.extend(data)
    return bytes(result)


def receive_message(connection, *, deadline=None, cancelled=None):
    size, = struct.unpack('!I', _receive(connection, 4, deadline, cancelled))
    if not 0 < size <= MAX_FRAME:
        raise ProtocolError('Worker frame exceeds byte limit')
    return decode(_receive(connection, size, deadline, cancelled))
