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


# The job form's wording. Editable on Drawing Confirmation Settings, so a site can reword it without development.
DEFAULT_POINTS = (
	"Is the floor to floor height correct?",
	"Are the rise & going correct?",
	"Is there a clear 50mm-75mm space between the handrail and any adjacent wall?",
	"Will the staircase fit within the floor space available?",
	"Will the landing posts block any doors or windows?",
	"Is there a landing area/space at the bottom of the stair equal to or more than the width of the stair? For buildings other than dwellings this is increased to a minimum unobstructed length of 1200mm",
	"Do you have any doors which open out onto the landing area? If so please note the appropriate requirements in part K 1.19-1.24",
	"You are happy with the staircase overall design.",
)
DEFAULT_INTRODUCTION = (
	"<p>Thank you for choosing {company}.</p>"
	"<p>We have now completed your CAD drawings as per our quotation. Please see the attached drawings for confirmation.</p>"
	"<p>Your order has been drawn as per our interpretation of the information/drawings provided. Please look over the drawings and check the measurements and specifications are correct as per your requirements.</p>"
	"<p>As regulations vary depending on usage and your local building control's interpretation of the regulations, here are some things for you to double-check:</p>"
)
DEFAULT_CLOSING = (
	"<p>We always suggest running this past your local building control, this is usually a free service. Details for your local building control can be found on your local council website.</p>"
	"<p>If you have limited space, building control may give you sign off for a staircase that does not meet general regulations. If your staircase is a like for like replacement you may not need to conform to current regulations, however, if you do have the space to do so building control may insist.</p>"
	"<p>Once checked, please sign below to confirm you are happy for manufacturing to commence to these dimensions. Manufacturing will not commence until we have written confirmation from you to go ahead as drawn.</p>"
)
SIGN_IN_HELP = "<p>To sign in, choose Login with Email Link and enter this email address. We will email you a link that works once and lasts a few minutes. After signing in, choose Drawing Confirmations from the menu, or open the link below again.</p>"
DEFAULT_EMAIL = "<p>Your CAD drawings are ready for you to check. Please open the link below and let us know whether to go ahead.</p>" + SIGN_IN_HELP


def seed_confirmation_settings():
	"""Only fills an empty record, so a site's own wording is never overwritten."""
	settings = frappe.get_single("Drawing Confirmation Settings")
	if settings.points:
		return
	settings.introduction = DEFAULT_INTRODUCTION
	settings.closing = DEFAULT_CLOSING
	settings.email_subject = "Drawing confirmation for {name}"
	settings.email_message = DEFAULT_EMAIL
	for point in DEFAULT_POINTS:
		settings.append("points", {"point": point})
	settings.save(ignore_permissions=True)


def after_install():
	"""install-app marks every patch as done without running it, so adoption must also run from here."""
	from fabrication_works.patches.adopt_cad_pack import execute

	execute()


def reconcile():
	"""Safe to run any number of times."""
	seed_elements()
	seed_confirmation_settings()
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
