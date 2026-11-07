"""Take a site's own CAD Pack into this app without losing its records. Safe to run twice."""

import re

import frappe

from fabrication_works.setup import reconcile

SERIES_PREFIX = "WO-"
NAMING_SERIES = "WO-.########"


def execute():
	remove_old_naming_setters()
	continue_series()
	backfill_records()
	reconcile()
	frappe.get_single("Portal Settings").sync_menu()


def remove_old_naming_setters():
	"""A setter left on naming_series would override the app's series for ever."""
	frappe.db.delete(
		"Property Setter",
		{"doc_type": "CAD Pack", "field_name": "naming_series", "property": ("in", ["options", "default"])},
	)
	frappe.clear_cache(doctype="CAD Pack")


def highest_used_number() -> int:
	numbers = []
	for name in frappe.get_all("CAD Pack", pluck="name"):
		match = re.fullmatch(r"WO-(\d+)(?:-\d+)?", name)
		if match:
			numbers.append(int(match.group(1)))
	return max(numbers, default=0)


def continue_series():
	"""Never moves the counter backwards, so a re-run or a counter set by hand at go-live stands."""
	highest = highest_used_number()
	current = frappe.db.get_value("Series", SERIES_PREFIX, "current", order_by="name")
	if current is None:
		frappe.db.sql("insert into `tabSeries` (`name`, `current`) values (%s, %s)", (SERIES_PREFIX, highest))
	elif int(current) < highest:
		frappe.db.sql("update `tabSeries` set `current` = %s where `name` = %s", (highest, SERIES_PREFIX))


def backfill_records():
	statuses = {0: "Draft", 1: "Submitted", 2: "Cancelled"}
	for row in frappe.get_all(
		"CAD Pack", fields=["name", "docstatus", "works_order_no", "amended_from", "naming_series", "status"]
	):
		values = {}
		if not row.works_order_no:
			root = re.sub(r"-\d+$", "", row.name) if row.amended_from else row.name
			values["works_order_no"] = root
		if row.naming_series != NAMING_SERIES:
			values["naming_series"] = NAMING_SERIES
		if row.status != statuses[row.docstatus]:
			values["status"] = statuses[row.docstatus]
		if values:
			frappe.db.set_value("CAD Pack", row.name, values, update_modified=False)
