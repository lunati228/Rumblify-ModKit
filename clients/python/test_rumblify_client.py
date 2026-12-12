"""The Python client's send calls return False instead of raising into the game's script.

Run: python -m unittest discover -s clients/python
"""
import json
import socket
import unittest

from rumblify_client import RumblifyClient


class RumblifyClientTests(unittest.TestCase):
    def setUp(self):
        self.receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.receiver.bind(("127.0.0.1", 0))
        self.receiver.settimeout(5)
        self.addCleanup(self.receiver.close)
        self.client = RumblifyClient("unit-game", port=self.receiver.getsockname()[1])
        self.addCleanup(self.client.close)

    def received(self):
        return json.loads(self.receiver.recv(4096).decode("utf-8"))

    def test_a_state_reaches_the_port(self):
        self.assertTrue(self.client.send_state(ammo=3, weapon_id="pistol"))
        packet = self.received()
        self.assertEqual(("state", 3, "pistol", 0), (packet["pkt"], packet["ammo"], packet["weapon_id"], packet["seq"]))

    def test_sends_after_close_return_false(self):
        self.client.close()
        self.assertFalse(self.client.send_state(ammo=1))
        self.assertFalse(self.client.send_off())
        self.client.close()  # a second close is harmless

    def test_bad_values_return_false_and_send_nothing(self):
        self.assertFalse(self.client.send_state(ammo=None))
        self.assertFalse(self.client.send_state(ammo="many"))
        self.assertFalse(self.client.send_effect(left={"strength": 50}))  # no preset
        self.assertFalse(self.client.send_effect(left={"preset": "bow", "strength": "x"}))
        self.assertFalse(self.client.send_event("fire", weapon_id="bad\ud800name"))  # a lone surrogate
        self.receiver.settimeout(0.2)
        with self.assertRaises(socket.timeout):
            self.receiver.recv(4096)

    def test_numeric_overflow_returns_false(self):
        for port in (-1, 65536):
            with self.subTest(port=port), RumblifyClient("unit-game", port=port) as client:
                self.assertFalse(client.send_off())
        self.assertFalse(self.client.send_state(ammo=float("inf")))

    def test_a_failed_send_keeps_the_sequence_going(self):
        self.assertFalse(self.client.send_state(ammo=None))
        self.assertTrue(self.client.send_state(ammo=2))
        self.assertEqual(2, self.received()["ammo"])

    def test_a_socket_error_returns_false(self):
        class FailingSocket:
            def sendto(self, *_):
                raise OSError("network stack unavailable")

            def close(self):
                pass

        self.client._sock.close()
        self.client._sock = FailingSocket()
        self.assertFalse(self.client.send_off())

    def test_the_constructor_still_refuses_an_empty_game(self):
        with self.assertRaises(ValueError):
            RumblifyClient(" ")


if __name__ == "__main__":
    unittest.main()
