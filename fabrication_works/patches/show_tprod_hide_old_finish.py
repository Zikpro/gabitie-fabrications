"""Jodie 13 Nov 2026: the TPROD tab stays in use until the production app goes live, so show it again
and hide only its old Finish field, which the new Finish list replaces. Its data is kept."""

import frappe

OLD = "Sales Order-custom_tprod-hidden"


def execute():
	if frappe.db.exists("Property Setter", OLD):
		frappe.delete_doc("Property Setter", OLD, ignore_permissions=True, force=True)
	if frappe.get_meta("Sales Order").has_field("custom_finish"):
		frappe.make_property_setter(
			{"doctype": "Sales Order", "fieldname": "custom_finish", "property": "hidden", "value": "1", "property_type": "Check"},
			validate_fields_for_doctype=False,
		)
		frappe.db.set_value("Property Setter", "Sales Order-custom_finish-hidden", "module", "Fabrication Works")
	frappe.clear_cache(doctype="Sales Order")
