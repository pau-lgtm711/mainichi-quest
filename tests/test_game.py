import unittest
from datetime import datetime, timezone

from game import level_info, today


class GameTests(unittest.TestCase):
    def test_level_boundary(self):
        self.assertEqual(level_info(99)["level"], 1)
        self.assertEqual(level_info(100)["level"], 2)

    def test_date_uses_manila_time(self):
        utc_time = datetime(2026, 12, 31, 16, 30, tzinfo=timezone.utc)
        self.assertEqual(today(utc_time), "2027-01-01")