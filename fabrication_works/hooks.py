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

after_install = "fabrication_works.setup.after_install"
before_tests = "fabrication_works.tests.helpers.before_tests"

doc_events = {
	"Sales Order": {"before_insert": "fabrication_works.events.sales_order.carry_from_quotation"},
	"Quotation": {"before_insert": "fabrication_works.events.quotation.apply_category_defaults"},
}

doctype_js = {"Quotation": "public/js/quotation.js", "Sales Order": "public/js/sales_order.js"}

# Only this app's own records. Roles and permissions are set from the front end, never here.
fixtures = [
	{"dt": "Custom Field", "filters": [["module", "=", "Fabrication Works"], ["dt", "in", ["Quotation", "Sales Order", "Company"]]]},
	{"dt": "Property Setter", "filters": [["module", "=", "Fabrication Works"]]},
]
