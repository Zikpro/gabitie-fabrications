"""Oracle: the workbook "1a Staircase full write up spec folder ERP.xlsx", one print page per tab (Jodie 19 Nov 2026):
Job Form, Specification Chart and Specification Layout, with the workbook's own labels and key; and Requirements section 4."""

import glob
import os
import re

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils.pdf import get_pdf

from fabrication_works.tests.helpers import ensure_world, new_pack

STAIRCASES = "Staircases"
# Column A of the workbook's Specification Chart, rows 10-38, as printed.
CHART_LABELS = (
	"Tread Material", "Stringer Bar", "Stringer Style", "Staircase Mount", "Top Connection", "Bottom Connection",
	"Req less than 100mm gap", "CB [1] or Domestic [2] or CC [3] or Dom P [4]", "Total Height of Stairs: FTF",
	"Total Going of Stairs", "Total Width of Stairs (overall)", "Bottom Tread Rise", "Tread Going", "No. of Treads",
	"Tread Open [1] or Closed [2] or BMS2402 [3]", "Req Handrails B [0] L [1] R [2]",
	"Bottom Design 50x100 RHS [1], 8 x 250 [2], None [3]", "Landing Stringer Design 50x100 RHS [1] 8 x 250 [2] None [3]",
	"300mm Handrail Extension", "Landing Height", "Landing Width", "Landing Length",
	"Staircase Alignment to Landing Left [1], Right [2]", "Landing HR EXIT Hole Left [1] Right [2] Forward [3] None [0]",
	"Landing Posts", "Landing Posts Bracing (over 2m)", "Staircase Pitch", "Upgrades / Non-standard / Notes",
)
# Column A of the workbook's Job Form, rows 1-34, and its standard notes in columns E-G.
JOB_FORM_LABELS = (
	"Works Order Number", "Sales Order", "Customer Name", "Company Name", "Customer Location", "Customer Lead No.",
	"Order Route", "Customer Tel", "Customer Email", "Order Date", "Expected Fabrication Completion Date",
	"Expected Finishing's Completion Date", "Expected Dispatch Date", "Product", "Design", "Staircase Usage",
	"Part K Category", "Total Height", "Total Runs", "Total Landings", "Additional Details", "Finishes", "Notes",
	"Collection/Delivery", "Assembly", "Execution Classification", "Structural Drawings ID", "Drawings Confirmed",
	"Longest Length", "Circa weight pre finish",
)
JOB_FORM_NOTES = (
	"Powdercoat/galv/nosings etc.", "Deliver By FRI", "Galvanising to EN ISO 1461, Painting to EN ISO 12944-7",
	"Technical Standard of Fabrication: BS EN 1090", "Welding Quality Standard: EN ISO 3834",
	"If yes; fitting contract sent", "Hard copy of customer's written confirmation should be added to file",
)


def inline_site_styles(html):
	"""The print's stylesheet links, read from this bench's built assets: the PDF tool cannot resolve a test site's
	hostname, and dropping the links measured unstyled HTML (3 pages here, 4 on the dev copy). Returns how many."""
	count = 0

	def inline(match):
		nonlocal count
		href = re.search(r'href="(/assets/[^"?]+\.css)', match.group(0))
		path = href and os.path.join(frappe.local.sites_path, href.group(1).lstrip("/"))
		if path and os.path.exists(path):
			count += 1
			with open(path) as f:
				return "<style>" + f.read() + "</style>"
		return ""

	return re.sub(r"<link[^>]*>", inline, html), count


