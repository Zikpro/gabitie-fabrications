import frappe
from erpnext.selling.doctype.quotation.quotation import make_sales_order
from frappe.permissions import add_permission, update_permission_property
from frappe.tests.utils import FrappeTestCase
from frappe.utils import getdate

from fabrication_works.api import clear_number, make_cad_pack
from fabrication_works.tests.helpers import COMPANY, ensure_world
from fabrication_works.tests.test_carry import CATEGORY, TestCarry

OTHER_COMPANY_NOTE = "does not issue CAD Packs"


class TestMakeCADPack(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		TestCarry.setUpClass()
		ensure_world()
		frappe.db.set_value("Company", COMPANY, "issues_cad_packs", 1)

	def order(self, submit=True, **values):
		builder = TestCarry()
		values = {**self.default_values(), **values}
		quotation = builder.quotation(**values)
		quotation.submit()
		return self.finish_order(quotation, submit)

	@staticmethod
	def default_values():
		return dict(
			finish="Powdercoated",
			powdercoat_colour="RAL 7016",
			fabrication_working_days=25,
			finishing_working_days=5,
			custom_tread_design="4.5mm Durbar",
			custom_tread_design1="Extended",
			custom_staircase_design="Straight Run",
			custom_total_staircase_height_mm="2830",
			custom_customer_note="<p>Customer</p>",
			custom_customer_description="<p>In-house</p>",
			custom_staircase_items=[
				{"staircase_type": "Run", "staircase_spec_name": "Run 1", "handrail_ddesign": "Classic Spindle", "quantity": "2", "floor_to_floor_height": "2830.50", "total_going_floor_length": "3500", "total_width": "900mm", "tread_rise": "187.5", "tread_going": "250", "treads": "14", "pitch": "37.04"},
				{"staircase_type": "Run", "staircase_spec_name": "Run 2", "quantity": "1"},
				{"staircase_type": "Landing", "staircase_spec_name": "Top Landing", "landing_width_mm": "950", "landing_length_mm": "1200", "landing_height_mm": "3040", "landing_support": "4 posts with bracing"},
			],
		)

	def finish_order(self, quotation, submit):
		order = make_sales_order(quotation.name)
		order.delivery_date = "2027-01-29"
		order.transaction_date = "2026-11-02"
		for row in order.items:
			row.delivery_date = "2027-01-29"
			row.warehouse = frappe.db.get_value("Warehouse", {"company": COMPANY, "is_group": 0})
		order.insert()
		if submit:
			order.submit()
		return order

	def test_header_and_specification_fill(self):
		order = self.order()
		pack = make_cad_pack(order.name)
		self.assertEqual(pack.sales_order, order.name)
		self.assertEqual(pack.quotation, order.custom_custom_customer_description)
		self.assertEqual(pack.customer_name, order.customer_name)
		self.assertEqual(pack.company, COMPANY)
		self.assertEqual(getdate(pack.order_date), getdate("2026-11-02"))
		self.assertEqual(pack.item_category, CATEGORY)
		self.assertEqual((pack.finish, pack.powdercoat_colour), ("Powdercoated", "RAL 7016"))
		self.assertEqual((pack.fabrication_working_days, pack.finishing_working_days), (25, 5))
		self.assertEqual((pack.tread_material, pack.design, pack.total_height_mm), ("4.5mm Durbar", "Straight Run", 2830))
		self.assertEqual((pack.customer_notes, pack.inhouse_notes), ("<p>Customer</p>", "<p>In-house</p>"))
		self.assertTrue(pack.is_new())

	def test_a_new_pack_shows_its_totals_before_it_is_saved(self):
		"""Jodie 19 Nov 2026: a new CAD Pack from the order showed Total Runs 0 and Total Landings 0."""
		pack = make_cad_pack(self.order().name)
		self.assertTrue(pack.is_new())
		self.assertEqual((pack.total_runs, pack.total_landings), (2, 1))

	def test_a_new_pack_has_the_standard_execution_class_and_drawings_id(self):
		"""Jodie 19 Nov 2026: Execution Classification and Structural Drawings ID "should be standard"."""
		pack = make_cad_pack(self.order().name)
		self.assertEqual((pack.execution_classification, pack.structural_drawings_id), ("EXC Class2", "GFS"))
		pack.execution_classification = "EXC3"
		pack.insert()
		self.assertEqual(frappe.db.get_value("CAD Pack", pack.name, "execution_classification"), "EXC3")

	def test_rows_split_into_runs_and_landings_with_numbers(self):
		pack = make_cad_pack(self.order().name)
		self.assertEqual((len(pack.runs), len(pack.landings)), (2, 1))
		run = pack.runs[0]
		self.assertEqual((run.total_height_ftf_mm, run.total_going_mm, run.tread_going_mm, run.no_of_treads, run.staircase_pitch), (2830.5, 3500, 250, 14, 37.04))
		self.assertEqual(run.tread_type, "Extended")
		self.assertEqual((run.bottom_tread_rise_mm, pack.landings[0].height_mm), (187.5, 3040))
		self.assertEqual(pack.landings[0].width_mm, 950)
		self.assertEqual(pack.landings[0].landing_posts, "4 posts with bracing")

	def test_a_landing_is_placed_after_the_runs_before_it(self):
		"""JV-1 (Jodie 14 Nov): Straight Run with Top Landing showed Position (after run) 0; it is after run 1."""
		pack = make_cad_pack(self.order().name)
		self.assertEqual(pack.landings[0].after_run, 2)
		order = self.order(custom_staircase_items=[
			{"staircase_type": "Landing", "staircase_spec_name": "Bottom Landing"},
			{"staircase_type": "Run", "staircase_spec_name": "Run 1"},
			{"staircase_type": "Landing", "staircase_spec_name": "Top Landing"},
		])
		self.assertEqual([row.after_run for row in make_cad_pack(order.name).landings], [0, 1])

	def test_the_runs_handrail_design_fills_balustrade_type_once(self):
		"""JV-2 (Jodie 14 Nov): one balustrade per staircase; the run rows and the print show it."""
		if not frappe.db.exists("Balustrade Type", "Classic Spindle"):
			frappe.get_doc({"doctype": "Balustrade Type", "balustrade_type_name": "Classic Spindle"}).insert()
		frappe.db.set_value("Balustrade Type", "Classic Spindle", "enabled", 1)  # this test's own list (Jodie took it off live's, 1 Dec)
		pack = make_cad_pack(self.order().name)
		self.assertEqual(pack.balustrade_type, "Classic Spindle")
		self.assertEqual([run.handrail_balustrade for run in pack.runs], ["Classic Spindle", "Classic Spindle"])
		pack.balustrade_type = "Glass" if frappe.db.exists("Balustrade Type", "Glass") else frappe.get_doc({"doctype": "Balustrade Type", "balustrade_type_name": "Glass"}).insert().name
		pack.runs[0].handrail_balustrade = "Classic Spindle"
		pack.insert()
		self.assertEqual([run.handrail_balustrade for run in pack.runs], ["Glass", "Glass"])

	def test_a_handrail_design_not_on_the_list_is_kept_in_extra_information(self):
		frappe.db.delete("Balustrade Type", {"name": "Classic Spindle"})
		pack = make_cad_pack(self.order().name)
		self.assertFalse(pack.balustrade_type)
		self.assertEqual([run.handrail_balustrade for run in pack.runs], [None, None])
		self.assertIn("Classic Spindle", pack.extra_information)

	def test_runs_with_different_handrail_designs_ask_for_one(self):
		order = self.order(custom_staircase_items=[
			{"staircase_type": "Run", "staircase_spec_name": "Run 1", "handrail_ddesign": "Glass"},
			{"staircase_type": "Run", "staircase_spec_name": "Run 2", "handrail_ddesign": "Spindle"},
		])
		pack = make_cad_pack(order.name)
		self.assertFalse(pack.balustrade_type)
		self.assertIn("the runs say Glass, Spindle; choose one", pack.extra_information)

	def test_a_real_order_with_many_long_lines_saves(self):
		"""Found on the copy: seven item names joined were too long for Product, so the pack could not be saved."""
		from fabrication_works.api import fill_pack

		order = frappe.get_doc("Sales Order", self.order().name)
		names = [f"Mezzanine Handrail-T1 Section {n} Post-Galvanised, kickboards and fixings" for n in range(7)]
		for name in names:
			order.append("items", {"item_code": order.items[0].item_code, "item_name": name, "qty": 1})
		pack = fill_pack(order)
		self.assertGreater(len(pack.product), 140)
		pack.insert()
		self.assertTrue(all(name in pack.product for name in names))

	def test_location_is_the_address_on_one_line_and_the_phone_comes_from_it(self):
		order = self.order()
		address = frappe.get_doc({"doctype": "Address", "address_title": "Walk Farm", "address_type": "Shipping", "address_line1": "Walk Farm", "city": "Tring", "country": "United Kingdom", "phone": "07929 000000"}).insert(ignore_permissions=True)
		raw = "Walk Farm,<br>\nIcknield Way, Tring,<br>\nHP23 4JU, United Kingdom,<br>\n<br>Phone: 07929 000000<br>Email: walk@example.com<br>"
		frappe.db.set_value("Sales Order", order.name, {"shipping_address": raw, "shipping_address_name": address.name, "contact_mobile": None, "contact_phone": None})
		pack = make_cad_pack(order.name)
		self.assertEqual(pack.customer_location, "Walk Farm, Icknield Way, Tring, HP23 4JU, United Kingdom")
		self.assertEqual(pack.customer_tel, "07929 000000")

	def test_plain_figure_with_mm_is_kept(self):
		self.assertEqual(make_cad_pack(self.order().name).runs[0].total_width_mm, 900)

	def test_unclear_figures_are_blank_and_their_wording_kept(self):
		# An order saved before dimensions became figures only; the Quotation now refuses such values.
		order = self.order()
		run, landing = order.staircase_items[0], order.staircase_items[2]
		frappe.db.set_value("Staircase Run", run.name, "tread_rise", "175-200")
		frappe.db.set_value("Staircase Run", landing.name, "landing_height_mm", "circa 3040")
		pack = make_cad_pack(order.name)
		self.assertFalse(pack.runs[0].bottom_tread_rise_mm)
		self.assertFalse(pack.landings[0].height_mm)
		self.assertIn("175-200", pack.extra_information)
		self.assertIn("Run 1", pack.extra_information)
		self.assertIn("circa 3040", pack.extra_information)
		self.assertNotIn("900mm", pack.extra_information)

	def test_handrails_both_only_from_quantity_two(self):
		pack = make_cad_pack(self.order().name)
		self.assertEqual(pack.runs[0].handrails, "Both")
		self.assertFalse(pack.runs[1].handrails)

	def test_filled_pack_saves_with_the_hand_worked_dates(self):
		pack = make_cad_pack(self.order().name).insert()
		self.assertEqual(getdate(pack.dispatch_date), getdate("2026-12-18"))
		self.assertEqual((pack.total_runs, pack.total_landings), (2, 1))

	def test_an_order_made_before_the_app_fills_from_its_quotation(self):
		order = self.order()
		frappe.db.delete("Staircase Run", {"parent": order.name, "parenttype": "Sales Order"})
		for field in ("tread_material", "staircase_design", "total_height_mm", "finish", "powdercoat_colour", "custom_customer_note", "custom_customer_description"):
			frappe.db.set_value("Sales Order", order.name, field, None)
		frappe.db.set_value("Sales Order", order.name, {"fabrication_working_days": 0, "finishing_working_days": 0})
		pack = make_cad_pack(order.name)
		self.assertEqual((pack.tread_material, pack.design, pack.total_height_mm), ("4.5mm Durbar", "Straight Run", 2830))
		self.assertEqual((pack.finish, pack.powdercoat_colour), ("Powdercoated", "RAL 7016"))
		self.assertEqual((pack.fabrication_working_days, pack.finishing_working_days), (25, 5))
		self.assertEqual((pack.customer_notes, pack.inhouse_notes), ("<p>Customer</p>", "<p>In-house</p>"))
		self.assertEqual((len(pack.runs), len(pack.landings)), (2, 1))

	def test_order_values_win_over_the_quotation(self):
		order = self.order()
		frappe.db.set_value("Sales Order", order.name, "finish", "Galvanised")
		self.assertEqual(make_cad_pack(order.name).finish, "Galvanised")

	def test_draft_order_is_refused_by_name(self):
		order = self.order(submit=False)
		with self.assertRaises(frappe.ValidationError) as caught:
			make_cad_pack(order.name)
		self.assertIn(order.name, str(caught.exception))

	def test_second_live_pack_is_refused_naming_the_first(self):
		order = self.order()
		first = make_cad_pack(order.name).insert()
		with self.assertRaises(frappe.ValidationError) as caught:
			make_cad_pack(order.name)
		self.assertIn(first.name, str(caught.exception))
		duplicate = frappe.copy_doc(first)
		with self.assertRaises(frappe.ValidationError):
			duplicate.insert()

	def test_a_revision_of_the_pack_is_allowed(self):
		order = self.order()
		first = make_cad_pack(order.name).insert()
		first.submit()
		first.cancel()
		revision = frappe.copy_doc(first)
		revision.docstatus = 0
		revision.amended_from = first.name
		revision.insert()
		self.assertEqual(revision.works_order_no, first.name)

	def test_after_cancelling_a_new_pack_can_be_created(self):
		order = self.order()
		first = make_cad_pack(order.name).insert()
		first.submit()
		first.cancel()
		self.assertEqual(make_cad_pack(order.name).sales_order, order.name)

	def test_company_that_does_not_issue_packs_is_refused(self):
		order = self.order()
		frappe.db.set_value("Company", COMPANY, "issues_cad_packs", 0)
		try:
			with self.assertRaises(frappe.ValidationError) as caught:
				make_cad_pack(order.name)
			self.assertIn(OTHER_COMPANY_NOTE, str(caught.exception))
		finally:
			frappe.db.set_value("Company", COMPANY, "issues_cad_packs", 1)

	def _user(self, email, role):
		if not frappe.db.exists("User", email):
			frappe.get_doc({"doctype": "User", "email": email, "first_name": "Test", "send_welcome_email": 0, "roles": [{"role": role}]}).insert(ignore_permissions=True)
		return email

	def test_user_who_can_create_packs_but_not_read_the_order_is_refused(self):
		order = self.order()
		role = "Fabrication Test Pack Only"
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)
		add_permission("CAD Pack", role, 0)
		update_permission_property("CAD Pack", role, 0, "create", 1)
		email = self._user("cad-pack-only@example.com", role)
		frappe.clear_cache()
		frappe.set_user(email)
		try:
			self.assertTrue(frappe.has_permission("CAD Pack", "create"))
			self.assertFalse(frappe.has_permission("Sales Order", "read", order.name))
			with self.assertRaises(frappe.PermissionError):
				make_cad_pack(order.name)
		finally:
			frappe.set_user("Administrator")

	def test_user_who_can_read_the_order_but_not_create_packs_is_refused(self):
		order = self.order()
		email = self._user("order-reader-only@example.com", "Sales User")
		frappe.set_user(email)
		try:
			self.assertTrue(frappe.has_permission("Sales Order", "read", order.name))
			with self.assertRaises(frappe.PermissionError):
				make_cad_pack(order.name)
		finally:
			frappe.set_user("Administrator")

	def test_clear_number(self):
		for value, expected in (("900", 900), ("900mm", 900), (" 37.04 ", 37.04), ("0", 0)):
			self.assertEqual(clear_number(value), expected, value)
		for value in ("175-200", "~250", "Spiral", "750+980", "N/A", "", None, "2150 Diameter", "-5"):
			self.assertIsNone(clear_number(value), value)
