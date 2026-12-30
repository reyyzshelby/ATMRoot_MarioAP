"""Pengujian input PIN pada antarmuka terminal."""

import io
import sys
import types
import unittest
from unittest import mock

import atm_terminal


class TerminalPinTests(unittest.TestCase):
    def test_read_pin_falls_back_to_input_when_stdin_not_tty(self):
        with mock.patch.object(sys, "stdin", io.StringIO("1234\n")), \
                mock.patch.object(sys, "stdout", io.StringIO()) as output:
            self.assertEqual(atm_terminal._read_pin("PIN: "), "1234")
            self.assertIn("PIN: ", output.getvalue())

    def test_read_pin_falls_back_when_stdin_is_not_windows_console(self):
        fake_stdin = mock.Mock()
        fake_stdin.isatty.return_value = True
        with mock.patch.object(sys, "stdin", fake_stdin), \
                mock.patch.object(sys, "platform", "win32"), \
                mock.patch("atm_terminal._is_console_input", return_value=False), \
                mock.patch("builtins.input", return_value="1234") as fake_input:
            self.assertEqual(atm_terminal._read_pin("PIN: "), "1234")
            fake_input.assert_called_once_with("PIN: ")

    def test_read_masked_echoes_stars_and_handles_backspace(self):
        keys = iter(["1", "2", "\b", "3", "\r"])
        with mock.patch.object(sys, "stdout", io.StringIO()) as output:
            pin = atm_terminal._read_masked("PIN: ", lambda: next(keys))
        self.assertEqual(pin, "13")
        self.assertEqual(output.getvalue(), "PIN: **\b \b*\n")

    def test_read_masked_ignores_backspace_on_empty_pin(self):
        keys = iter(["\b", "5", "\r"])
        with mock.patch.object(sys, "stdout", io.StringIO()) as output:
            pin = atm_terminal._read_masked("PIN: ", lambda: next(keys))
        self.assertEqual(pin, "5")
        self.assertEqual(output.getvalue(), "PIN: *\n")

    def test_read_masked_ctrl_c_raises_keyboard_interrupt(self):
        with mock.patch.object(sys, "stdout", io.StringIO()):
            with self.assertRaises(KeyboardInterrupt):
                atm_terminal._read_masked("PIN: ", lambda: "\x03")

    def test_read_pin_windows_console_echoes_stars(self):
        fake_windows = types.SimpleNamespace(getwch=mock.Mock(side_effect=["\xe0", "K", "1", "2", "\r"]))
        fake_stdin = mock.Mock()
        fake_stdin.isatty.return_value = True
        with mock.patch.object(sys, "stdin", fake_stdin), \
                mock.patch.object(sys, "stdout", io.StringIO()) as output, \
                mock.patch.object(sys, "platform", "win32"), \
                mock.patch("atm_terminal._is_console_input", return_value=True), \
                mock.patch.dict(sys.modules, {"msvcrt": fake_windows}):
            self.assertEqual(atm_terminal._read_pin("PIN: "), "12")
        self.assertEqual(output.getvalue(), "PIN: **\n")
        self.assertEqual(fake_windows.getwch.call_count, 5)

    def test_read_pin_posix_uses_cbreak_and_restores_terminal(self):
        fake_termios = types.SimpleNamespace(
            tcgetattr=mock.Mock(return_value=["old"]),
            tcsetattr=mock.Mock(),
            TCSADRAIN=1,
        )
        fake_tty = types.SimpleNamespace(setcbreak=mock.Mock())
        fake_stdin = mock.Mock()
        fake_stdin.isatty.return_value = True
        fake_stdin.fileno.return_value = 7
        fake_stdin.read.side_effect = ["1", "2", "\r"]
        with mock.patch.object(sys, "stdin", fake_stdin), \
                mock.patch.object(sys, "stdout", io.StringIO()) as output, \
                mock.patch.object(sys, "platform", "linux"), \
                mock.patch.dict(sys.modules, {"termios": fake_termios, "tty": fake_tty}):
            self.assertEqual(atm_terminal._read_pin("PIN: "), "12")
        self.assertEqual(output.getvalue(), "PIN: **\n")
        fake_tty.setcbreak.assert_called_once_with(7)
        fake_termios.tcsetattr.assert_called_once_with(7, 1, ["old"])


if __name__ == "__main__":
    unittest.main()
