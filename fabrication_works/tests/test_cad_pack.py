import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import getdate, nowdate

from fabrication_works.tests.helpers import COMPANY, ensure_world, new_pack


def amend(document):
	"""What the Amend button does: a draft copy pointing at the cancelled version."""
	copy = frappe.copy_doc(document)
	copy.docstatus = 0
	copy.amended_from = document.name
	return copy.insert()


class TestCADPack(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_world()

	def test_new_number_uses_the_works_order_series(self):
		pack = new_pack().insert()
		self.assertRegex(pack.name, r"^WO-\d{8}$")
		self.assertEqual(pack.works_order_no, pack.name)
		self.assertEqual(pack.version_no, 0)
		self.assertEqual(pack.status, "Draft")

	def test_revision_keeps_the_works_order_no_and_counts_the_version(self):
		first = new_pack().insert()
		first.submit()
		self.assertEqual(getdate(first.issue_date), getdate(nowdate()))
		first.cancel()
		first.reload()
		self.assertEqual(first.status, "Cancelled")

		second = amend(first)
		self.assertEqual(second.name, f"{first.name}-1")
		self.assertEqual(second.works_order_no, first.name)
		self.assertEqual(second.version_no, 1)
		self.assertEqual(second.status, "Draft")
		self.assertIsNone(second.issue_date)

	def test_works_order_no_and_version_cannot_be_set_from_outside(self):
		first = new_pack(works_order_no="WO-99999999", version_no=7).insert()
		self.assertEqual(first.works_order_no, first.name)
		self.assertEqual(first.version_no, 0)
		first.submit()
		first.cancel()

		copy = frappe.copy_doc(first)
		copy.docstatus = 0
		copy.amended_from = first.name
		copy.works_order_no = "WO-99999999"
		copy.version_no = 7
		copy.insert()
		self.assertEqual(copy.works_order_no, first.name)
		self.assertEqual(copy.version_no, 1)

	def test_a_second_revision_keeps_the_original_number(self):
		first = new_pack().insert()
		first.submit()
		first.cancel()
		second = amend(first)
		second.submit()
		second.cancel()
		third = amend(second)
		self.assertEqual(third.name, f"{first.name}-2")
		self.assertEqual(third.works_order_no, first.name)
		self.assertEqual(third.version_no, 2)

	def test_totals_come_from_the_rows(self):
		pack = new_pack(total_runs=99, total_landings=99)
		pack.append("runs", {"total_width_mm": 900})
		pack.append("runs", {"total_width_mm": 1000})
		pack.append("landings", {"width_mm": 950})
		pack.insert()
		self.assertEqual((pack.total_runs, pack.total_landings), (2, 1))

	def test_dates_match_the_hand_worked_example(self):
		pack = new_pack(order_date="2026-11-02", fabrication_working_days=25, finishing_working_days=5).insert()
		self.assertEqual(getdate(pack.dispatch_date), getdate("2026-12-18"))
		self.assertEqual(getdate(pack.fabrication_completion_date), getdate("2026-12-07"))
		self.assertEqual(getdate(pack.finishing_completion_date), getdate("2026-12-14"))

	def test_good_friday_gives_thursday(self):
		pack = new_pack(order_date="2027-02-15", fabrication_working_days=25, finishing_working_days=0).insert()
		self.assertEqual(getdate(pack.dispatch_date), getdate("2027-03-25"))

	def test_override_keeps_the_entered_dispatch_date(self):
		pack = new_pack(order_date="2026-11-02", fabrication_working_days=25, finishing_working_days=5, override_dispatch_date=1, dispatch_date="2026-12-23").insert()
		self.assertEqual(getdate(pack.dispatch_date), getdate("2026-12-23"))

	def test_unticking_override_goes_back_to_the_worked_out_date(self):
		pack = new_pack(order_date="2026-11-02", fabrication_working_days=25, finishing_working_days=5).insert()
		pack.override_dispatch_date = 1
		pack.dispatch_date = "2026-12-23"
		pack.save()
		self.assertEqual(getdate(pack.dispatch_date), getdate("2026-12-23"))
		pack.override_dispatch_date = 0
		pack.save()
		self.assertEqual(getdate(pack.dispatch_date), getdate("2026-12-18"))

	def test_ticking_override_on_an_old_job_is_not_refused(self):
		pack = new_pack(order_date="2026-11-02", fabrication_working_days=25, finishing_working_days=5).insert()
		frappe.db.set_value("Holiday List", "Fabrication Test Holidays", "from_date", "2027-01-01")
		try:
			pack.reload()
			pack.override_dispatch_date = 1
			pack.dispatch_date = "2026-12-23"
			pack.save()
			self.assertEqual(getdate(pack.dispatch_date), getdate("2026-12-23"))
		finally:
			frappe.db.set_value("Holiday List", "Fabrication Test Holidays", "from_date", "2026-05-01")

	def test_unticking_override_on_an_old_job_goes_back_without_the_holiday_list(self):
		# Found on the copy: an order dated before the current default Holiday List could not untick.
		pack = new_pack(order_date="2026-11-02", fabrication_working_days=25, finishing_working_days=5).insert()
		self.assertEqual(getdate(pack.worked_out_dispatch_date), getdate("2026-12-18"))
		pack.override_dispatch_date = 1
		pack.dispatch_date = "2026-12-23"
		pack.save()
		self.assertEqual(getdate(pack.worked_out_dispatch_date), getdate("2026-12-18"))
		frappe.db.set_value("Holiday List", "Fabrication Test Holidays", "from_date", "2027-01-01")
		try:
			pack.reload()
			pack.override_dispatch_date = 0
			pack.save()
			self.assertEqual(getdate(pack.dispatch_date), getdate("2026-12-18"))
		finally:
			frappe.db.set_value("Holiday List", "Fabrication Test Holidays", "from_date", "2026-05-01")

	def test_backfill_keeps_only_worked_out_dates_and_is_safe_twice(self):
		from fabrication_works.patches import keep_worked_out_dispatch_date

		plain = new_pack(order_date="2026-11-02", fabrication_working_days=25, finishing_working_days=5).insert()
		overridden = new_pack(order_date="2026-11-02", fabrication_working_days=25, finishing_working_days=5, override_dispatch_date=1, dispatch_date="2026-12-23").insert()
		for name in (plain.name, overridden.name):
			frappe.db.set_value("CAD Pack", name, "worked_out_dispatch_date", None)
		keep_worked_out_dispatch_date.execute()
		keep_worked_out_dispatch_date.execute()
		self.assertEqual(getdate(frappe.db.get_value("CAD Pack", plain.name, "worked_out_dispatch_date")), getdate("2026-12-18"))
		self.assertIsNone(frappe.db.get_value("CAD Pack", overridden.name, "worked_out_dispatch_date"))

	def test_negative_days_are_refused_by_name_and_value(self):
		with self.assertRaises(frappe.ValidationError) as caught:
			new_pack(order_date="2026-11-02", fabrication_working_days=-1).insert()
		self.assertIn("-1", str(caught.exception))

	def test_date_beyond_the_holiday_list_is_refused_with_what_to_do(self):
		with self.assertRaises(frappe.ValidationError) as caught:
			new_pack(order_date="2027-04-20", fabrication_working_days=25, finishing_working_days=0).insert()
		self.assertIn("Holiday List", str(caught.exception))
		self.assertIn(COMPANY, str(caught.exception))

	def test_order_before_the_holiday_list_is_refused(self):
		with self.assertRaises(frappe.ValidationError) as caught:
			new_pack(order_date="2026-01-05", fabrication_working_days=5, finishing_working_days=0).insert()
		self.assertIn("first date", str(caught.exception))

	def test_revising_an_old_job_keeps_its_dates_when_the_inputs_did_not_change(self):
		first = new_pack(order_date="2026-11-02", fabrication_working_days=25, finishing_working_days=5).insert()
		first.submit()
		first.cancel()
		frappe.db.set_value("Holiday List", "Fabrication Test Holidays", "from_date", "2027-01-01")
		try:
			second = amend(first)
			self.assertEqual(getdate(second.dispatch_date), getdate("2026-12-18"))
		finally:
			frappe.db.set_value("Holiday List", "Fabrication Test Holidays", "from_date", "2026-05-01")

	def test_no_days_entered_leaves_the_dates_blank(self):
		pack = new_pack(order_date="2026-11-02").insert()
		self.assertIsNone(pack.dispatch_date)
		pack.reload()
		self.assertEqual(pack.fabrication_working_days, 0)
		pack.save()
		self.assertIsNone(pack.dispatch_date)
		self.assertIsNone(pack.fabrication_completion_date)

	def test_clearing_the_days_clears_the_worked_out_dates(self):
		pack = new_pack(order_date="2026-11-02", fabrication_working_days=25, finishing_working_days=5).insert()
		self.assertTrue(pack.dispatch_date)
		pack.fabrication_working_days = 0
		pack.save()
		self.assertIsNone(pack.dispatch_date)

	def test_zero_finishing_days_still_works_out_dates(self):
		pack = new_pack(order_date="2026-11-09", fabrication_working_days=20, finishing_working_days=0).insert()
		self.assertEqual(getdate(pack.dispatch_date), getdate("2026-12-11"))
