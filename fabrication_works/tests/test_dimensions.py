"""Oracle: Kamran 7 Nov 2026, approved: a clear figure is kept (900mm becomes 900), anything else is left
blank and its wording copied into that row's Things To Note. Fields stay text so the site's prints are unchanged."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fabrication_works.dimensions import DIMENSIONS, HELP, clean_saved_rows, figure
from fabrication_works.tests import test_make_cad_pack as making
from fabrication_works.tests import test_carry as carrying


class TestDimensions(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		making.TestMakeCADPack.setUpClass()

	def quotation(self, **row):
		values = {"staircase_type": "Run", "staircase_spec_name": "Run 1", **row}
		return carrying.TestCarry().quotation(custom_staircase_items=[values])

	def test_a_figure_typed_with_mm_is_tidied_and_others_kept_as_typed(self):
		quotation = self.quotation(total_width="900mm", floor_to_floor_height="2830.50", tread_going=" 250 ", pitch="")
		row = quotation.custom_staircase_items[0]
		self.assertEqual((row.total_width, row.floor_to_floor_height, row.tread_going, row.pitch), ("900", "2830.50", "250", ""))

	def test_wording_in_a_dimension_is_refused_naming_row_field_and_value(self):
		with self.assertRaises(frappe.ValidationError) as caught:
			self.quotation(tread_rise="175-200", handrail_length_mm="N/A")
		message = str(caught.exception)
		for text in ("Run 1", "Tread Rise (mm): 175-200", "Handrail Length (mm): N/A", "Things To Note"):
			self.assertIn(text, message)

	def test_every_dimension_shows_the_rule_before_typing(self):
		meta = frappe.get_meta("Staircase Run")
		for fieldname in DIMENSIONS:
			self.assertEqual(meta.get_field(fieldname).description, HELP, fieldname)

	def test_saved_rows_keep_figures_and_move_wording_once(self):
		quotation = self.quotation(total_width="1000", things_to_note="<p>Existing note</p>")
		quotation.submit()
		row = quotation.custom_staircase_items[0].name
		frappe.db.set_value("Staircase Run", row, {"total_width": "900mm", "tread_rise": "175-200", "pitch": "Spiral"})
		clean_saved_rows()
		clean_saved_rows()
		saved = frappe.db.get_value("Staircase Run", row, ["total_width", "tread_rise", "pitch", "things_to_note"], as_dict=True)
		self.assertEqual((saved.total_width, saved.tread_rise, saved.pitch), ("900", "", ""))
		self.assertTrue(saved.things_to_note.startswith("<p>Existing note</p>"))
		self.assertEqual(saved.things_to_note.count("Moved from the dimensions"), 1)
		self.assertIn("Tread Rise (mm): 175-200", saved.things_to_note)
		self.assertIn("Pitch (degrees): Spiral", saved.things_to_note)
		self.assertEqual(frappe.db.get_value("Quotation", quotation.name, "docstatus"), 1)

	def test_the_rule_matches_the_cad_pack_reading(self):
		from fabrication_works.api import clear_number

		for value in ("900", "900mm", " 37.04 ", "0", "175-200", "~250", "Spiral", "750+980", "N/A", "2150 Diameter", "-5"):
			self.assertEqual(figure(value) is None, clear_number(value) is None, value)
