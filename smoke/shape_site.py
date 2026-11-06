"""Prepare a local site to look like the customer's before this app is installed. Usage: shape_site.py <site>"""

import sys

import frappe


def main():
	frappe.init(site=sys.argv[1])
	frappe.connect()
	from fabrication_works.tests.site_shape import apply_before_install

	apply_before_install()
	frappe.destroy()


main()
