import frappe

from fabrication_works.setup import SPECIFICATION

QUOTATION_NUMBER = "custom_custom_customer_description"
# Same field name on both documents.
CARRIED_AS_IS = (
	"custom_customer_note",
	"custom_customer_description",
	"finish",
	"powdercoat_colour",
	"fabrication_working_days",
	"finishing_working_days",
)
ROW_FIELDS_NOT_COPIED = {"name", "parent", "parentfield", "parenttype", "idx", "owner", "creation", "modified", "modified_by", "docstatus"}


def carry_from_quotation(doc, method=None):
	"""Fill the order from its quotation, so a form, an import and the API all give the same result."""
	quotation_name = next((row.prevdoc_docname for row in doc.get("items") or [] if row.get("prevdoc_docname")), None)
	if not quotation_name:
		return
	quotation = frappe.get_doc("Quotation", quotation_name)
	meta = frappe.get_meta("Sales Order")

	if meta.has_field(QUOTATION_NUMBER) and not doc.get(QUOTATION_NUMBER):
		doc.set(QUOTATION_NUMBER, quotation.name)
	for fieldname in CARRIED_AS_IS:
		if meta.has_field(fieldname) and not doc.get(fieldname):
			doc.set(fieldname, quotation.get(fieldname))
	for fieldname, (_label, source) in SPECIFICATION.items():
		if meta.has_field(fieldname) and not doc.get(fieldname):
			doc.set(fieldname, quotation.get(source))
	if meta.has_field("staircase_picture") and not doc.get("staircase_picture"):
		doc.set("staircase_picture", quotation.get("custom_image"))
	if meta.has_field("staircase_items") and not doc.get("staircase_items"):
		for row in quotation.get("custom_staircase_items") or []:
			values = {k: v for k, v in row.as_dict().items() if k not in ROW_FIELDS_NOT_COPIED and not k.startswith("__")}
			doc.append("staircase_items", values)


CAD_DOCUMENTS = ["CAD Pack", "Drawing Confirmation", "Construction Change Order"]


def dashboard(data):
	"""Jodie 14 Nov 2026: the CAD Pack (and its confirmations and change orders) in the Sales Order's Connections.
	All three link to the order through their sales_order field, which is the dashboard's own fieldname."""
	from frappe import _

	transactions = data.setdefault("transactions", [])
	if not any(set(CAD_DOCUMENTS) <= set(group.get("items") or []) for group in transactions):
		transactions.append({"label": _("CAD Pack"), "items": list(CAD_DOCUMENTS)})
	return data


def quotation_dashboard(data):
	"""The CAD Pack made from the Quotation's order, through the pack's Quotation field."""
	from frappe import _

	data.setdefault("non_standard_fieldnames", {})["CAD Pack"] = "quotation"
	transactions = data.setdefault("transactions", [])
	if not any("CAD Pack" in (group.get("items") or []) for group in transactions):
		transactions.append({"label": _("CAD Pack"), "items": ["CAD Pack"]})
	return data


def customer_dashboard(data):
	"""A customer's Drawing Confirmations and Change Orders (both link through their customer field)."""
	from frappe import _

	transactions = data.setdefault("transactions", [])
	if not any("Drawing Confirmation" in (group.get("items") or []) for group in transactions):
		transactions.append({"label": _("CAD Pack"), "items": ["Drawing Confirmation", "Construction Change Order"]})
	return data
