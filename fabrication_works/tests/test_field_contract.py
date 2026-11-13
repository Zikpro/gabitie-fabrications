"""Oracle: Jodie 13 Nov 2026, "the app will read your doctypes directly, so please keep the field names fixed as agreed".
The production planning app reads these fields; tests/fixtures/field_contract.json is the agreed list, frozen 14 Nov 2026."""

import json
import os

import frappe
from frappe.tests.utils import FrappeTestCase

from fabrication_works.tests.helpers import ensure_world

CONTRACT = os.path.join(os.path.dirname(__file__), "fixtures", "field_contract.json")


class TestFieldContract(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_world()

	def test_every_agreed_field_is_still_there_with_its_type(self):
		with open(CONTRACT) as handle:
			contract = json.load(handle)["contract"]
		self.assertGreater(sum(len(fields) for fields in contract.values()), 150, "the contract lost its fields")
		missing = []
		for doctype, fields in contract.items():
			self.assertTrue(frappe.db.exists("DocType", doctype), doctype)
			meta = frappe.get_meta(doctype)
			for fieldname, fieldtype in fields.items():
				field = meta.get_field(fieldname)
				if not field:
					missing.append(f"{doctype}.{fieldname} removed or renamed")
				elif field.fieldtype != fieldtype:
					missing.append(f"{doctype}.{fieldname} is {field.fieldtype}, agreed {fieldtype}")
		self.assertEqual(missing, [], "Agreed with the production planning app; change only with Jodie's agreement")
