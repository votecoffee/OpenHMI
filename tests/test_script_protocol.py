"""Offline wire contracts, framing, byte limits and cancellation."""
import json
import socket
import struct
from threading import Event
import time
import unittest

from pydantic import ValidationError

from openhmi.script_protocol import (MAX_FRAME, Invoke, ProtocolError, Ready, Result,
                                     WorkerContext, decode, encode, json_value)
from openhmi.script_transport import (WorkerCancelled, receive_message, send_message)

CONTEXT = dict(project_instance='a' * 32, active_revision=3, user='operator', groups=['Setup'])


class ScriptProtocolTests(unittest.TestCase):
    def request(self):
        return dict(version=1, kind='invoke', request_id='b' * 32, action='calculate',
                    context=CONTEXT, payload={'text': '工位 001', 'zero': 0, 'off': False})

    def test_round_trip_retains_typed_values_and_identity(self):
        request = Invoke(**self.request())
        self.assertEqual(decode(encode(request)), request)
        self.assertEqual(decode(encode(request)).context.groups, ['Setup'])

    def test_version_kind_extra_identity_and_context_are_strict(self):
        for field, value in [('version', True), ('version', '1'), ('version', 2),
                             ('kind', 'write_tag'), ('request_id', '../tag'),
                             ('extra', 1), ('action', 'bad-name')]:
            data = self.request()
            data[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ProtocolError):
                decode(json.dumps(data).encode())
        for field, value in [('active_revision', True), ('active_revision', 0),
                             ('project_instance', 'other'), ('user', 'x' * 201),
                             ('groups', ['x'] * 101)]:
            context = {**CONTEXT, field: value}
            with self.subTest(field=field), self.assertRaises(ValidationError):
                WorkerContext(**context)

    def test_rejects_python_values_unsafe_numbers_and_excess_structure(self):
        deep = None
        for _ in range(18):
            deep = [deep]
        for value in [(1, 2), {1: 'key'}, float('nan'), float('inf'), 2 ** 53,
                      [0] * 4097, deep, {'value': object()}, ['x' * MAX_FRAME] * 2]:
            with self.subTest(value=type(value).__name__), self.assertRaises(ValueError):
                json_value(value)
        cyclic = []
        cyclic.append(cyclic)
        with self.assertRaises(ValueError):
            json_value(cyclic)

    def test_byte_limit_applies_to_utf8_not_character_count(self):
        result = Result(version=1, kind='result', request_id='a' * 32, value='工' * (MAX_FRAME // 3))
        with self.assertRaises(ProtocolError):
            encode(result)
        with self.assertRaises(ProtocolError):
            decode(b' ' * (MAX_FRAME + 1))

    def test_duplicate_keys_invalid_encoding_and_nonfinite_wire_values(self):
        for raw in [b'{"version":1,"version":1,"kind":"stop"}', b'\xff', b'[]',
                    b'{"version":1,"kind":"result","request_id":"' + b'a' * 32 + b'","value":NaN}']:
            with self.subTest(raw=raw[:40]), self.assertRaises(ProtocolError):
                decode(raw)

    def test_action_catalog_is_bounded_and_unique(self):
        action = dict(name='calculate', label='Calculate')
        for actions in [[action, action], [dict(name='a' + str(n), label='A') for n in range(101)]]:
            with self.assertRaises(ValidationError):
                Ready(version=1, kind='ready', actions=actions)

    def sockets(self):
        first, second = socket.socketpair()
        first.setblocking(False)
        second.setblocking(False)
        self.addCleanup(first.close)
        self.addCleanup(second.close)
        return first, second

    def test_framed_exchange_and_closed_peer(self):
        first, second = self.sockets()
        message = Invoke(**self.request())
        send_message(first, message, deadline=time.monotonic() + 1)
        self.assertEqual(receive_message(second, deadline=time.monotonic() + 1), message)
        first.close()
        with self.assertRaises(EOFError):
            receive_message(second, deadline=time.monotonic() + 1)

    def test_oversized_prefix_is_rejected_without_waiting_for_body(self):
        first, second = self.sockets()
        first.send(struct.pack('!I', MAX_FRAME + 1))
        with self.assertRaises(ProtocolError):
            receive_message(second, deadline=time.monotonic() + 1)

    def test_partial_frame_deadline_and_pre_cancelled_operation(self):
        first, second = self.sockets()
        first.send(struct.pack('!I', 100) + b'{')
        with self.assertRaises(TimeoutError):
            receive_message(second, deadline=time.monotonic() + 0.05)
        cancel = Event()
        cancel.set()
        with self.assertRaises(WorkerCancelled):
            send_message(first, Invoke(**self.request()), deadline=time.monotonic() + 1,
                         cancelled=cancel.is_set)

    def test_send_backpressure_obeys_the_same_absolute_deadline(self):
        first, second = self.sockets()
        first.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4096)
        second.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
        # Windows may accept a full frame despite SO_SNDBUF. Establish actual
        # backpressure rather than assuming the requested buffer is its capacity.
        for _ in range(256):
            try:
                first.send(b'x' * 65536)
            except BlockingIOError:
                break
        else:
            self.fail('Unable to establish bounded local socket backpressure')
        request = Invoke(**{**self.request(), 'payload': 'x' * 200_000})
        with self.assertRaises(TimeoutError):
            send_message(first, request, deadline=time.monotonic() + 0.05)


if __name__ == '__main__':
    unittest.main()
