# Copyright (c) 2026, Zikpro Ltd and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class StringerDesign(Document):
	"""A list the site keeps itself, so a new option needs no development."""

	def autoname(self):
		self.stringer_design_name = (self.stringer_design_name or "").strip()
		self.name = self.stringer_design_name