def text_crossing_cell_borders(pdf):
	"""Characters drawn across a table cell's border in a PDF, i.e. text running out of its cell (or off the page, as
	the right-hand border is the page's edge). Returns (characters checked, borders found, [(page, x, text)])."""
	import io

	import pdfplumber

	checked, found, crossing = 0, 0, []
	with pdfplumber.open(io.BytesIO(pdf)) as document:
		for number, page in enumerate(document.pages, 1):
			borders = [r for r in page.rects if r["width"] < 2 and r["height"] > 3]
			found += len(borders)
			for char in page.chars:
				if not char["text"].strip():
					continue
				checked += 1
				middle = (char["top"] + char["bottom"]) / 2
				if any(
					b["top"] <= middle <= b["bottom"] and char["x0"] < b["x0"] - 0.2 and char["x1"] > b["x0"] + 0.2
					for b in borders
				):
					crossing.append((number, round(char["x0"], 1), char["text"]))
	return checked, found, crossing


def row_cells(html, label, table=0):
	"""The cells after a row's label in the n-th table that has it, as text: the runs in workbook order."""
	rows = re.findall(r'<tr><td class="field-name">' + re.escape(label) + r"</td>(.*?)</tr>", html, re.S)
	return [re.sub(r"<[^>]+>", "", cell).strip() for cell in re.findall(r'<td class="run">(.*?)</td>', rows[table], re.S)]


