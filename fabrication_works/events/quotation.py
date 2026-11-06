import frappe

from fabrication_works.setup import ITEM_CATEGORY


def apply_category_defaults(doc, method=None):
	"""Pre-fill the working days from the product. A value someone entered, including 0, is kept."""
	category = doc.get("custom_item_category")
	if not category or not frappe.db.exists("DocType", ITEM_CATEGORY):
		return
	for fieldname, default in (
		("fabrication_working_days", "default_fabrication_working_days"),
		("finishing_working_days", "default_finishing_working_days"),
	):
		if doc.get(fieldname) is None and frappe.get_meta(ITEM_CATEGORY).has_field(default):
			doc.set(fieldname, frappe.db.get_value(ITEM_CATEGORY, category, default))
