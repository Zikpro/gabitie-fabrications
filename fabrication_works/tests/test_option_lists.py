"""Oracle: Kamran 7 Nov 2026, lists the office keeps itself; Field List 7A (treads carry unchanged)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fabrication_works.api import make_cad_pack
from fabrication_works.patches import seed_option_lists
from fabrication_works.setup import OPTION_LISTS
from fabrication_works.tests.helpers import ensure_world, new_pack, no_commit
from fabrication_works.tests import test_make_cad_pack as making

LINKS = {
	("CAD Pack", "finish"): "Finish",
	("CAD Pack", "stringer_type"): "Stringer Type",
	("CAD Pack", "balustrade_type"): "Balustrade Type",
	("CAD Pack Run", "tread_type"): "Tread Type",
	("CAD Pack Run", "bottom_design"): "Stringer Design",
	("CAD Pack Landing", "landing_stringer_design"): "Stringer Design",
	("Quotation", "finish"): "Finish",
	("Sales Order", "finish"): "Finish",
}


def without(doctype, name):
	"""Take an entry off a list for one test; the caller puts it back."""
	saved = frappe.get_doc(doctype, name).as_dict()
	frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)
	return saved


def put_back(saved):
	if not frappe.db.exists(saved.doctype, saved.name):
		frappe.get_doc({k: v for k, v in saved.items() if k not in ("name", "creation", "modified")}).insert(ignore_permissions=True)


class TestOptionLists(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_world()
		making.TestMakeCADPack.setUpClass()

	def test_each_option_field_is_a_link_to_a_list_offering_only_enabled_entries(self):
		for (doctype, fieldname), target in LINKS.items():
			field = frappe.get_meta(doctype).get_field(fieldname)
			self.assertEqual((field.fieldtype, field.options), ("Link", target), f"{doctype}.{fieldname}")
			self.assertIn('"enabled"', field.link_filters or "", f"{doctype}.{fieldname}")

	def test_lists_start_with_the_defaults_and_the_quotation_options(self):
		for value in ("Open", "Extended", "Closed", "Mesh"):
			self.assertTrue(frappe.db.exists("Tread Type", value), value)
		for value in ("Std 50 x 100 mm Box", "8 x 250 mm Flat", "None"):
			self.assertTrue(frappe.db.exists("Stringer Design", value), value)
		options = frappe.get_meta("Quotation").get_field("custom_stringer_bar").options.split("\n")
		for value in filter(None, (option.strip() for option in options)):
			self.assertTrue(frappe.db.exists("Stringer Type", value), value)
		self.assertEqual(frappe.db.get_value("Finish", "Powdercoated", "needs_powdercoat_colour"), 1)
		self.assertEqual(frappe.db.get_value("Finish", "Galvanised", "needs_powdercoat_colour"), 0)

	def test_seeding_adds_a_quotation_option_that_is_missing(self):
		from fabrication_works.setup import seed_option_lists as seed

		value = "Center Spine 120x60x3.5"
		self.assertIn(value, frappe.get_meta("Quotation").get_field("custom_stringer_bar").options)
		self.assertFalse(frappe.get_all("CAD Pack", filters={"stringer_type": value}), "must come only from the Quotation")
		saved = without("Stringer Type", value)
		try:
			seed()
			self.assertTrue(frappe.db.exists("Stringer Type", value))
		finally:
			put_back(saved)

	def test_a_new_entry_needs_no_development(self):
		if not frappe.db.exists("Finish", "Test Polyester Coat"):
			frappe.get_doc({"doctype": "Finish", "finish_name": " Test Polyester Coat ", "needs_powdercoat_colour": 1}).insert()
		pack = new_pack(finish="Test Polyester Coat", powdercoat_colour="RAL 9005").insert()
		self.assertEqual(pack.finish, "Test Polyester Coat")
		self.assertEqual(pack.finish_needs_colour, 1)

	def test_seeding_twice_keeps_the_office_edits(self):
		frappe.db.set_value("Tread Type", "Mesh", {"enabled": 0, "description": "Office note"})
		try:
			with no_commit(seed_option_lists):
				seed_option_lists.execute()
				seed_option_lists.execute()
			self.assertEqual(frappe.db.get_value("Tread Type", "Mesh", ["enabled", "description"]), (0, "Office note"))
			self.assertEqual(frappe.db.count("Tread Type", {"name": "Mesh"}), 1)
		finally:
			frappe.db.set_value("Tread Type", "Mesh", {"enabled": 1, "description": None})

	def test_backfill_marks_saved_finishes_that_ask_for_a_colour(self):
		pack = new_pack(finish="Powdercoated").insert()
		plain = new_pack(finish="Galvanised").insert()
		frappe.db.set_value("CAD Pack", pack.name, "finish_needs_colour", 0)
		with no_commit(seed_option_lists):
			seed_option_lists.execute()
			seed_option_lists.execute()
		self.assertEqual(frappe.db.get_value("CAD Pack", pack.name, "finish_needs_colour"), 1)
		self.assertEqual(frappe.db.get_value("CAD Pack", plain.name, "finish_needs_colour"), 0)

	def test_a_new_pack_shows_the_colour_before_it_is_saved(self):
		# Found on the copy: the colour was hidden on Create -> CAD Pack until the pack was saved.
		pack = make_cad_pack(making.TestMakeCADPack().order().name)
		self.assertEqual((pack.finish, pack.finish_needs_colour), ("Powdercoated", 1))
		frappe.db.set_value("Finish", "Powdercoated", "needs_powdercoat_colour", 0)
		try:
			self.assertEqual(make_cad_pack(making.TestMakeCADPack().order().name).finish_needs_colour, 0)
		finally:
			frappe.db.set_value("Finish", "Powdercoated", "needs_powdercoat_colour", 1)

	def test_listed_values_carry_from_the_quotation(self):
		pack = make_cad_pack(making.TestMakeCADPack().order(custom_stringer_bar="Spiral").name)
		self.assertEqual(pack.stringer_type, "Spiral")
		self.assertEqual(pack.runs[0].tread_type, "Extended")
		pack.insert()

	def test_a_value_taken_off_a_list_is_left_blank_and_named(self):
		order = making.TestMakeCADPack().order(custom_stringer_bar="Spiral")
		stringer, tread = without("Stringer Type", "Spiral"), without("Tread Type", "Extended")
		try:
			pack = make_cad_pack(order.name)
			self.assertIsNone(pack.stringer_type)
			self.assertIsNone(pack.runs[0].tread_type)
			self.assertIn("Spiral (not on the Stringer Type list)", pack.extra_information)
			self.assertIn("Extended (not on the Tread Type list)", pack.extra_information)
			pack.insert()
		finally:
			put_back(stringer)
			put_back(tread)

	def test_a_value_switched_off_on_its_list_is_left_blank_and_named(self):
		"""Staff take an entry off a list by unticking Enabled; the carry from the Quotation only checked that the
		entry existed, so a switched-off Classic Spindle would still have filled every new pack (Jodie 1 Dec 2026)."""
		order = making.TestMakeCADPack().order(custom_stringer_bar="Spiral")
		for doctype, name in (("Stringer Type", "Spiral"), ("Tread Type", "Extended"), ("Balustrade Type", "Classic Spindle")):
			if not frappe.db.exists(doctype, name):
				frappe.get_doc({"doctype": doctype, frappe.get_meta(doctype).autoname.split(":", 1)[1]: name}).insert(ignore_permissions=True)
			frappe.db.set_value(doctype, name, "enabled", 0)
		pack = make_cad_pack(order.name)
		self.assertIsNone(pack.stringer_type)
		self.assertIsNone(pack.runs[0].tread_type)
		self.assertIsNone(pack.balustrade_type)
		for line in ("Spiral (not on the Stringer Type list)", "Extended (not on the Tread Type list)", "Classic Spindle (not on the Balustrade Type list)"):
			self.assertIn(line, pack.extra_information)
		for doctype, name in (("Stringer Type", "Spiral"), ("Tread Type", "Extended"), ("Balustrade Type", "Classic Spindle")):
			frappe.db.set_value(doctype, name, "enabled", 1)
		pack = make_cad_pack(order.name)  # switched back on, they carry again
		self.assertEqual((pack.stringer_type, pack.runs[0].tread_type, pack.balustrade_type), ("Spiral", "Extended", "Classic Spindle"))

	def test_every_list_has_its_seed_definition(self):
		for name, spec in OPTION_LISTS.items():
			self.assertTrue(frappe.get_meta(name).has_field(spec["field"]), name)

	def test_a_finish_can_ask_for_a_colour_from_the_quick_entry(self):
		"""Found in the 14 Nov UI walk: Add Finish opened a dialog with only the name, so the colour tick needed Edit Full Form."""
		self.assertTrue(frappe.get_meta("Finish").get_field("needs_powdercoat_colour").allow_in_quick_entry)
