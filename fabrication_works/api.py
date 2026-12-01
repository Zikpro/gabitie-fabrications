import re

import frappe
from frappe import _
from frappe.utils import cint, flt, strip_html

from fabrication_works.setup import ITEM_CATEGORY, SPECIFICATION

# Sales Order specification field -> CAD Pack field. The names differ only for these.
PACK_FIELD = {"staircase_design": "design", "total_height_mm": "total_height_mm"}
RUN_DIMENSIONS = {
	"floor_to_floor_height": "total_height_ftf_mm",
	"total_going_floor_length": "total_going_mm",
	"total_width": "total_width_mm",
	"tread_rise": "bottom_tread_rise_mm",
	"tread_going": "tread_going_mm",
	"treads": "no_of_treads",
	"pitch": "staircase_pitch",
}
LANDING_DIMENSIONS = {
	"landing_height_mm": "height_mm",
	"landing_width_mm": "width_mm",
	"landing_length_mm": "length_mm",
}
CLEAR_NUMBER = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*(?:mm)?\s*$", re.IGNORECASE)


# CAD Pack field -> the site's list it must come from. A value not on the list is left for staff, not guessed.
LISTED = {"stringer_type": "Stringer Type", "finish": "Finish"}


def listed(doctype, value, unlisted, label):
	"""The value if it is on the list; otherwise None, and the wording is kept so nothing is lost."""
	value = (value or "").strip()
	if not value:
		return None
	# Staff take an entry off a list by unticking Enabled (the form's pickers offer only enabled entries), so a
	# switched-off entry is off the list here too (Jodie 1 Dec 2026: Commercial and Classic Spindle taken off).
	filters = {"name": value, "enabled": 1} if frappe.get_meta(doctype).has_field("enabled") else {"name": value}
	if frappe.db.exists(doctype, filters):
		return value
	unlisted.append(_("{0}: {1} (not on the {2} list)").format(label, value, doctype))
	return None


def clear_number(value):
	"""A plain figure, with or without mm. Anything else (a range, "~250", "Spiral") is not guessed at."""
	match = CLEAR_NUMBER.match(str(value)) if value not in (None, "") else None
	return flt(match.group(1)) if match else None


@frappe.whitelist()
def make_cad_pack(source_name: str):
	"""A new, unsaved CAD Pack filled from a submitted Sales Order and its Quotation."""
	order = frappe.get_doc("Sales Order", source_name)
	order.check_permission("read")
	frappe.has_permission("CAD Pack", "create", throw=True)
	if order.docstatus != 1:
		frappe.throw(_("Submit Sales Order {0} before creating its CAD Pack.").format(order.name))
	if not frappe.db.get_value("Company", order.company, "issues_cad_packs"):
		frappe.throw(
			_("Company {0} does not issue CAD Packs. If it should, tick Issues CAD Packs on the Company.").format(
				order.company
			)
		)
	existing = existing_live_pack(order.name)
	if existing:
		frappe.throw(_("Sales Order {0} already has CAD Pack {1}. Open and revise that one.").format(order.name, existing))
	return fill_pack(order)


def existing_live_pack(sales_order, ignore=None):
	filters = {"sales_order": sales_order, "docstatus": ("<", 2)}
	if ignore:
		filters["name"] = ("!=", ignore)
	return frappe.db.get_value("CAD Pack", filters)


def quotation_of(order):
	name = order.get("custom_custom_customer_description") or next(
		(row.prevdoc_docname for row in order.items if row.get("prevdoc_docname")), None
	)
	return frappe.get_doc("Quotation", name) if name else None


def working_days(order, quotation):
	"""Both figures from one place. An empty number field reads as 0, and 0 finishing days is a real answer."""
	source = order if cint(order.get("fabrication_working_days")) or not quotation else quotation
	return {
		"fabrication_working_days": source.get("fabrication_working_days"),
		"finishing_working_days": source.get("finishing_working_days"),
	}


ADDRESS_LINE = re.compile(r"<br\s*/?>|\n", re.IGNORECASE)
CONTACT_LINE = re.compile(r"^(phone|mobile|email|e-mail|fax)\s*:", re.IGNORECASE)


def address_text(order):
	"""The address on one line. Its phone and email lines have their own fields, and blank lines are dropped."""
	raw = order.get("shipping_address") or order.get("address_display") or ""
	lines = (strip_html(line).strip().strip(",").strip() for line in ADDRESS_LINE.split(raw))
	return ", ".join(line for line in lines if line and not CONTACT_LINE.match(line))


def address_phone(order):
	name = order.get("shipping_address_name") or order.get("customer_address")
	return frappe.db.get_value("Address", name, "phone") if name else None


def category_drawing_requirement(category):
	"""The category's proposed drawing requirement, or None; staff can change it on the pack."""
	if not category or not frappe.get_meta(ITEM_CATEGORY).has_field("default_drawing_requirement"):
		return None
	return frappe.db.get_value(ITEM_CATEGORY, category, "default_drawing_requirement") or None


@frappe.whitelist()
def drawing_requirement_for(category: str):
	frappe.has_permission("CAD Pack", "create", throw=True)
	return category_drawing_requirement(category)


