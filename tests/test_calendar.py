import unittest
from datetime import date

from study_core import academic


class TeachingDayTest(unittest.TestCase):
    def test_term_start_is_day_one(self):
        self.assertEqual(academic.teaching_day(date(2026, 9, 7)), 1)

    def test_holiday_has_no_teaching_day(self):
        self.assertEqual(academic.teaching_day(date(2026, 10, 1)), 0)

    def test_makeup_saturday_counts(self):
        self.assertTrue(academic.is_teaching_day(date(2026, 9, 26)))

    def test_week_number(self):
        self.assertEqual(academic.week_of(date(2026, 9, 7)), 1)
        self.assertEqual(academic.week_of(date(2026, 9, 14)), 2)

    def test_week_range_length(self):
        start, end = academic.week_range(3)
        self.assertEqual((end - start).days, 6)


if __name__ == "__main__":
    unittest.main()
