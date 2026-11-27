from __future__ import annotations

import unittest
from unittest.mock import patch

from hands.mixxx_control import (
    MixxxControl,
    MixxxControlUnavailable,
    discover_mixxx_control_port,
    mixxx_listener_ports,
    mixxx_process_ids,
    plan_control_port,
)


class MixxxControlPortTest(unittest.TestCase):
    def test_subscription_event_interleaved_before_ack_is_not_lost(self) -> None:
        class FakeSocket:
            def __init__(self) -> None:
                self.payload = (
                    b'{"event":"change","group":"[Channel1]",'
                    b'"key":"beat_active","value":1.0}\n'
                    b'{"ok":true}\n'
                )

            def sendall(self, _payload: bytes) -> None:
                pass

            def recv(self, _size: int) -> bytes:
                payload, self.payload = self.payload, b""
                return payload

            def close(self) -> None:
                pass

        with patch("hands.mixxx_control.socket.create_connection", return_value=FakeSocket()):
            mixxx = MixxxControl()
            mixxx.subscribe("[Channel1]", "beat_active")
            event = next(mixxx.events())

        self.assertEqual(event["key"], "beat_active")
        self.assertEqual(event["value"], 1.0)

    def test_interrupted_get_poisoned_socket_is_never_reused_for_cleanup(self):
        class Sock:
            def __init__(self, interrupt=False):
                self.interrupt=interrupt;self.sent=[];self.closed=False
            def sendall(self,payload):self.sent.append(payload)
            def recv(self,n):
                if self.interrupt:raise KeyboardInterrupt()
                return b'{"ok":true,"value":1}\n'
            def close(self):self.closed=True
        old, fresh = Sock(True), Sock()
        with patch("hands.mixxx_control.socket.create_connection", side_effect=[old,fresh]):
            api=MixxxControl(port=12001)
            with self.assertRaises(KeyboardInterrupt):api.get("[Channel1]","play")
            self.assertTrue(old.closed)
            from hands.mixxx_control import MixxxControlError
            with self.assertRaisesRegex(MixxxControlError,"unusable"):
                api.set("[EffectRack1_EffectUnit2]","mix",0)
            self.assertEqual(len(old.sent),1)
            with api.fresh() as independent:
                self.assertEqual(independent.port,12001)
                self.assertEqual(independent.get("[Channel1]","play"),1.)

    def test_get_ack_without_value_is_protocol_error_not_keyerror(self):
        from hands.mixxx_control import MixxxControlError
        from unittest.mock import Mock
        sock=Mock()
        sock.recv.return_value=b'{"ok":true}\n'
        with patch("hands.mixxx_control.socket.create_connection",return_value=sock):
            api=MixxxControl()
            with self.assertRaisesRegex(MixxxControlError,"GET reply missing value"):
                api.get("[Channel1]","play")
            sock.close.assert_called_once()

    def test_process_and_owned_listener_candidates(self) -> None:
        ps = "  12 /Applications/Mixxx.app/Contents/MacOS/Mixxx /Applications/Mixxx.app/Contents/MacOS/Mixxx\n  99 python python worker.py\n"
        self.assertEqual(mixxx_process_ids(ps_output=ps), [12])
        lsof = "p12\nn127.0.0.1:10443\nn*:8787\n"
        self.assertEqual(mixxx_listener_ports(12, lsof_output=lsof), [8787, 10443])

    def test_discovers_validated_non_default_owned_listener(self) -> None:
        probed: list[int] = []

        def probe(port: int) -> bool:
            probed.append(port)
            return port == 10443

        port = discover_mixxx_control_port(
            preferred=9995,
            process_ids=[12],
            listener_lookup=lambda _pid: [8787, 10443],
            probe=probe,
        )
        self.assertEqual(port, 10443)
        self.assertEqual(probed, [9995, 8787, 10443])

    def test_does_not_accept_arbitrary_open_listener(self) -> None:
        with self.assertRaises(MixxxControlUnavailable):
            discover_mixxx_control_port(
                process_ids=[12],
                listener_lookup=lambda _pid: [8787],
                probe=lambda _port: False,
            )

    def test_explicit_override_is_only_candidate(self) -> None:
        probed: list[int] = []
        port = discover_mixxx_control_port(
            preferred=9995,
            explicit=12001,
            process_ids=[12],
            listener_lookup=lambda _pid: [10443],
            probe=lambda candidate: probed.append(candidate) is None and candidate == 12001,
        )
        self.assertEqual(port, 12001)
        self.assertEqual(probed, [12001])

    def test_plan_metadata_port(self) -> None:
        self.assertEqual(
            plan_control_port({"runtime": {"mixxx_control_port": 10443}}),
            10443,
        )
        self.assertIsNone(plan_control_port({}))


if __name__ == "__main__":
    unittest.main()
