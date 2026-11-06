"""Give a bare test site the shape a real customer site has, from its exported metadata (no records)."""

import json
import os

import frappe


def _shape():
	with open(os.path.join(os.path.dirname(__file__), "fixtures", "site_shape.json")) as handle:
		return json.load(handle)


def _custom_doctype(name, fields, module, **values):
	if frappe.db.exists("DocType", name):
		return
	permission = {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1}
	if values.get("is_submittable"):
		permission.update({"submit": 1, "cancel": 1, "amend": 1})
	doc = frappe.get_doc(
		{
			"doctype": "DocType",
			"name": name,
			"module": module,
			"custom": 1,
			"fields": fields,
			"permissions": [] if values.get("istable") else [permission],
			**values,
		}
	)
	doc.insert(ignore_permissions=True)


def apply_row_and_category():
	shape = _shape()
	_custom_doctype("Staircase Run", shape["staircase_run"], "Stock", istable=1)
	_custom_doctype("Item Category - Enquiry", shape["item_category"], "CRM", autoname="field:name1")
	for dt, key in (("Quotation", "quotation_fields"), ("Sales Order", "sales_order_fields")):
		for field in shape[key]:
			if not frappe.db.exists("Custom Field", {"dt": dt, "fieldname": field["fieldname"]}):
				frappe.get_doc({"doctype": "Custom Field", "dt": dt, **field}).insert(ignore_permissions=True)
	frappe.db.commit()  # nosemgrep: test-only site preparation


def apply_before_install():
	"""The site as it is before this app arrives, including its own CAD Pack and one record."""
	shape = _shape()
	apply_row_and_category()
	fields = [f for f in shape["cad_pack"] if f["fieldname"] != "naming_series"]
	fields.append({"fieldname": "naming_series", "fieldtype": "Data", "label": "naming_series", "options": "WO-80020.###.", "hidden": 1})
	_custom_doctype("CAD Pack", fields, "Selling", autoname="naming_series:", naming_rule='By "Naming Series" field', is_submittable=1)
	for prop, value in (("options", "WO-80020.###."), ("default", "WO-80020.###.")):
		frappe.make_property_setter({"doctype": "CAD Pack", "fieldname": "naming_series", "property": prop, "value": value, "property_type": "Data"}, validate_fields_for_doctype=False)
	if not frappe.db.exists("CAD Pack", "WO-80020681"):
		frappe.db.sql("insert into `tabSeries` (`name`, `current`) values ('WO-80020', 681) on duplicate key update `current` = 681")
		frappe.db.sql(
			"insert into `tabCAD Pack` (`name`, `creation`, `modified`, `owner`, `modified_by`, `docstatus`, `customer_name`, `naming_series`) values ('WO-80020681', now(), now(), 'Administrator', 'Administrator', 0, 'Existing Customer', 'WO-80020.###.')"
		)
	frappe.db.commit()  # nosemgrep: test-only site preparation
