"""Fill the site's lists from what is already used, and mark which saved finishes ask for a colour. Safe to run twice."""

import frappe
from frappe.utils.fixtures import sync_fixtures

from fabrication_works.setup import seed_option_lists

WITH_FINISH = ("CAD Pack", "Quotation", "Sales Order")


def execute():
	# Fixtures sync after patches, so the Quotation and Sales Order flag fields are made here first.
	sync_fixtures("fabrication_works")
	seed_option_lists()
	needs_colour = frappe.get_all("Finish", filters={"needs_powdercoat_colour": 1}, pluck="name")
	for doctype in WITH_FINISH:
		if not needs_colour or not frappe.get_meta(doctype).has_field("finish_needs_colour"):
			continue
		# A shown-or-hidden flag copied from the list, not a business figure, so submitted documents get it too.
		frappe.db.sql(
			f"""update `tab{doctype}` set finish_needs_colour = 1
			where finish in %(names)s and ifnull(finish_needs_colour, 0) = 0""",
			{"names": tuple(needs_colour)},
		)
