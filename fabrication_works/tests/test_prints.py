"""Oracle: the workbook's Specification Chart and Specification Layout sheets, and Requirements section 4."""

import glob
import re

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils.pdf import get_pdf

from fabrication_works.tests.helpers import ensure_world, new_pack

STAIRCASES = "Staircases"
CHART_LABELS = (
	"Tread Material", "Stringer Type", "Stringer Style", "Staircase Mount", "Top Connection", "Bottom Connection",
	"Requires Less Than 100 mm Gap", "Total Height FTF (mm)", "Total Going (mm)", "Total Width, overall (mm)",
	"Bottom Tread Rise (mm)", "Tread Going (mm)", "No. of Treads", "Bottom Design", "300 mm Handrail Extension",
	"Staircase Pitch (degrees)", "Landing Stringer Design", "Landing Height (mm)", "Landing Width (mm)",
	"Landing Length (mm)", "Alignment to Landing", "Handrail Exit", "Landing Posts", "Post Bracing (over 2 m)",
)


class TestPrints(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_world()
		for name in (STAIRCASES, "Other Product"):
			if not frappe.db.exists("Item Category - Enquiry", name):
				frappe.get_doc({"doctype": "Item Category - Enquiry", "name1": name}).insert(ignore_permissions=True)
		if not frappe.db.exists("Special Requirement Element", "Finish"):
			frappe.get_doc({"doctype": "Special Requirement Element", "element_name": "Finish"}).insert()

	def pack(self, category=STAIRCASES, **values):
		base = {
			"item_category": category, "design": "Straight Run", "total_height_mm": 2830, "finish": "Powdercoated",
			"powdercoat_colour": "RAL 7016", "tread_material": "4.5mm Durbar", "stringer_type": "50x100mm",
			"customer_notes": "<p>Customer wording</p>", "inhouse_notes": "<p>IN-HOUSE ONLY</p>",
			"upgrades_notes": "<p>Upgrade wording</p>",
			"order_date": "2026-11-02", "fabrication_working_days": 25, "finishing_working_days": 5,
		}
		base.update(values)
		pack = new_pack(**base)
		pack.append("runs", {"handrail_balustrade": "Classic Spindle", "total_height_ftf_mm": 2830.5, "tread_going_mm": 250, "bottom_tread_rise_mm": 187.5, "no_of_treads": 14, "tread_type": "Extended", "handrails": "Both", "bottom_design": "None", "handrail_extension_300mm": 1, "staircase_pitch": 37.04})
		pack.append("landings", {"after_run": 1, "width_mm": 950, "length_mm": 1200, "handrail_exit": "Forward", "landing_posts": "4 posts"})
		pack.append("special_requirements", {"element": "Finish", "requirement": "Composite board", "product_brand_colour": "Brand X, grey"})
		return pack.insert()

	def render(self, pack, print_format=None):
		return frappe.get_print("CAD Pack", pack.name, print_format)

	def test_staircase_print_has_every_chart_label(self):
		html = self.render(self.pack(), "CAD Pack Staircase")
		for label in CHART_LABELS:
			self.assertIn(label, html)

	def test_staircase_print_has_both_pages(self):
		html = self.render(self.pack(), "CAD Pack Staircase")
		self.assertIn("Specification Chart", html)
		self.assertIn("Specification Layout", html)

	def test_wording_not_codes_and_clean_numbers(self):
		html = self.render(self.pack(), "CAD Pack Staircase")
		for text in ("Extended", "Both", "Forward", "4.5mm Durbar"):
			self.assertIn(text, html)

	def test_each_run_prints_the_staircases_balustrade(self):
		"""JV-2 (Jodie 14 Nov 2026): WO-80020687 printed the run's Classic Spindle under Balustrade Type Glass."""
		for name in ("Glass", "Classic Spindle"):
			if not frappe.db.exists("Balustrade Type", name):
				frappe.get_doc({"doctype": "Balustrade Type", "balustrade_type_name": name}).insert()
		html = self.render(self.pack(balustrade_type="Glass"), "CAD Pack Staircase")
		self.assertIn('<td class="field-name">Handrail / Balustrade</td><td>Glass</td>', html)
		self.assertNotIn("Classic Spindle", html)
		# Kamran 14 Nov 2026: measurements show the thousands separator, and only the decimals they have.
		self.assertIn(">2,830.5<", html)
		self.assertIn(">187.5<", html)
		self.assertIn(">250<", html)
		self.assertIn(">14<", html)
		self.assertIn("2,830 mm", html)
		self.assertNotIn("250.0", html)
		self.assertNotIn(">2830.5<", html)

	def test_figures_keep_their_decimals_and_get_separators(self):
		from fabrication_works.prints import cad_figure

		for value, shown in ((2830, "2,830"), (2830.0, "2,830"), (188.67, "188.67"), (37.04, "37.04"), (900.5, "900.5"), (12345.678, "12,345.678"), (1234567, "1,234,567"), ("2830", "2,830"), (0, "0"), (None, ""), ("about 2830", "about 2830"), ("<b>", "&lt;b&gt;")):
			self.assertEqual(cad_figure(value), shown, value)

	def test_special_requirements_on_both_prints(self):
		for print_format in ("CAD Pack Staircase", "CAD Pack Standard"):
			html = self.render(self.pack(), print_format)
			self.assertIn("Composite board", html, print_format)
			self.assertIn("Brand X, grey", html, print_format)

	def test_a_blank_note_prints_no_heading(self):
		"""Found on the copy: a real Quotation's note held only tab characters and printed an empty heading."""
		html = self.render(self.pack(customer_notes="\t\t\t", upgrades_notes="<p> </p>"), "CAD Pack Staircase")
		self.assertNotIn("Customer Notes", html)
		self.assertNotIn("Upgrades / Non-standard / Notes", html)

	def test_a_typical_staircase_prints_on_two_pages_like_the_workbook(self):
		"""Workbook: one Specification Chart page and one Specification Layout page. Found on the copy: three."""
		import io

		from pypdf import PdfReader

		pack = self.pack()
		pack.append("runs", {"handrail_balustrade": "Classic Spindle", "total_height_ftf_mm": 1525, "tread_going_mm": 250, "no_of_treads": 8, "tread_type": "Extended", "handrails": "Left"})
		pack.save()
		# As the PDF test below: the test site's stylesheet links cannot be fetched here, so this measures the print's
		# own styles; the real PDF is counted on the cloud copy too.
		html = re.sub(r"<link[^>]*>", "", self.render(pack, "CAD Pack Staircase"))
		pdf = get_pdf(html, {"load-error-handling": "ignore", "load-media-error-handling": "ignore"})
		self.assertEqual(len(PdfReader(io.BytesIO(pdf)).pages), 2)

	def test_inhouse_notes_stay_off_both_prints(self):
		for print_format in ("CAD Pack Staircase", "CAD Pack Standard"):
			html = self.render(self.pack(), print_format)
			self.assertNotIn("IN-HOUSE ONLY", html, print_format)
			self.assertIn("Customer wording", html, print_format)

	def test_inhouse_notes_print_when_the_setting_is_ticked(self):
		frappe.db.set_single_value("Drawing Confirmation Settings", "show_inhouse_notes_on_prints", 1)
		try:
			for print_format in ("CAD Pack Staircase", "CAD Pack Standard"):
				self.assertIn("IN-HOUSE ONLY", self.render(self.pack(), print_format), print_format)
		finally:
			frappe.db.set_single_value("Drawing Confirmation Settings", "show_inhouse_notes_on_prints", 0)

	def test_standard_print_has_key_dates_and_finish(self):
		html = self.render(self.pack(category="Other Product"), "CAD Pack Standard")
		self.assertIn(frappe.utils.formatdate("2026-12-18"), html)
		self.assertIn("Powdercoated, RAL 7016", html)
		self.assertNotIn("Specification Chart", html)

	def test_default_print_follows_the_item_category(self):
		self.assertIn("Specification Chart", self.render(self.pack(category=STAIRCASES)))
		self.assertNotIn("Specification Chart", self.render(self.pack(category="Other Product")))
		self.assertEqual(frappe.get_meta("CAD Pack").default_print_format, "CAD Pack")

	def test_pack_with_no_category_or_rows_still_prints(self):
		pack = new_pack().insert()
		self.assertIn(pack.works_order_no, self.render(pack))

	def test_more_than_four_runs_stay_on_the_page(self):
		pack = self.pack()
		for _ in range(5):
			pack.append("runs", {"total_width_mm": 900})
		pack.save()
		html = self.render(pack, "CAD Pack Staircase")
		self.assertIn("Run 6", html)
		self.assertEqual(html.count("<h3>Runs</h3>"), 2)

	def test_user_text_is_escaped(self):
		pack = self.pack(design="<script>alert(1)</script>")
		self.assertNotIn("<script>alert(1)</script>", self.render(pack, "CAD Pack Staircase"))

	def test_no_class_clashes_with_the_sites_print_styles(self):
		"""On the real site, Bootstrap's .label drew every field name as a floating box. Oracle: a PDF from the copy."""
		clashing = {"label", "badge", "btn", "alert", "row", "col", "container", "table", "page-break"}
		for pattern in ("templates/print/*.html", "fabrication_works/print_format/*/*.html"):
			for path in glob.glob(frappe.get_app_path("fabrication_works", pattern)):
				with open(path) as handle:
					for classes in re.findall(r'class="([^"{]*)"', handle.read()):
						self.assertEqual(set(classes.split()) & clashing, set(), path)

	def test_print_produces_a_pdf(self):
		html = self.render(self.pack())
		# A test site's hostname does not resolve for the PDF tool, so assets are not fetched here.
		# The PDF with its real assets and letter head is checked on the cloud copy.
		html = re.sub(r"<link[^>]*>", "", html)
		pdf = get_pdf(html, {"load-error-handling": "ignore", "load-media-error-handling": "ignore"})
		self.assertTrue(pdf.startswith(b"%PDF"))
