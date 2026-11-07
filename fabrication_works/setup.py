"""Install-time records that depend on what a site already holds."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

MODULE = "Fabrication Works"
ITEM_CATEGORY = "Item Category - Enquiry"
STAIRCASE_ROW = "Staircase Run"
DEFAULT_ELEMENTS = ("Treads / Decking", "Balustrade", "Handrail", "Landing", "Stringer", "Finish", "Other")

# Sales Order field -> the Quotation field it carries.
SPECIFICATION = {
	"staircase_design": ("Design", "custom_staircase_design"),
	"staircase_usage": ("Staircase Usage", "custom_staircase_usage"),
	"part_k_category": ("Part K Category", "custom_park_k_category"),
	"total_height_mm": ("Total Height (mm)", "custom_total_staircase_height_mm"),
	"tread_material": ("Tread Material", "custom_tread_design"),
	"stringer_type": ("Stringer Type", "custom_stringer_bar"),
	"stringer_style": ("Stringer Style", "custom_stinger_style"),
	"staircase_mount": ("Staircase Mount", "custom_staircase_mount"),
	"top_connection": ("Top Connection", "custom_top_connection"),
	"bottom_connection": ("Bottom Connection", "custom_bottom_connection"),
}


def after_install():
	"""install-app marks every patch as done without running it, so adoption must also run from here."""
	from fabrication_works.patches.adopt_cad_pack import execute

	execute()


def reconcile():
	"""Safe to run any number of times."""
	seed_elements()
	add_site_dependent_fields()


def seed_elements():
	for name in DEFAULT_ELEMENTS:
		if not frappe.db.exists("Special Requirement Element", name):
			frappe.get_doc({"doctype": "Special Requirement Element", "element_name": name}).insert(
				ignore_permissions=True
			)


def field_before_connections(doctype):
	"""A new tab goes before Connections, which stays last, whatever the site has added."""
	fieldnames = [field.fieldname for field in frappe.get_meta(doctype).fields if field.fieldname != "specification_tab" and field.fieldname not in SPECIFICATION and field.fieldname not in ("staircase_picture", "staircase_items")]
	return fieldnames[fieldnames.index("connections_tab") - 1]


def add_site_dependent_fields():
	"""Fields needing a DocType only some sites have. A fixture would fail on the others."""
	fields = {}
	if frappe.db.exists("DocType", ITEM_CATEGORY):
		fields["CAD Pack"] = [
			{
				"fieldname": "item_category",
				"label": "Item Category",
				"fieldtype": "Link",
				"options": ITEM_CATEGORY,
				"insert_after": "classification_section",
				"description": "Decides the print: Staircases uses the full print.",
				"module": MODULE,
			}
		]
		fields[ITEM_CATEGORY] = [
			{
				"fieldname": "default_fabrication_working_days",
				"label": "Default Fabrication Working Days",
				"fieldtype": "Int",
				"non_negative": 1,
				"module": MODULE,
			},
			{
				"fieldname": "default_finishing_working_days",
				"label": "Default Finishing Working Days",
				"fieldtype": "Int",
				"non_negative": 1,
				"insert_after": "default_fabrication_working_days",
				"module": MODULE,
			},
		]
	if frappe.db.exists("DocType", STAIRCASE_ROW):
		rows = [
			{
				"fieldname": "specification_tab",
				"label": "Specification",
				"fieldtype": "Tab Break",
				"insert_after": field_before_connections("Sales Order"),
				"module": MODULE,
			}
		]
		previous = "specification_tab"
		for fieldname, (label, _source) in SPECIFICATION.items():
			rows.append(
				{
					"fieldname": fieldname,
					"label": label,
					"fieldtype": "Data",
					"read_only": 1,
					"insert_after": previous,
					"module": MODULE,
				}
			)
			previous = fieldname
		rows += [
			{
				"fieldname": "staircase_picture",
				"label": "Staircase Picture",
				"fieldtype": "Attach Image",
				"read_only": 1,
				"insert_after": previous,
				"module": MODULE,
			},
			{
				"fieldname": "staircase_items",
				"label": "Staircase Items",
				"fieldtype": "Table",
				"options": STAIRCASE_ROW,
				"read_only": 1,
				"insert_after": "staircase_picture",
				"module": MODULE,
			},
		]
		fields["Sales Order"] = rows
	if fields:
		create_custom_fields(fields, update=True)
