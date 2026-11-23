# Copyright (c) 2026, Zikpro Ltd and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from fabrication_works.cad_codes import set_display_name


class StringerDesign(Document):
	"""A list the site keeps itself, so a new option needs no development."""

	def autoname(self):
		self.stringer_design_name = (self.stringer_design_name or "").strip()
		self.name = self.stringer_design_name

	def validate(self):
		set_display_name(self, "stringer_design_name")
