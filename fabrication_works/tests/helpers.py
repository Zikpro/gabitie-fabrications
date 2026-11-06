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
