import frappe

from fabrication_works.setup import ITEM_CATEGORY


def apply_category_defaults(doc, method=None):
	"""Pre-fill the working days from the product. A value someone entered, including 0, is kept."""
	category = doc.get("custom_item_category")
	if not category or not frappe.db.exists("DocType", ITEM_CATEGORY):
		return
	if not frappe.get_meta(ITEM_CATEGORY).has_field("default_fabrication_working_days"):
		return
	defaults = frappe.db.get_value(
		ITEM_CATEGORY, category, ["default_fabrication_working_days", "default_finishing_working_days"], as_dict=True
	)
	# An empty number field reads as 0, so a category with no fabrication days has no defaults at all.
	if not defaults or not defaults.default_fabrication_working_days:
		return
	if doc.get("fabrication_working_days") is None:
		doc.fabrication_working_days = defaults.default_fabrication_working_days
	if doc.get("finishing_working_days") is None:
		doc.finishing_working_days = defaults.default_finishing_working_days