def fill_pack(order):
	"""An order made before this app was installed holds no specification, so its Quotation fills the gaps."""
	quotation = quotation_of(order)

	def value(order_field, quotation_field=None):
		found = order.get(order_field)
		if found in (None, "") and quotation:
			found = quotation.get(quotation_field or order_field)
		return found

	pack = frappe.new_doc("CAD Pack")
	unlisted = []
	pack.update(
		{
			"sales_order": order.name,
			"quotation": quotation.name if quotation else None,
			"company": order.company,
			"customer_name": order.customer_name,
			"customer_location": address_text(order),
			"customer_tel": order.get("contact_mobile") or order.get("contact_phone") or address_phone(order),
			"customer_email": order.get("contact_email"),
			"order_date": order.transaction_date,
			"product": ", ".join(dict.fromkeys(row.item_name for row in order.items)),
			"finish": listed("Finish", value("finish"), unlisted, _("Finish")),
			"powdercoat_colour": value("powdercoat_colour"),
			**working_days(order, quotation),
			"customer_notes": value("custom_customer_note"),
			"inhouse_notes": value("custom_customer_description"),
			"staircase_picture": value("staircase_picture", "custom_image"),
		}
	)
	# The form shows the colour from this flag; a new unsaved pack has not fetched it yet.
	pack.finish_needs_colour = frappe.db.get_value("Finish", pack.finish, "needs_powdercoat_colour") if pack.finish else 0
	if frappe.db.exists("DocType", ITEM_CATEGORY):
		pack.item_category = value("custom_item_category")
		pack.drawing_requirement = category_drawing_requirement(pack.item_category)
	for fieldname, (_label, source) in SPECIFICATION.items():
		target = PACK_FIELD.get(fieldname, fieldname)
		found = value(fieldname, source)
		if target == "total_height_mm":
			found = clear_number(found)
		elif target in LISTED:
			found = listed(LISTED[target], found, unlisted, pack.meta.get_label(target))
		pack.set(target, found)
	if quotation:
		if quotation.get("quotation_to") == "Lead":
			pack.customer_lead_no = quotation.party_name
		pack.upgrades_notes = quotation.get("custom_additionial_optional_extras_and_upgrades_note")
	fill_rows(pack, order, quotation, unlisted)
	# Shown on the new form straight away, not only after the first save (Jodie 19 Nov 2026: a new pack showed 0).
	pack.total_runs = len(pack.runs)
	pack.total_landings = len(pack.landings)
	return pack


def fill_rows(pack, order, quotation, unlisted):
	"""Figures that are not plain numbers, and values not on a list, stay readable in Extra Information."""
	unclear = []
	tread_type = listed("Tread Type", quotation.get("custom_tread_design1"), unlisted, _("Tread Type")) if quotation else None
	rows = order.get("staircase_items") or (quotation.get("custom_staircase_items") if quotation else None) or []
	designs = []
	for source in rows:
		label = source.get("staircase_spec_name") or source.get("staircase_type")
		if source.get("staircase_type") == "Run":
			design = (source.get("handrail_ddesign") or "").strip()
			if design and design not in designs:
				designs.append(design)
			row = pack.append(
				"runs",
				{
					"tread_type": tread_type,
					"handrails": "Both" if str(source.get("quantity")).strip() == "2" else None,
				},
			)
			dimensions = RUN_DIMENSIONS
		elif source.get("staircase_type") == "Landing":
			# In the quotation's order: a landing after the first run is "after run 1"; one before any run is 0.
			row = pack.append("landings", {"after_run": len(pack.runs), "landing_posts": source.get("landing_support")})
			dimensions = LANDING_DIMENSIONS
		else:
			continue
		for from_field, to_field in dimensions.items():
			value = source.get(from_field)
			number = clear_number(value)
			if number is not None:
				row.set(to_field, number)
			elif value not in (None, ""):
				unclear.append(f"{label}, {row.meta.get_label(to_field)}: {value}")
	# JV-2: the balustrade is chosen once per staircase, so the runs' handrail design fills Balustrade Type.
	if not pack.balustrade_type and designs:
		if len(designs) == 1:
			pack.balustrade_type = listed("Balustrade Type", designs[0], unlisted, pack.meta.get_label("balustrade_type"))
		else:
			unlisted.append(_("{0}: the runs say {1}; choose one").format(pack.meta.get_label("balustrade_type"), ", ".join(designs)))
	pack.set_run_balustrade()
	parts = []
	if unclear:
		parts.append(
			"<p>{}</p><ul>{}</ul>".format(
				_("From the Quotation, not plain numbers, so please enter the figures above:"),
				"".join(f"<li>{frappe.utils.escape_html(line)}</li>" for line in unclear),
			)
		)
	if unlisted:
		parts.append(
			"<p>{}</p><ul>{}</ul>".format(
				_("From the Quotation, not on a list, so left blank. Add them to the list or choose another:"),
				"".join(f"<li>{frappe.utils.escape_html(line)}</li>" for line in unlisted),
			)
		)
	if parts:
		pack.extra_information = "".join(parts)
