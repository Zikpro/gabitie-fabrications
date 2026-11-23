"""Figures on the prints. Kamran 14 Nov 2026: measurements show the thousands separator."""

import re

import frappe
from frappe.utils import escape_html, flt, fmt_money, formatdate

from fabrication_works.cad_codes import cad_code, cad_select  # noqa: F401 (jinja methods)

PLAIN_NUMBER = re.compile(r"^\s*-?\d+(?:\.\d+)?\s*$")


def cad_figure(value):
	"""A figure with the site's own number format and only the decimals it has (up to 3):
	2830 -> 2,830; 188.67 -> 188.67; 900.0 -> 900; 12345.678 -> 12,345.678. Wording is printed as typed."""
	if value in (None, ""):
		return ""
	if isinstance(value, str) and not PLAIN_NUMBER.match(value):
		return escape_html(value)
	number = flt(value, 3)
	text = f"{abs(number):.3f}".rstrip("0").rstrip(".")
	decimals = len(text.split(".")[1]) if "." in text else 0
	return fmt_money(number, precision=decimals)


CUSTOMER_SIGN_OFF = "Customer drawings + sign-off"
COLUMNS_PER_GROUP = 4  # the workbook's Specification Chart has Run 1 to Run 4


def chart_columns(doc):
	"""The Specification Chart's columns, as in the workbook: Run 1 to Run 4, each with the landing that follows that
	run in its column. A second landing after the same run, or one before the first run, has no column there, so
	it goes in a block of further landings under the chart. More than four runs continue in another chart."""
	runs = list(doc.get("runs") or [])
	following, unplaced, further = {}, [], []
	for landing in doc.get("landings") or []:
		after = int(landing.get("after_run") or 0)
		if 1 <= after <= len(runs) and after not in following:
			following[after] = landing
		elif after:
			further.append(landing)
		else:
			unplaced.append(landing)
	# No position: packs made before the position existed (14 Nov 2026) hold 0, and on the site's quotations a landing
	# comes before the first run once in 324 (dev copy, 23 Nov 2026). The workbook has no column before Run 1, so these
	# take the free run columns in row order, as on the workbook; only what is left over goes under the chart.
	free = [i for i in range(1, len(runs) + 1) if i not in following]
	for landing in unplaced:
		if free:
			following[free.pop(0)] = landing
		else:
			further.append(landing)
	further.sort(key=lambda landing: landing.idx or 0)
	columns = [{"number": i, "run": run, "landing": following.get(i)} for i, run in enumerate(runs, 1)]
	groups = [columns[i : i + COLUMNS_PER_GROUP] for i in range(0, len(columns), COLUMNS_PER_GROUP)] or [[]]
	for group in groups:
		start = group[0]["number"] if group else 1
		while len(group) < COLUMNS_PER_GROUP:
			group.append({"number": start + len(group), "run": None, "landing": None})
	return {"groups": groups, "further": further}


def drawings_confirmed(doc):
	"""The Job Form's "Drawings Confirmed": what staff typed, else whether a confirmation is needed and the latest one's
	status and signing date, from the Drawing Confirmations of this works order."""
	if (doc.get("drawings_confirmed") or "").strip():
		return escape_html(doc.drawings_confirmed)
	requirement = doc.get("drawing_requirement")
	if requirement and requirement != CUSTOMER_SIGN_OFF:
		return escape_html(f"Not needed ({requirement})")
	if not doc.get("works_order_no"):
		return ""
	latest = frappe.get_all(
		"Drawing Confirmation",
		filters={"works_order_no": doc.works_order_no, "docstatus": ["<", 2]},
		fields=["name", "status", "date_signed"],
		order_by="creation desc",
		limit=1,
	)
	if not latest:
		return "Not yet sent"
	latest = latest[0]
	signed = f", signed {formatdate(latest.date_signed)}" if latest.date_signed else ""
	return escape_html(f"{latest.status}{signed} ({latest.name})")
