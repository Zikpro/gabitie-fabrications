import frappe
from frappe.tests.utils import FrappeTestCase

from fabrication_works.patches.adopt_cad_pack import NAMING_SERIES, execute
from fabrication_works.tests.helpers import ensure_world


class TestAdoption(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_world()

	def _old_record(self, name="WO-80020999"):
		frappe.db.delete("CAD Pack", {"name": name})
		frappe.db.sql(
			"insert into `tabCAD Pack` (`name`, `creation`, `modified`, `owner`, `modified_by`, `docstatus`, `customer_name`, `naming_series`) values (%s, now(), now(), 'Administrator', 'Administrator', 0, 'Old', 'WO-80020.###.')",
			name,
		)
		frappe.make_property_setter({"doctype": "CAD Pack", "fieldname": "naming_series", "property": "options", "value": "WO-80020.###.", "property_type": "Text"}, validate_fields_for_doctype=False)
		return name

	def test_old_record_is_backfilled_twice_the_same(self):
		name = self._old_record()
		execute()
		first = frappe.db.get_value("CAD Pack", name, ["works_order_no", "naming_series", "status", "customer_name", "modified"], as_dict=True)
		self.assertEqual(first.works_order_no, name)
		self.assertEqual(first.naming_series, NAMING_SERIES)
		self.assertEqual(first.status, "Draft")
		self.assertEqual(first.customer_name, "Old")
		execute()
		self.assertEqual(frappe.db.get_value("CAD Pack", name, ["works_order_no", "naming_series", "status", "customer_name", "modified"], as_dict=True), first)

	def test_next_number_follows_the_highest_used(self):
		self._old_record("WO-80020999")
		frappe.db.delete("Series", {"name": "WO-"})
		execute()
		execute()
		self.assertEqual(frappe.db.get_value("Series", "WO-", "current", order_by="name"), 80020999)

	def test_counter_is_never_moved_backwards(self):
		self._old_record("WO-80020999")
		frappe.db.sql("update `tabSeries` set `current` = 80025000 where `name` = 'WO-'")
		execute()
		self.assertEqual(frappe.db.get_value("Series", "WO-", "current", order_by="name"), 80025000)

	def test_old_naming_setter_is_removed(self):
		self._old_record()
		self.assertTrue(frappe.db.exists("Property Setter", {"doc_type": "CAD Pack", "field_name": "naming_series", "property": "options"}))
		execute()
		self.assertFalse(frappe.db.exists("Property Setter", {"doc_type": "CAD Pack", "field_name": "naming_series", "property": "options"}))

	def test_backfilled_record_can_be_saved(self):
		name = self._old_record()
		execute()
		doc = frappe.get_doc("CAD Pack", name)
		doc.additional_details = "edited"
		doc.save()
		self.assertEqual(doc.works_order_no, name)
