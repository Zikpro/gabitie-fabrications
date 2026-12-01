"""Oracle: the key on the workbook's Specification Chart (column I) and Jodie 19 Nov 2026: "The box needs to say
the number because of the way our CAD works ... it could say 1 - Basic Com 2 - Spindle"."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fabrication_works.cad_codes import BALUSTRADE_ENTRIES, BALUSTRADE_RETIRED, cad_code, cad_select, seed_cad_codes
from fabrication_works.patches import balustrade_list_as_the_workbook, cad_codes_from_the_workbook
from fabrication_works.tests.helpers import ensure_world, new_pack

WORKBOOK_KEY = {
	"Balustrade Type": {"Basic Commercial": "1", "Spindle": "2", "Classic Commercial": "3", "Domestic Panel": "4"},
	"Tread Type": {"Open": "1", "Closed": "2", "Mesh": "3"},
	"Stringer Design": {"Std 50 x 100 mm Box": "1", "8 x 250 mm Flat": "2", "None": "3"},
}


class TestCadCodes(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_world()

	def test_the_lists_carry_the_workbooks_codes(self):
		cad_codes_from_the_workbook.execute()
		for doctype, codes in WORKBOOK_KEY.items():
			for name, code in codes.items():
				self.assertEqual(frappe.db.get_value(doctype, name, ["cad_code", "display_name"]), (code, f"{code} - {name}"), name)

	def test_the_balustrade_list_is_the_workbooks_plus_glass_none_and_custom(self):
		"""Jodie 1 Dec 2026: "make the list match the workbook (1 - Basic Commercial, 2 - Spindle, 3 - Classic
		Commercial, 4 - Domestic Panel), plus Glass, None and Custom" ... "Glass, None, Custom and Extended treads have
		no CAD number, so show the wording only"."""
		for name in BALUSTRADE_RETIRED:
			if not frappe.db.exists("Balustrade Type", name):
				frappe.get_doc({"doctype": "Balustrade Type", "balustrade_type_name": name}).insert()
		frappe.db.set_value("Balustrade Type", "Glass", "enabled", 0)  # the patch puts her list back on, whatever it found
		pack = new_pack(balustrade_type="Commercial").insert()
		balustrade_list_as_the_workbook.execute()
		balustrade_list_as_the_workbook.execute()
		offered = {row.name: row.display_name for row in frappe.get_all("Balustrade Type", filters={"enabled": 1}, fields=["name", "display_name"])}
		self.assertEqual(offered, {
			"Basic Commercial": "1 - Basic Commercial", "Spindle": "2 - Spindle", "Classic Commercial": "3 - Classic Commercial",
			"Domestic Panel": "4 - Domestic Panel", "Glass": "Glass", "None": "None", "Custom": "Custom",
		})
		self.assertEqual(set(offered), set(BALUSTRADE_ENTRIES))  # what fresh installs seed is the same list
		for name in ("Commercial", "Classic Spindle"):  # off the list, kept for the CAD Packs that use them
			self.assertEqual(frappe.db.get_value("Balustrade Type", name, "enabled"), 0, name)
		pack.reload()
		pack.save()
		self.assertEqual(pack.balustrade_type, "Commercial")
		for doctype, name in (("Balustrade Type", "Glass"), ("Balustrade Type", "None"), ("Balustrade Type", "Custom"), ("Tread Type", "Extended")):
			self.assertEqual(cad_code(doctype, name), name, f"{doctype} {name}: wording only")

	def test_a_code_the_site_has_set_is_never_changed(self):
		self.addCleanup(lambda: (frappe.db.set_value("Balustrade Type", "Spindle", "cad_code", ""), seed_cad_codes()))
		frappe.db.set_value("Balustrade Type", "Spindle", "cad_code", "9")
		seed_cad_codes()
		seed_cad_codes()
		self.assertEqual(frappe.db.get_value("Balustrade Type", "Spindle", ["cad_code", "display_name"]), ("9", "9 - Spindle"))
		self.assertEqual(frappe.db.count("Balustrade Type", {"name": "Spindle"}), 1)

	def test_saving_an_entry_works_out_what_it_shows(self):
		doc = frappe.get_doc({"doctype": "Tread Type", "tread_type_name": "Test Grating", "cad_code": " 7 "}).insert()
		self.assertEqual((doc.cad_code, doc.display_name), ("7", "7 - Test Grating"))
		doc.cad_code = ""
		doc.save()
		self.assertEqual(doc.display_name, "Test Grating")

	def test_pickers_show_the_code_and_store_the_wording(self):
		for doctype in WORKBOOK_KEY:
			meta = frappe.get_meta(doctype)
			self.assertEqual((meta.title_field, meta.show_title_field_in_link), ("display_name", 1), doctype)
		self.assertEqual(cad_code("Balustrade Type", "Spindle"), "2 - Spindle")

	def test_a_picker_option_reads_as_words_under_its_code(self):
		"""dev copy, 24 Nov 2026: under "2 - Spindle" the picker printed "Spindle, 1, 2", the name, the Enabled tick and
		the code, because the lists searched those fields. The line under an option is the entry's own Description, else
		its name; typing the code still finds it, as the label carries the code."""
		from frappe.desk.search import search_link

		checked = 0
		for doctype, codes in WORKBOOK_KEY.items():
			for name, code in codes.items():
				description = frappe.db.get_value(doctype, name, "description")
				found = search_link(doctype, name, page_length=50)
				option = next((r for r in found if r["value"] == name), None)
				self.assertIsNotNone(option, f"{doctype} {name!r} not offered when typed: {found}")
				self.assertEqual(option["label"], f"{code} - {name}", doctype)
				self.assertEqual(option["description"], ", ".join(filter(None, (name, description))), f"{doctype} {name}")
				self.assertIn(name, [r["value"] for r in search_link(doctype, f"{code} -", page_length=50)], f"{doctype} {code}")
				checked += 1
		self.assertEqual(checked, 10)  # B208: every workbook code was looked up

	def test_print_codes_for_the_fixed_choices(self):
		cases = {
			("handrails", "Both"): "0 - Both", ("handrails", "Left"): "1 - Left", ("handrails", "Right"): "2 - Right",
			("alignment_to_landing", "Left"): "1 - Left", ("alignment_to_landing", "Right"): "2 - Right",
			("handrail_exit", "None"): "0 - None", ("handrail_exit", "Left"): "1 - Left",
			("handrail_exit", "Right"): "2 - Right", ("handrail_exit", "Forward"): "3 - Forward",
		}
		for (field, value), shown in cases.items():
			self.assertEqual(cad_select(field, value), shown)
		# every choice the form offers has its workbook code
		for doctype, field in (("CAD Pack Run", "handrails"), ("CAD Pack Landing", "alignment_to_landing"), ("CAD Pack Landing", "handrail_exit")):
			for option in filter(None, frappe.get_meta(doctype).get_field(field).options.split("\n")):
				self.assertRegex(cad_select(field, option), r"^\d - ", f"{doctype}.{field} {option}")

	def test_the_form_labels_carry_the_workbook_key(self):
		self.assertEqual(frappe.get_meta("CAD Pack Run").get_label("handrails"), "Req Handrails B [0] L [1] R [2]")
		self.assertEqual(frappe.get_meta("CAD Pack Landing").get_label("alignment_to_landing"), "Staircase Alignment to Landing Left [1], Right [2]")
		self.assertEqual(frappe.get_meta("CAD Pack Landing").get_label("handrail_exit"), "Landing HR Exit Hole Left [1] Right [2] Forward [3] None [0]")

	def test_unknown_or_unsafe_wording_prints_as_typed(self):
		self.assertEqual(cad_code("Balustrade Type", "Not On The List"), "Not On The List")
		self.assertEqual(cad_code("Balustrade Type", "<b>x</b>"), "&lt;b&gt;x&lt;/b&gt;")
		self.assertEqual(cad_code("Balustrade Type", None), "")
		self.assertEqual(cad_select("handrails", "Sideways"), "Sideways")
