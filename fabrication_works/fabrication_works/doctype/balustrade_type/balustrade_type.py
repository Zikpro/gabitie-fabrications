# Copyright (c) 2026, Zikpro Ltd and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class BalustradeType(Document):
	"""A list the site keeps itself, so a new option needs no development."""

	def autoname(self):
		self.balustrade_type_name = (self.balustrade_type_name or "").strip()
		self.name = self.balustrade_type_name
