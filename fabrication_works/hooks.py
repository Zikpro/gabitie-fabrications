app_name = "fabrication_works"
app_title = "Fabrication Works"
app_publisher = "Zikpro Ltd"
app_description = "Works documents for fabrication jobs"
app_email = "info@zikpro.com"
app_license = "GPL-3.0"
required_apps = ["erpnext"]

website_route_rules = [
	{"from_route": "/drawing-confirmation/<name>", "to_route": "drawing_confirmation"},
	{"from_route": "/change-order/<name>", "to_route": "change_order"},
	# Page files use underscores, so the hyphenated address needs its own rule.
	{"from_route": "/drawing-confirmations", "to_route": "drawing_confirmations"},
]

# An emailed sign-in link always lands on /me, so the customer's documents are in that menu. No role: the page checks.
standard_portal_menu_items = [
	{"title": "Drawing Confirmations", "route": "/drawing-confirmations", "reference_doctype": "Drawing Confirmation"}
]

after_install = "fabrication_works.setup.after_install"
before_tests = "fabrication_works.tests.helpers.before_tests"
# Settings that a deploy would otherwise reset (Jodie 18 Nov): daily alerts at 9:15, TAPE- Issue No.
after_migrate = ["fabrication_works.site_setup.apply"]
after_sync = ["fabrication_works.site_setup.apply"]

doc_events = {
	"Sales Order": {"before_insert": "fabrication_works.events.sales_order.carry_from_quotation"},
	"Tape Measure Equipment Issue": {"before_insert": "fabrication_works.site_setup.set_tape_issue_no"},
	"Quotation": {
		"before_insert": "fabrication_works.events.quotation.apply_category_defaults",
		"validate": "fabrication_works.dimensions.check_rows",
	},
}

doctype_js = {"Quotation": "public/js/quotation.js", "Sales Order": "public/js/sales_order.js"}

# Only this app's own records. Roles and permissions are set from the front end, never here.
fixtures = [
	{"dt": "Custom Field", "filters": [["module", "=", "Fabrication Works"], ["dt", "in", ["Quotation", "Sales Order", "Company"]]]},
	{"dt": "Property Setter", "filters": [["module", "=", "Fabrication Works"]]},
]

# Figures on the prints with the site's separators (Kamran 14 Nov 2026).
jinja = {
	"methods": [
		"fabrication_works.prints.cad_figure",
		"fabrication_works.prints.cad_code",
		"fabrication_works.prints.cad_select",
		"fabrication_works.prints.chart_columns",
		"fabrication_works.prints.drawings_confirmed",
	]
}

# The sign-in page keeps only email and password (JV-5). Sign up is switched off in Website Settings.
update_website_context = ["fabrication_works.portal.hide_frappe_cloud_login"]

# CAD Pack, confirmations and change orders in the Sales Order Connections (Jodie 14 Nov 2026).
override_doctype_dashboards = {
	"Sales Order": "fabrication_works.events.sales_order.dashboard",
	"Quotation": "fabrication_works.events.sales_order.quotation_dashboard",
	"Customer": "fabrication_works.events.sales_order.customer_dashboard",
}
