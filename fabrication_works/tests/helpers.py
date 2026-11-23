from contextlib import ExitStack, contextmanager
from unittest.mock import patch

import frappe

from fabrication_works.setup import reconcile
from fabrication_works.tests.site_shape import apply_row_and_category

COMPANY = "Fabrication Test Co"
HOLIDAY_LIST = "Fabrication Test Holidays"


def before_tests():
	"""Run ERPNext's own test set-up when the site has not been through the setup wizard."""
	if not frappe.db.exists("Warehouse Type", "Transit"):
		from erpnext.setup.utils import before_tests as erpnext_before_tests

		erpnext_before_tests()


def ensure_world():
	apply_row_and_category()
	reconcile()
	frappe.clear_cache()
	if not frappe.db.exists("Holiday List", HOLIDAY_LIST):
		frappe.get_doc(
			{
				"doctype": "Holiday List",
				"holiday_list_name": HOLIDAY_LIST,
				"from_date": "2026-05-01",
				"to_date": "2027-04-30",
				"holidays": [
					{"holiday_date": d, "description": "Closure"}
					for d in ("2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25", "2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01", "2027-03-26", "2027-03-29")
				],
			}
		).insert(ignore_permissions=True)
	if not frappe.db.exists("Company", COMPANY):
		frappe.get_doc(
			{
				"doctype": "Company",
				"company_name": COMPANY,
				"abbr": "FTC",
				"default_currency": "GBP",
				"country": "United Kingdom",
				"default_holiday_list": HOLIDAY_LIST,
			}
		).insert(ignore_permissions=True)


def new_pack(**values):
	base = {"doctype": "CAD Pack", "company": COMPANY, "customer_name": "Test Customer"}
	base.update(values)
	return frappe.get_doc(base)


@contextmanager
def no_commit(patch_module=None):
	"""Run a patch inside a test without committing (TEST-LEAK-2). Frappe's fixture import commits after every file
	(data_import.import_doc) and may alter tables, an implicit commit, so a test running seed_option_lists kept every
	CAD Pack its class had made. Here the patch's fixture sync is skipped, as install and migrate have already synced
	the site's fixtures (that step is proven by migrate, not here), and any other commit is held."""
	with ExitStack() as stack:
		stack.enter_context(patch.object(frappe.db, "commit", lambda *args, **kwargs: None))
		if patch_module is not None and hasattr(patch_module, "sync_fixtures"):
			stack.enter_context(patch.object(patch_module, "sync_fixtures", lambda *args, **kwargs: None))
		yield
