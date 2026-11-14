"""Figures on the prints. Kamran 14 Nov 2026: measurements show the thousands separator."""

import re

from frappe.utils import escape_html, flt, fmt_money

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
