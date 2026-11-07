import frappe
from erpnext.selling.doctype.quotation.quotation import make_sales_order
from frappe.tests.utils import FrappeTestCase

from fabrication_works.tests.helpers import COMPANY, ensure_world

CATEGORY = "Fabrication Test Stairs"


class TestCarry(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_world()
		if not frappe.db.exists("Item Category - Enquiry", CATEGORY):
			frappe.get_doc({"doctype": "Item Category - Enquiry", "name1": CATEGORY, "default_fabrication_working_days": 25, "default_finishing_working_days": 5}).insert(ignore_permissions=True)
		if not frappe.db.exists("Item", "FAB-TEST-STAIR"):
			frappe.get_doc({"doctype": "Item", "item_code": "FAB-TEST-STAIR", "item_group": frappe.db.get_value("Item Group", {"is_group": 0}), "stock_uom": frappe.db.get_value("UOM", {}), "is_stock_item": 0}).insert(ignore_permissions=True)
		if not frappe.db.exists("Customer", "Fabrication Test Customer"):
			frappe.get_doc({"doctype": "Customer", "customer_name": "Fabrication Test Customer", "customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}), "territory": frappe.db.get_value("Territory", {"is_group": 0})}).insert(ignore_permissions=True)

	def quotation(self, **values):
		doc = frappe.get_doc(
			{
				"doctype": "Quotation",
				"company": COMPANY,
				"quotation_to": "Customer",
				"party_name": "Fabrication Test Customer",
				"currency": "GBP",
				"conversion_rate": 1,
				"plc_conversion_rate": 1,
				"selling_price_list": frappe.db.get_value("Price List", {"selling": 1}),
				"price_list_currency": "GBP",
				"items": [{"item_code": "FAB-TEST-STAIR", "qty": 1, "rate": 100}],
				# The customer's site requires these on every Quotation.
				"custom_item_category": CATEGORY,
				"custom_stringer_bar": "50x100mm",
				"custom_stinger_style": "Standard",
				"custom_staircase_mount": "Standard Mount",
				"custom_top_connection": "L Bracket",
				"custom_bottom_connection": "Custom",
				**values,
			}
		)
		return doc.insert()

	def order_from(self, quotation):
		quotation.submit()
		order = make_sales_order(quotation.name)
		order.delivery_date = "2027-01-29"
		order.transaction_date = "2026-11-02"
		for row in order.items:
			row.delivery_date = "2027-01-29"
		order.insert()
		return order

	def test_everything_carries_without_retyping(self):
		quotation = self.quotation(
			custom_customer_note="<p>Customer note</p>",
			custom_customer_description="<p>In-house note</p>",
			finish="Powdercoated",
			powdercoat_colour="RAL 7016",
			fabrication_working_days=20,
			finishing_working_days=3,
			custom_tread_design="4.5mm Durbar",
			custom_staircase_design="Straight Run",
			custom_image="/files/stair.png",
			custom_staircase_items=[
				{"staircase_type": "Run", "staircase_spec_name": "Run 1", "total_width": "900"},
				{"staircase_type": "Landing", "staircase_spec_name": "Top Landing", "landing_width_mm": "950"},
			],
		)
		order = self.order_from(quotation)
		self.assertEqual(order.custom_custom_customer_description, quotation.name)
		self.assertEqual(order.custom_customer_note, "<p>Customer note</p>")
		self.assertEqual(order.custom_customer_description, "<p>In-house note</p>")
		self.assertEqual((order.finish, order.powdercoat_colour), ("Powdercoated", "RAL 7016"))
		self.assertEqual((order.fabrication_working_days, order.finishing_working_days), (20, 3))
		self.assertEqual((order.tread_material, order.stringer_type, order.staircase_design), ("4.5mm Durbar", "50x100mm", "Straight Run"))
		self.assertEqual(order.staircase_picture, "/files/stair.png")
		self.assertEqual([(r.staircase_type, r.total_width or r.landing_width_mm) for r in order.staircase_items], [("Run", "900"), ("Landing", "950")])
		self.assertNotEqual(order.staircase_items[0].name, quotation.custom_staircase_items[0].name)

	def test_specification_tab_sits_before_connections(self):
		frappe.clear_cache(doctype="Sales Order")
		order = [field.fieldname for field in frappe.get_meta("Sales Order").fields]
		self.assertLess(order.index("specification_tab"), order.index("connections_tab"))
		self.assertLess(order.index("staircase_items"), order.index("connections_tab"))

	def test_value_already_on_the_order_is_kept(self):
		quotation = self.quotation(finish="Galvanised")
		quotation.submit()
		order = make_sales_order(quotation.name)
		order.delivery_date = "2027-01-29"
		for row in order.items:
			row.delivery_date = "2027-01-29"
		order.finish = "Powdercoated"
		order.insert()
		self.assertEqual(order.finish, "Powdercoated")

	def test_category_defaults_fill_a_new_quotation(self):
		quotation = self.quotation()
		self.assertEqual((quotation.fabrication_working_days, quotation.finishing_working_days), (25, 5))

	def test_entered_zero_is_not_replaced_by_the_default(self):
		quotation = self.quotation(finishing_working_days=0)
		self.assertEqual(quotation.finishing_working_days, 0)

	def test_category_with_no_defaults_proposes_nothing(self):
		name = "Fabrication Test No Defaults"
		if not frappe.db.exists("Item Category - Enquiry", name):
			frappe.get_doc({"doctype": "Item Category - Enquiry", "name1": name}).insert(ignore_permissions=True)
		quotation = self.quotation(custom_item_category=name)
		self.assertFalse(quotation.fabrication_working_days)
		self.assertFalse(quotation.finishing_working_days)
		frappe.db.set_value("Item Category - Enquiry", name, "default_fabrication_working_days", 0)
		self.assertIsNone(frappe.get_doc({"doctype": "Quotation", "custom_item_category": name}).get("fabrication_working_days"))

	def test_order_with_no_quotation_is_untouched(self):
		order = frappe.get_doc({"doctype": "Sales Order", "company": COMPANY, "customer": "Fabrication Test Customer", "transaction_date": "2026-11-02", "delivery_date": "2027-01-29", "currency": "GBP", "conversion_rate": 1, "plc_conversion_rate": 1, "selling_price_list": frappe.db.get_value("Price List", {"selling": 1}), "price_list_currency": "GBP", "items": [{"item_code": "FAB-TEST-STAIR", "qty": 1, "rate": 100, "delivery_date": "2027-01-29"}]}).insert()
		self.assertFalse(order.custom_custom_customer_description)
		self.assertFalse(order.staircase_items)
