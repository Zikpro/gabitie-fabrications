"""Oracle: the job form's WORKDAY formulas, worked by hand against the 2026-27 UK dates (5 Nov notes)."""

from datetime import date, timedelta

from frappe.tests.utils import FrappeTestCase

from fabrication_works.dates import dispatch_day, workday

CHRISTMAS_2026 = {date(2026, 12, 21) + timedelta(days=i) for i in range(12)}
HOLIDAYS = CHRISTMAS_2026 | {date(2027, 3, 26), date(2027, 3, 29)}


def worked(order, fabrication, finishing):
	end_fabrication = workday(order, fabrication, HOLIDAYS)
	end_finishing = workday(end_fabrication, finishing, HOLIDAYS)
	return dispatch_day(end_finishing, HOLIDAYS)


class TestDates(FrappeTestCase):
	def test_hand_worked_examples(self):
		self.assertEqual(worked(date(2026, 11, 2), 25, 5), date(2026, 12, 18))
		self.assertEqual(worked(date(2026, 11, 16), 25, 5), date(2027, 1, 15))
		self.assertEqual(worked(date(2026, 11, 9), 20, 0), date(2026, 12, 11))

	def test_good_friday_moves_dispatch_to_thursday(self):
		self.assertEqual(worked(date(2027, 2, 15), 25, 0), date(2027, 3, 25))

	def test_start_date_is_excluded(self):
		self.assertEqual(workday(date(2026, 11, 2), 1, set()), date(2026, 11, 3))

	def test_zero_days_returns_the_start(self):
		self.assertEqual(workday(date(2026, 11, 7), 0, set()), date(2026, 11, 7))

	def test_friday_rolls_over_the_weekend(self):
		self.assertEqual(workday(date(2026, 11, 6), 1, set()), date(2026, 11, 9))

	def test_finishing_on_a_friday_dispatches_that_friday(self):
		self.assertEqual(dispatch_day(date(2026, 11, 6), set()), date(2026, 11, 6))

	def test_monday_finish_dispatches_that_week(self):
		self.assertEqual(dispatch_day(date(2026, 11, 2), set()), date(2026, 11, 6))

	def test_weekend_finish_dispatches_the_next_friday(self):
		self.assertEqual(dispatch_day(date(2026, 11, 7), set()), date(2026, 11, 13))
		self.assertEqual(dispatch_day(date(2026, 11, 8), set()), date(2026, 11, 13))
