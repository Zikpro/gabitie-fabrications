"""Staircase dimensions on the Quotation hold only a plain figure (Kamran 7 Nov 2026).

They stay text fields, because the site's own Quotation prints show them as typed: a number field
would print 2830 as 2830.0. Anything else goes in the row's Things To Note.
"""

import re

import frappe
from frappe import _

STAIRCASE_ROW = "Staircase Run"
QUOTATION_ROWS = "custom_staircase_items"
NOTE_FIELD = "things_to_note"
DIMENSIONS = (
	"floor_to_floor_height",
	"total_going_floor_length",
	"total_width",
	"tread_rise",
	"tread_going",
	"steps",
	"treads",
	"pitch",
	"landing_width_mm",
	"landing_length_mm",
	"landing_height_mm",
	"handrail_length_mm",
)
FIGURE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*(?:mm)?\s*$", re.IGNORECASE)
HELP = "A single figure, for example 2830 or 187.5. Put any other wording in Things To Note."


def figure(value):
	"""The figure as typed, without mm or spaces (900mm gives 900; 2830.50 stays 2830.50), or None."""
	match = FIGURE.match(str(value)) if value not in (None, "") else None
	return match.group(1) if match else None


def dimension_fields():
	if not frappe.db.exists("DocType", STAIRCASE_ROW):
		return []
	meta = frappe.get_meta(STAIRCASE_ROW)
	return [fieldname for fieldname in DIMENSIONS if meta.has_field(fieldname)]


def check_rows(doc, method=None):
	"""Tidy a figure typed with mm; refuse anything else, naming the row, the field and the value."""
	fields = dimension_fields()
	if not fields:
		return
	meta = frappe.get_meta(STAIRCASE_ROW)
	problems = []
	for row in doc.get(QUOTATION_ROWS) or []:
		for fieldname in fields:
			value = row.get(fieldname)
			if value in (None, ""):
				continue
			found = figure(value)
			if found is None:
				label = row.get("staircase_spec_name") or _("Row {0}").format(row.idx)
				problems.append(f"{label}, {meta.get_label(fieldname)}: {value}")
			elif found != value:
				row.set(fieldname, found)
	if problems:
		frappe.throw(
			"<p>{}</p><ul>{}</ul>".format(
				_("Staircase dimensions take a single figure, for example 2830 or 187.5. Put any other wording in that row's Things To Note, and leave the dimension blank or enter the figure. Not a figure:"),
				"".join(f"<li>{frappe.utils.escape_html(line)}</li>" for line in problems),
			),
			title=_("Staircase dimensions"),
		)


def add_help():
	"""The rule shown under each dimension before anyone types, not only in the refusal."""
	for fieldname in dimension_fields():
		frappe.make_property_setter(
			{"doctype": STAIRCASE_ROW, "fieldname": fieldname, "property": "description", "value": HELP, "property_type": "Small Text"},
			validate_fields_for_doctype=False,
		)


def clean_saved_rows():
	"""Existing rows: keep each clear figure, move any other wording into Things To Note. Safe to run twice."""
	fields = dimension_fields()
	if not fields or not frappe.get_meta(STAIRCASE_ROW).has_field(NOTE_FIELD):
		return {"tidied": 0, "moved": 0}
	meta = frappe.get_meta(STAIRCASE_ROW)
	counts = {"tidied": 0, "moved": 0}
	for row in frappe.db.get_all(STAIRCASE_ROW, fields=["name", NOTE_FIELD, *fields]):
		values, moved = {}, []
		for fieldname in fields:
			value = row.get(fieldname)
			if value in (None, ""):
				continue
			found = figure(value)
			if found is None:
				values[fieldname] = ""
				moved.append(f"{meta.get_label(fieldname)}: {value}")
			elif found != value:
				values[fieldname] = found
				counts["tidied"] += 1
		if moved:
			counts["moved"] += len(moved)
			note = "<p>{} {}</p>".format(
				frappe.utils.escape_html(_("Moved from the dimensions, which now hold figures only:")),
				frappe.utils.escape_html("; ".join(moved)),
			)
			values[NOTE_FIELD] = (row.get(NOTE_FIELD) or "") + note
		if values:
			# Approved by Kamran 7 Nov 2026 for submitted Quotations too: wording is moved, never lost.
			frappe.db.set_value(STAIRCASE_ROW, row.name, values, update_modified=False)
	return counts
