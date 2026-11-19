"""Jodie 18 Nov: daily alerts at 9:15 survive a deploy; Tape Measure Equipment Issue keeps its own numbering
and records, and new issues get a separate TAPE- Issue No."""
from unittest.mock import patch

import frappe
from frappe.core.doctype.scheduled_job_type.scheduled_job_type import sync_jobs
from frappe.tests.utils import FrappeTestCase

from fabrication_works import site_setup
from fabrication_works.site_setup import ALERTS_AT, DAILY_ALERTS, TAPE, TAPE_FIELD


def make_tape_doctype():
	"""The DocType as on the client site: custom, numbered 1, 2, 3 by autoincrement."""
	if frappe.db.exists("DocType", TAPE):
		return
	frappe.get_doc({
		"doctype": "DocType", "name": TAPE, "module": "Fabrication Works", "custom": 1, "autoname": "autoincrement",
		"fields": [{"fieldname": "issued_to", "label": "Issued To", "fieldtype": "Data"}],
		"permissions": [{"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1}],
	}).insert()


class TestSiteSetup(FrappeTestCase):
	def job(self):
		return frappe.db.get_value("Scheduled Job Type", {"method": DAILY_ALERTS}, ["frequency", "cron_format"], as_dict=True)

	def test_daily_alerts_run_at_915_after_a_deploy_resets_them(self):
		sync_jobs()  # what migrate does first: back to the hook's "Daily"
		self.assertEqual(self.job().frequency, "Daily")
		site_setup.apply()  # then after_migrate
		self.assertEqual((self.job().frequency, self.job().cron_format), ("Cron", ALERTS_AT))
		site_setup.apply()  # twice is harmless
		self.assertEqual((self.job().frequency, self.job().cron_format), ("Cron", ALERTS_AT))

	def test_a_site_without_the_tape_form_gets_no_field_and_no_error(self):
		missing = "Tape Form Not On This Site"
		with patch.object(site_setup, "TAPE", missing):
			site_setup.apply()
		self.assertFalse(frappe.db.exists("Custom Field", {"dt": missing}))

	def test_new_tape_issue_gets_a_tape_number_and_old_ones_are_untouched(self):
		make_tape_doctype()
		# start from the client site as it is today: the form without the field (DDL here outlives a test run)
		for name in frappe.get_all("Custom Field", {"dt": TAPE, "fieldname": TAPE_FIELD}, pluck="name"):
			frappe.delete_doc("Custom Field", name, force=True)
		frappe.clear_cache(doctype=TAPE)
		frappe.db.sql(f"update `tab{TAPE}` set `{TAPE_FIELD}` = null") if frappe.db.has_column(TAPE, TAPE_FIELD) else None
		old = frappe.get_doc({"doctype": TAPE, "issued_to": "Before the change"}).insert()
		old2 = frappe.get_doc({"doctype": TAPE, "issued_to": "Also before"}).insert()
		site_setup.apply()
		site_setup.apply()
		self.assertEqual(frappe.db.count("Custom Field", {"dt": TAPE, "fieldname": TAPE_FIELD}), 1)
		new1 = frappe.get_doc({"doctype": TAPE, "issued_to": "Walk A"}).insert()
		new2 = frappe.get_doc({"doctype": TAPE, "issued_to": "Walk B"}).insert()
		self.assertRegex(new1.get(TAPE_FIELD), r"^TAPE-\d{4}$")
		self.assertEqual(int(new2.get(TAPE_FIELD)[5:]), int(new1.get(TAPE_FIELD)[5:]) + 1)
		# its own numbering carries on: 1, 2, 3 by autoincrement, not the TAPE- series
		self.assertEqual(int(new2.name), int(new1.name) + 1)
		self.assertEqual(int(new1.name), int(old2.name) + 1)
		old.reload()
		self.assertFalse(old.get(TAPE_FIELD))
		# issues saved before the change can still be edited, two of them with no Issue No.
		for doc in (old, old2):
			doc.issued_to += " (edited)"
			doc.save()
			self.assertFalse(frappe.db.get_value(TAPE, doc.name, TAPE_FIELD))
		# Duplicate in the Desk leaves no-copy fields out: a copy gets its own number on save
		copy = frappe.copy_doc(new1, ignore_no_copy=False)
		self.assertFalse(copy.get(TAPE_FIELD))
		copy.insert()
		self.assertEqual(int(copy.get(TAPE_FIELD)[5:]), int(new2.get(TAPE_FIELD)[5:]) + 1)

	def test_deploy_and_install_both_run_it(self):
		for hook in ("after_migrate", "after_sync"):
			self.assertIn("fabrication_works.site_setup.apply", frappe.get_hooks(hook, app_name="fabrication_works"), hook)
