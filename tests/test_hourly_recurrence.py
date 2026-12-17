from __future__ import annotations

import contextlib
import io
import unittest
from types import SimpleNamespace
from unittest import mock

from helpers import load_module
from remctl_serialization import recurrence_from_row


class HourlyRecurrenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cli = load_module("remctl_hourly", "remctl")

    def test_parses_hourly_with_interval(self):
        self.assertEqual(self.cli.parse_recurrence("hourly"), {"frequency": "hourly", "interval": 1})
        self.assertEqual(self.cli.parse_recurrence("hourly x4"), {"frequency": "hourly", "interval": 4})
        self.assertEqual(
            self.cli.parse_recurrence('{"frequency": "hourly", "interval": 5}'),
            {"frequency": "hourly", "interval": 5},
        )

    def test_rejects_hourly_with_day_rules(self):
        self.assertIsNone(self.cli.parse_recurrence("hourly x4 mon,tue"))
        self.assertIsNone(self.cli.parse_recurrence({"frequency": "hourly", "daysOfWeek": [2]}))

    def test_hourly_is_a_private_only_change(self):
        args = SimpleNamespace(recurrence="hourly x4", private=False, private_metadata=False)
        self.assertEqual(self.cli.private_recurrence_from_args(args), {"frequency": "hourly", "interval": 4})
        self.assertTrue(self.cli.private_only_changes_from_args(args))
        with contextlib.redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
            self.cli.refuse_private_args_without_opt_in(args)
        self.assertIn("--private", stderr.getvalue())

    def test_daily_stays_on_eventkit(self):
        for value in ("daily", "weekly mon,fri", "clear"):
            with self.subTest(value=value):
                args = SimpleNamespace(recurrence=value)
                self.assertIsNone(self.cli.private_recurrence_from_args(args))

    def test_apply_private_changes_sends_set_recurrence(self):
        args = SimpleNamespace(recurrence="hourly x4", private=True)
        with mock.patch.object(self.cli, "private_action", return_value={"status": "updated"}) as action:
            self.cli.apply_private_changes("CK-1", args)
        payloads = [call.args[0] for call in action.call_args_list]
        self.assertIn(
            {"action": "set_recurrence", "id": "CK-1", "frequency": 4, "interval": 4},
            payloads,
        )

    def test_serializes_stored_hourly_rule(self):
        row = {"recurrence_frequency": 4, "recurrence_interval": 4}
        self.assertEqual(recurrence_from_row(row)["frequency"], "hourly")


if __name__ == "__main__":
    unittest.main()