class TestPrints(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		from fabrication_works.tests.test_drawing_confirmation import TestDrawingConfirmation

		# Here, not inside a test: FrappeTestCase.setUpClass commits, which kept every pack made before it (TEST-LEAK-1).
		TestDrawingConfirmation.setUpClass()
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
			self.assertIn(f">{label}<", html.replace("&#39;", "'"))

	def test_staircase_print_has_every_job_form_line_and_note(self):
		"""Jodie 19 Nov 2026: "i think you are missing the JOB Form Page"."""
		html = self.render(self.pack(), "CAD Pack Staircase").replace("&#39;", "'")
		for label in JOB_FORM_LABELS:
			self.assertIn(f'<td class="field-name">{label}</td>', html)
		for note in JOB_FORM_NOTES:
			self.assertIn(note, html)

	def test_one_page_per_workbook_tab_in_its_order(self):
		html = self.render(self.pack(), "CAD Pack Staircase")
		pages = [html.index(title) for title in ("<h2>Jobs Form</h2>", "<h2>Specification Chart</h2>", "<h2>Specification Layout</h2>")]
		self.assertEqual(pages, sorted(pages))

	def test_job_form_values(self):
		html = self.render(self.pack(execution_classification="EXC3", collection_delivery="Delivery", assembly=1), "CAD Pack Staircase")
		self.assertIn('<td class="field-name">Execution Classification</td><td>EXC3</td>', html)
		self.assertIn('<td class="field-name">Collection/Delivery</td><td>Delivery</td>', html)
		self.assertIn('<td class="field-name">Assembly</td><td>YES</td>', html)
		self.assertIn('<td class="field-name">Total Runs</td><td>1</td>', html)
		self.assertIn("Quoted WD: 25", html)
		self.assertIn(frappe.utils.formatdate("2026-12-18"), html)

	def test_coded_cells_show_the_cad_number_with_the_wording(self):
		"""Jodie 19 Nov 2026: "The box needs to say the number because of the way our CAD works ... 1- Basic Com 2 - Spindle"."""
		pack = self.pack(balustrade_type="Spindle")
		pack.append("runs", {"tread_type": "Open", "handrails": "Right", "bottom_design": "8 x 250 mm Flat"})
		pack.landings[0].update({"alignment_to_landing": "Left", "landing_stringer_design": "Std 50 x 100 mm Box"})
		pack.save()
		html = self.render(pack, "CAD Pack Staircase")
		self.assertEqual(row_cells(html, "CB [1] or Domestic [2] or CC [3] or Dom P [4]"), ["2 - Spindle", "2 - Spindle", "", ""])
		self.assertEqual(row_cells(html, "Tread Open [1] or Closed [2] or BMS2402 [3]"), ["Extended", "1 - Open", "", ""])
		self.assertEqual(row_cells(html, "Req Handrails B [0] L [1] R [2]"), ["0 - Both", "2 - Right", "", ""])
		self.assertEqual(row_cells(html, "Bottom Design 50x100 RHS [1], 8 x 250 [2], None [3]"), ["3 - None", "2 - 8 x 250 mm Flat", "", ""])
		self.assertEqual(row_cells(html, "Landing Stringer Design 50x100 RHS [1] 8 x 250 [2] None [3]"), ["1 - Std 50 x 100 mm Box", "", "", ""])
		self.assertEqual(row_cells(html, "Staircase Alignment to Landing Left [1], Right [2]"), ["1 - Left", "", "", ""])
		self.assertEqual(row_cells(html, "Landing HR EXIT Hole Left [1] Right [2] Forward [3] None [0]"), ["3 - Forward", "", "", ""])
		self.assertIn("4.5mm Durbar", html)

	def test_a_landing_prints_under_the_run_it_follows(self):
		pack = self.pack()
		pack.append("runs", {"total_width_mm": 900})
		pack.landings[0].after_run = 2
		pack.save()
		html = self.render(pack, "CAD Pack Staircase")
		self.assertEqual(row_cells(html, "Landing Width"), ["", "950", "", ""])
		self.assertEqual(row_cells(html, "Landing Length"), ["", "1,200", "", ""])
		self.assertNotIn("Further Landings", html)

	def test_a_landing_with_no_run_column_prints_under_the_chart(self):
		"""More than one landing between runs is allowed (Q2), and a landing can come before the first run."""
		pack = self.pack()
		pack.append("landings", {"after_run": 1, "width_mm": 777})
		pack.append("landings", {"after_run": 0, "width_mm": 666})
		pack.save()
		html = self.render(pack, "CAD Pack Staircase")
		self.assertEqual(row_cells(html, "Landing Width"), ["950", "", "", ""])
		self.assertIn("<h3>Further Landings</h3>", html)
		self.assertIn(">After Run 1<", html)
		self.assertIn(">Landing 3<", html)  # no position and no free run column: named by its row on the form
		self.assertEqual(row_cells(html, "Landing Width", table=1), ["777", "666"])

	def test_a_landing_with_no_position_takes_the_first_free_run_column(self):
		"""Real data, dev copy 23 Nov 2026: 7 of 9 packs with a landing hold position 0 (made before the position
		existed), e.g. WO-80020686 "2x Runs with Mid Landing" printed its landing under the chart and ran to 4 pages."""
		pack = self.pack()
		pack.append("runs", {"total_width_mm": 900})
		pack.landings[0].after_run = 0
		pack.save()
		html = self.render(pack, "CAD Pack Staircase")
		self.assertEqual(row_cells(html, "Landing Width"), ["950", "", "", ""])
		self.assertNotIn("Further Landings", html)
		# Mixed: a placed landing keeps its column and the unplaced one takes the next free column, in row order.
		pack.landings[0].after_run = 1
		pack.append("landings", {"after_run": 0, "width_mm": 812})
		pack.append("runs", {"total_width_mm": 700})
		pack.append("landings", {"after_run": 0, "width_mm": 813})
		pack.save()
		html = self.render(pack, "CAD Pack Staircase")
		self.assertEqual(row_cells(html, "Landing Width"), ["950", "812", "813", ""])
		self.assertNotIn("Further Landings", html)

	def test_the_staircase_diagram_is_on_the_chart_page(self):
		html = self.render(self.pack(), "CAD Pack Staircase")
		self.assertIn('src="/assets/fabrication_works/images/staircase_terms.png"', html)
		self.assertTrue(os.path.exists(frappe.get_app_path("fabrication_works", "public", "images", "staircase_terms.png")))
		self.assertLess(html.index("<h2>Specification Chart</h2>"), html.index("staircase_terms.png"))
		self.assertLess(html.index("staircase_terms.png"), html.index("<h2>Specification Layout</h2>"))

	def test_the_picture_is_the_layout_and_the_extra_image_follows_it(self):
		"""Jodie 19 Nov 2026: "that staircase picture is the layout with dims ... the other attach could be extra image"."""
		self.assertEqual(frappe.get_meta("CAD Pack").get_label("layout_attachment"), "Extra Image")
		html = self.render(self.pack(staircase_picture="/files/layout-dims.png", layout_attachment="/files/extra.jpg"), "CAD Pack Staircase")
		layout = html.index("<h2>Specification Layout</h2>")
		self.assertLess(layout, html.index("/files/layout-dims.png"))
		self.assertLess(html.index("/files/layout-dims.png"), html.index("/files/extra.jpg"))
		html = self.render(self.pack(layout_attachment="/files/extra-notes.pdf"), "CAD Pack Staircase")
		self.assertIn("Extra file attached: extra-notes.pdf", html)

	def test_drawings_confirmed_says_whether_one_is_needed(self):
		cell = '<td class="field-name">Drawings Confirmed</td><td>{}</td>'
		html = self.render(self.pack(drawing_requirement="Production drawings only"), "CAD Pack Staircase")
		self.assertIn(cell.format("Not needed (Production drawings only)"), html)
		html = self.render(self.pack(drawing_requirement="Customer drawings + sign-off"), "CAD Pack Staircase")
		self.assertIn(cell.format("Not yet sent"), html)
		html = self.render(self.pack(drawing_requirement="Customer drawings + sign-off", drawings_confirmed="Signed copy on file 02/12/2026"), "CAD Pack Staircase")
		self.assertIn(cell.format("Signed copy on file 02/12/2026"), html)

	def test_drawings_confirmed_shows_the_latest_confirmation(self):
		from fabrication_works.tests.test_drawing_confirmation import EMAIL, TestDrawingConfirmation

		flow = TestDrawingConfirmation()
		confirmation = flow.sent()
		pack = frappe.get_doc("CAD Pack", confirmation.cad_pack)
		self.assertIn(f"Sent to customer ({confirmation.name})", self.render(pack, "CAD Pack Staircase"))
		frappe.set_user(EMAIL)
		try:
			flow.approve(confirmation)
		finally:
			frappe.set_user("Administrator")
		signed = frappe.utils.formatdate(frappe.utils.nowdate())
		self.assertIn(f"Approved, signed {signed} ({confirmation.name})", self.render(pack, "CAD Pack Staircase"))

	def test_each_run_prints_the_staircases_balustrade(self):
		"""JV-2 (Jodie 14 Nov 2026): WO-80020687 printed the run's Classic Spindle under Balustrade Type Glass."""
		for name in ("Glass", "Classic Spindle"):
			if not frappe.db.exists("Balustrade Type", name):
				frappe.get_doc({"doctype": "Balustrade Type", "balustrade_type_name": name}).insert()
		html = self.render(self.pack(balustrade_type="Glass"), "CAD Pack Staircase")
		self.assertEqual(row_cells(html, "CB [1] or Domestic [2] or CC [3] or Dom P [4]"), ["Glass", "", "", ""])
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

	def test_a_blank_note_prints_nothing(self):
		"""Found on the copy: a real Quotation's note held only tab characters and printed an empty heading.
		The staircase print keeps the workbook's Notes line and Upgrades box, empty; the standard print has no heading."""
		blank = {"customer_notes": "\t\t\t", "upgrades_notes": "<p> </p>"}
		html = self.render(self.pack(**blank), "CAD Pack Staircase")
		self.assertIn('<td class="field-name">Notes</td><td></td>', html)
		self.assertIn("<tr><th>Upgrades / Non-standard / Notes</th></tr>\n\t\t<tr><td></td></tr>", html)
		html = self.render(self.pack(category="Other Product", **blank), "CAD Pack Standard")
		self.assertNotIn("Customer Notes", html)
		self.assertNotIn("Upgrades / Non-standard / Notes", html)

	def test_notes_print_on_the_job_form_and_the_chart(self):
		html = self.render(self.pack(), "CAD Pack Staircase")
		self.assertIn('<td class="field-name">Notes</td><td><div><p>Customer wording</p></div></td>', html)
		self.assertIn("<tr><td><div><p>Upgrade wording</p></div></td></tr>", html)

	def letter_head(self):
		"""A letter head the height of the site's own (700 x 66.5 image), with a footer, and the site's print setting
		"Repeat Header and Footer" ticked (dev copy, 23 Nov 2026)."""
		name = "FW Test Letter Head"
		if not frappe.db.exists("Letter Head", name):
			frappe.get_doc({
				"doctype": "Letter Head", "letter_head_name": name, "source": "HTML",
				"content": '<div style="height: 67px">LETTER-HEAD-TOP</div>',
				"footer_source": "HTML", "footer": "<div>LETTER-HEAD-FOOT</div>",
			}).insert()
		repeat = frappe.db.get_single_value("Print Settings", "repeat_header_footer")
		frappe.db.set_single_value("Print Settings", "repeat_header_footer", 1)
		self.addCleanup(frappe.db.set_single_value, "Print Settings", "repeat_header_footer", repeat)
		return name

	def test_the_letter_head_is_once_on_screen_and_on_every_pdf_page(self):
		"""Understanding and Action Points (19 Nov 2026): "with your letter head at the top as now"; the site repeats
		header and footer, as Frappe's standard print does. The dev copy's PDF had no letter head (23 Nov); then one per
		page looked stacked on screen (Kamran 24 Nov): the PDF tool takes the first and repeats it, so it is printed once."""
		import io

		from pypdf import PdfReader

		letter_head = self.letter_head()
		for print_format, category in (("CAD Pack Staircase", STAIRCASES), ("CAD Pack Standard", "Other Product")):
			pack = self.pack(category=category)
			html = frappe.get_print("CAD Pack", pack.name, print_format, letterhead=letter_head)
			# Where Frappe's PDF tool takes it from (the letter head's own HTML is saved normalised).
			self.assertEqual(len(re.findall(r'<div id="header-html" class="hidden-pdf"><div class="letter-head"><div [^>]*>LETTER-HEAD-TOP', html)), 1, print_format)
			self.assertEqual(html.count("LETTER-HEAD-TOP"), 1, print_format)
			self.assertEqual(html.count('id="footer-html" class="visible-pdf"'), 1, print_format)
			self.assertIn('<div class="letter-head-footer"><div>LETTER-HEAD-FOOT</div></div>', html)
			pages = [page.extract_text() for page in PdfReader(io.BytesIO(self.typical_pdf(print_format, category))).pages]
			self.assertGreater(len(pages), 0, print_format)
			for number, page in enumerate(pages, 1):
				self.assertIn("LETTER-HEAD-TOP", page, f"{print_format} page {number}")
				self.assertIn("LETTER-HEAD-FOOT", page, f"{print_format} page {number}")
			frappe.db.set_single_value("Print Settings", "repeat_header_footer", 0)
			html = frappe.get_print("CAD Pack", pack.name, print_format, letterhead=letter_head)
			self.assertEqual(html.count("LETTER-HEAD-TOP"), 1, print_format)
			self.assertNotIn('id="header-html"', html)
			frappe.db.set_single_value("Print Settings", "repeat_header_footer", 1)
			html = frappe.get_print("CAD Pack", pack.name, print_format, letterhead=letter_head, no_letterhead=1)
			self.assertNotIn("LETTER-HEAD", html)

	def typical_pdf(self, print_format="CAD Pack Staircase", category=STAIRCASES):
		"""The PDF of a pack shaped as the real WO-80020686 on the dev copy (23 Nov 2026): two runs, a mid landing with
		no position, notes, a special requirement and the letter head, measured with the site's own print stylesheets."""
		pack = self.pack(category=category, design="2x Runs with Mid Landing")
		pack.append("runs", {"handrail_balustrade": "Classic Spindle", "total_height_ftf_mm": 1525, "tread_going_mm": 250, "no_of_treads": 8, "tread_type": "Extended", "handrails": "Left"})
		pack.landings[0].update({"after_run": 0, "height_mm": 1525, "landing_stringer_design": "None", "alignment_to_landing": "Left", "post_bracing": 1})
		pack.save()
		html, inlined = inline_site_styles(frappe.get_print("CAD Pack", pack.name, print_format, letterhead=self.letter_head()))
		self.assertGreater(inlined, 0, "no print stylesheet was inlined: the PDF would measure unstyled HTML")  # B208
		return get_pdf(html, {"load-error-handling": "ignore", "load-media-error-handling": "ignore"})

	def test_a_typical_staircase_prints_on_three_pages_like_the_workbook(self):
		"""Workbook: one page per tab, Job Form, Specification Chart and Specification Layout (Jodie 19 Nov 2026).
		The real WO-80020686 on the dev copy ran to 4 pages (23 Nov)."""
		import io

		from pypdf import PdfReader

		pages = [page.extract_text() for page in PdfReader(io.BytesIO(self.typical_pdf())).pages]
		self.assertEqual(len(pages), 3, [p[:80] for p in pages])
		for page, title in zip(pages, ("Jobs Form", "Specification Chart", "Specification Layout"), strict=True):
			self.assertIn(title, page)
			self.assertIn("LETTER-HEAD-TOP", page)
			self.assertIn("LETTER-HEAD-FOOT", page)

	def test_no_text_runs_past_its_cell_on_either_print(self):
		"""The dev copy's PDF of WO-80020686 (24 Nov 2026): the Key column's "2 = Spindle, 3" and "Right Side, 3" ran past
		the cell and the page edge, so the 3 was cut off. The PDF tool wraps as if text were narrower than it prints."""
		for print_format, category in (("CAD Pack Staircase", STAIRCASES), ("CAD Pack Standard", "Other Product")):
			checked, borders, crossing = text_crossing_cell_borders(self.typical_pdf(print_format, category))
			self.assertGreater(checked, 500, print_format)  # B208: characters were read
			self.assertGreater(borders, 50, print_format)  # and cell borders were found to test them against
			self.assertEqual(crossing, [], print_format)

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
		self.assertIn(">Run 6<", html)
		self.assertIn(">Run 8<", html)  # the second chart has the workbook's four run columns too
		self.assertEqual(html.count('<table class="chart">'), 2)

	def test_user_text_is_escaped(self):
		pack = self.pack(design="<script>alert(1)</script>")
		self.assertNotIn("<script>alert(1)</script>", self.render(pack, "CAD Pack Staircase"))

	def test_no_class_clashes_with_the_sites_print_styles(self):
		"""On the real site, Bootstrap's .label drew every field name as a floating box. Oracle: a PDF from the copy."""
		clashing = {"label", "badge", "btn", "alert", "row", "col", "container", "table", "page-break"}
		checked = 0
		for pattern in ("templates/print/*.html", "fabrication_works/print_format/*/*.html"):
			for path in glob.glob(frappe.get_app_path("fabrication_works", pattern)):
				with open(path) as handle:
					for classes in re.findall(r'class="([^"{]*)"', handle.read()):
						checked += 1
						self.assertEqual(set(classes.split()) & clashing, set(), path)
		self.assertGreater(checked, 50, "no class attribute was read from the print templates")  # B208

	def test_print_produces_a_pdf(self):
		html = self.render(self.pack())
		# A test site's hostname does not resolve for the PDF tool, so assets are not fetched here.
		# The PDF with its real assets and letter head is checked on the cloud copy.
		html = re.sub(r"<link[^>]*>", "", html)
		pdf = get_pdf(html, {"load-error-handling": "ignore", "load-media-error-handling": "ignore"})
		self.assertTrue(pdf.startswith(b"%PDF"))
