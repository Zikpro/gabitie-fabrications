"""CAD codes (Jodie 19 Nov 2026): the CAD works from the workbook's numbers, so each coded box shows its number
with the wording, for example "2 - Spindle". Stored values stay the wording: the production planning app reads them."""

import frappe
from frappe.utils import escape_html

# The workbook's Specification Chart key, for the choices the CAD Pack stores as fixed wording.
SELECT_CODES = {
	"handrails": {"Both": "0", "Left": "1", "Right": "2"},
	"alignment_to_landing": {"Left": "1", "Right": "2"},
	"handrail_exit": {"None": "0", "Left": "1", "Right": "2", "Forward": "3"},
}

# Seeded where an entry has no code yet; a code the site has set is never changed.
LIST_CODES = {
	"Balustrade Type": {"Basic Commercial": "1", "Spindle": "2", "Classic Commercial": "3", "Domestic Panel": "4"},
	"Tread Type": {"Open": "1", "Closed": "2", "Mesh": "3"},
	"Stringer Design": {"Std 50 x 100 mm Box": "1", "8 x 250 mm Flat": "2", "None": "3"},
}
# Jodie 1 Dec 2026: "make the list match the workbook (1 - Basic Commercial, 2 - Spindle, 3 - Classic Commercial,
# 4 - Domestic Panel), plus Glass, None and Custom"; those three have no CAD number and show the wording only.
BALUSTRADE_ENTRIES = ("Basic Commercial", "Spindle", "Classic Commercial", "Domestic Panel", "Glass", "None", "Custom")
# Taken off the list by the same answer: switched off, not deleted, so CAD Packs that use them keep them.
BALUSTRADE_RETIRED = ("Commercial", "Classic Spindle")


def shown_as(code, wording):
	code, wording = (code or "").strip(), (wording or "").strip()
	return f"{code} - {wording}" if code and wording else wording


def set_display_name(doc, key_field):
	doc.cad_code = (doc.get("cad_code") or "").strip()
	doc.display_name = shown_as(doc.cad_code, doc.get(key_field) or doc.name)


def cad_code(doctype, value):
	"""For the prints: "2 - Spindle" when the list entry has a code, otherwise the wording."""
	if not value:
		return ""
	code = frappe.db.get_value(doctype, value, "cad_code") if frappe.db.exists(doctype, value) else None
	return escape_html(shown_as(code, value))


def cad_select(fieldname, value):
	if not value:
		return ""
	return escape_html(shown_as(SELECT_CODES.get(fieldname, {}).get(value), value))


def seed_cad_codes():
	"""Safe to run any number of times: adds the workbook's hand rail types, sets a code only where none is set,
	and works out what each entry shows."""
	for name in BALUSTRADE_ENTRIES:
		if not frappe.db.exists("Balustrade Type", name):
			frappe.get_doc({"doctype": "Balustrade Type", "balustrade_type_name": name}).insert(ignore_permissions=True)
	for doctype, codes in LIST_CODES.items():
		if not frappe.get_meta(doctype).has_field("cad_code"):
			continue
		by_name = {name.lower(): code for name, code in codes.items()}
		key_field = frappe.get_meta(doctype).autoname.split(":", 1)[1]
		for row in frappe.get_all(doctype, fields=["name", key_field, "cad_code", "display_name"]):
			code = (row.cad_code or "").strip() or by_name.get((row.name or "").lower(), "")
			shown = shown_as(code, row.get(key_field) or row.name)
			if code != (row.cad_code or "") or shown != (row.display_name or ""):
				frappe.db.set_value(doctype, row.name, {"cad_code": code, "display_name": shown}, update_modified=False)


def balustrade_list_as_the_workbook():
	"""Jodie 1 Dec 2026: the Balustrade Type list offers exactly the workbook's hand rail types plus Glass, None and
	Custom. Safe to run twice."""
	seed_cad_codes()
	for name in BALUSTRADE_ENTRIES:
		frappe.db.set_value("Balustrade Type", name, "enabled", 1)
	for name in BALUSTRADE_RETIRED:
		if frappe.db.exists("Balustrade Type", name):
			frappe.db.set_value("Balustrade Type", name, "enabled", 0)
