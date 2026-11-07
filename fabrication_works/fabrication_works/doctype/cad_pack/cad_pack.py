# Copyright (c) 2026, Zikpro Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, getdate, nowdate

from fabrication_works.api import existing_live_pack
from fabrication_works.dates import dispatch_day, workday

STATUS = {0: "Draft", 1: "Submitted", 2: "Cancelled"}


class CADPack(Document):
	def before_insert(self):
		self.issue_date = None
		if self.amended_from:
			previous = frappe.db.get_value(
				"CAD Pack", self.amended_from, ["works_order_no", "version_no"], as_dict=True
			)
			self.works_order_no = previous.works_order_no
			self.version_no = cint(previous.version_no) + 1
		else:
			self.version_no = 0

	def validate(self):
		# Decided here, not by whatever a form, import or API call sent: planning matches jobs on it.
		if not self.amended_from:
			self.works_order_no = self.name
		self.status = STATUS[self.docstatus]
		self.one_live_pack_per_order()
		self.total_runs = len(self.get("runs") or [])
		self.total_landings = len(self.get("landings") or [])
		self.set_dates()

	def one_live_pack_per_order(self):
		if not self.sales_order:
			return
		other = existing_live_pack(self.sales_order, ignore=self.name)
		if other:
			frappe.throw(
				_("Sales Order {0} already has CAD Pack {1}. Open and revise that one.").format(self.sales_order, other)
			)

	def before_submit(self):
		self.issue_date = nowdate()
		self.status = STATUS[1]

	def before_cancel(self):
		self.status = STATUS[2]
		# A Change Order stays on record and approves a revision of this pack, so it must not block the cancel.
		self.ignore_linked_doctypes = ("Construction Change Order",)

	def set_dates(self):
		fabrication_days = cint(self.fabrication_working_days)
		finishing_days = cint(self.finishing_working_days)
		for label, days in ((_("Fabrication Working Days"), fabrication_days), (_("Finishing Working Days"), finishing_days)):
			if days < 0:
				frappe.throw(_("{0} cannot be negative. You entered {1}.").format(label, days))
		# An empty number field is stored as 0, and no job has zero fabrication days, so 0 means not entered.
		if not self.order_date or not fabrication_days:
			self.fabrication_completion_date = self.finishing_completion_date = self.worked_out_dispatch_date = None
			if not self.override_dispatch_date:
				self.dispatch_date = None
			return

		if self.date_inputs_unchanged():
			# An old job's Order Date can be before the current Holiday List, so unticking uses the kept date.
			if not self.override_dispatch_date and self.worked_out_dispatch_date:
				self.dispatch_date = self.worked_out_dispatch_date
			return

		holidays, first_covered, last_covered = self.holiday_dates()
		start = getdate(self.order_date)
		if start < first_covered:
			frappe.throw(
				_(
					"The Order Date {0} is before {1}, the first date on the default Holiday List of company {2}, so the dates cannot be worked out reliably. Check the Order Date or the company default."
				).format(frappe.format(start, "Date"), frappe.format(first_covered, "Date"), self.company)
			)
		fabrication = workday(start, fabrication_days, holidays)
		finishing = workday(fabrication, finishing_days, holidays)
		dispatch = dispatch_day(finishing, holidays)
		if dispatch > last_covered:
			frappe.throw(
				_(
					"The dispatch date falls after {0}, the last date on the default Holiday List of company {1}, so it cannot be worked out reliably. Add the next year's Holiday List and set it as the company default."
				).format(frappe.format(last_covered, "Date"), self.company)
			)
		self.fabrication_completion_date = fabrication
		self.finishing_completion_date = finishing
		self.worked_out_dispatch_date = dispatch
		if not self.override_dispatch_date:
			self.dispatch_date = dispatch

	def holiday_dates(self):
		if not self.company:
			frappe.throw(_("Choose a Company so the dates can use its Holiday List."))
		holiday_list = frappe.db.get_value("Company", self.company, "default_holiday_list")
		if not holiday_list:
			frappe.throw(
				_("Company {0} has no default Holiday List, which the dates need. Set one on the Company.").format(self.company)
			)
		first_covered, last_covered = frappe.db.get_value("Holiday List", holiday_list, ["from_date", "to_date"])
		rows = frappe.get_all("Holiday", filters={"parent": holiday_list}, pluck="holiday_date")
		return {getdate(row) for row in rows}, getdate(first_covered), getdate(last_covered)

	def date_inputs_unchanged(self):
		"""A revision of an old job keeps its dates, even after the Holiday List has moved on."""
		if not self.fabrication_completion_date:
			return False
		previous = self.get_doc_before_save()
		if not previous and self.amended_from:
			previous = frappe.get_doc("CAD Pack", self.amended_from)
		if not previous:
			return False
		# Packs saved before the worked-out date was kept have none, so unticking works it out again.
		if previous.override_dispatch_date and not self.override_dispatch_date and not self.worked_out_dispatch_date:
			return False
		return (
			getdate(previous.order_date) == getdate(self.order_date)
			and cint(previous.fabrication_working_days) == cint(self.fabrication_working_days)
			and cint(previous.finishing_working_days) == cint(self.finishing_working_days)
			and previous.company == self.company
		)
