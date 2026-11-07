"""Re-land the site-dependent fields: the Specification tab moved before Connections."""

import frappe

from fabrication_works.setup import reconcile


def execute():
	reconcile()
	frappe.clear_cache(doctype="Sales Order")
