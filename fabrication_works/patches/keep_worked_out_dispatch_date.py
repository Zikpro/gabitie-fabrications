"""Keep the worked-out dispatch date on packs saved before it had its own field. Safe to run twice."""

import frappe


def execute():
	# Only where no override is ticked is the dispatch date the worked-out one; overridden packs work it out on untick.
	frappe.db.sql(
		"""update `tabCAD Pack` set worked_out_dispatch_date = dispatch_date
		where ifnull(override_dispatch_date, 0) = 0 and dispatch_date is not null and worked_out_dispatch_date is null"""
	)
