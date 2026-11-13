"""Oracle: Jodie 13 Nov 2026, drawing requirement defaults from the Item Category like the working days, editable on the CAD Pack."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fabrication_works.api import make_cad_pack
from fabrication_works.setup import DRAWING_REQUIREMENTS, ITEM_CATEGORY
from fabrication_works.tests import test_make_cad_pack as making
from fabrication_works.tests.helpers import ensure_world

SIGN_OFF = "Customer drawings + sign-off"


class TestDrawingRequirementDefault(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_world()
		making.TestMakeCADPack.setUpClass()

	def category_of(self, pack):
		self.assertTrue(pack.item_category, "the test order needs an Item Category")
		return pack.item_category

	def test_the_category_choices_are_the_pack_choices(self):
		self.assertEqual(frappe.get_meta(ITEM_CATEGORY).get_field("default_drawing_requirement").options, DRAWING_REQUIREMENTS)
		self.assertEqual(frappe.get_meta("CAD Pack").get_field("drawing_requirement").options, DRAWING_REQUIREMENTS)

	def test_a_new_pack_takes_the_category_default_and_can_change_it(self):
		order = making.TestMakeCADPack().order().name
		category = self.category_of(make_cad_pack(order))
		frappe.db.set_value(ITEM_CATEGORY, category, "default_drawing_requirement", SIGN_OFF)
		try:
			pack = make_cad_pack(order)
			self.assertEqual(pack.drawing_requirement, SIGN_OFF)
			pack.drawing_requirement = "Production drawings only"
			pack.insert()
			self.assertEqual(frappe.db.get_value("CAD Pack", pack.name, "drawing_requirement"), "Production drawings only")
		finally:
			frappe.db.set_value(ITEM_CATEGORY, category, "default_drawing_requirement", None)

	def test_no_category_default_leaves_it_blank(self):
		order = making.TestMakeCADPack().order().name
		category = self.category_of(make_cad_pack(order))
		frappe.db.set_value(ITEM_CATEGORY, category, "default_drawing_requirement", None)
		self.assertFalse(make_cad_pack(order).drawing_requirement)
