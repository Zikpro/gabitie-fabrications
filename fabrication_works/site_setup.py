"""Site settings that must survive every deploy (Jodie 18 Nov 2026).

Frappe resets every Scheduled Job Type to its hook frequency on migrate and install, before the
after_migrate / after_sync hooks run, so a time set by hand in the Desk is lost at each deploy.
These run from those hooks and are safe to run any number of times.
"""
import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_field
from frappe.model.naming import make_autoname

# Quotation follow-ups and other daily alerts go out at 9:15, site time (replaces the site's removed
# "9:15 AM Quotation Follow-up Trigger", which re-ran the alerts and failed daily).
DAILY_ALERTS = "frappe.email.doctype.notification.notification.trigger_daily_alerts"
ALERTS_AT = "15 9 * * *"

# Tape Measure Equipment Issue is the site's own DocType and EN 1090 log: its numbering and records are
# never touched. New issues get a separate Issue No. from its own series.
TAPE = "Tape Measure Equipment Issue"
TAPE_FIELD = "issue_no"
TAPE_SERIES = "TAPE-.####"


def apply():
	daily_alerts_at_915()
	tape_issue_number_field()


def daily_alerts_at_915():
	name = frappe.db.get_value("Scheduled Job Type", {"method": DAILY_ALERTS})
	if not name:
		return
	job = frappe.get_doc("Scheduled Job Type", name)
	if job.frequency != "Cron" or job.cron_format != ALERTS_AT:
		job.frequency, job.cron_format = "Cron", ALERTS_AT
		job.save(ignore_permissions=True)


def tape_issue_number_field():
	if not frappe.db.exists("DocType", TAPE) or frappe.db.exists("Custom Field", {"dt": TAPE, "fieldname": TAPE_FIELD}):
		return
	fields = [f.fieldname for f in frappe.get_meta(TAPE).fields if f.fieldtype not in ("Tab Break",)]
	create_custom_field(TAPE, {
		"fieldname": TAPE_FIELD, "label": "Issue No.", "fieldtype": "Data", "read_only": 1, "no_copy": 1,
		"unique": 1, "in_list_view": 1, "in_standard_filter": 1, "search_index": 1,
		**({"insert_after": fields[0]} if fields else {}),
		"description": "Given on save from the TAPE- series. Issues saved before this field was added have none.",
	})


def set_tape_issue_no(doc, method=None):
	if doc.meta.has_field(TAPE_FIELD) and not doc.get(TAPE_FIELD):
		doc.set(TAPE_FIELD, make_autoname(TAPE_SERIES, doc=doc))
