app_name = "payroll_indonesia"
app_title = "Payroll Indonesia"
app_publisher = "Imogi Indonesia"
app_description = "Indonesian payroll: PPh 21 (TER) and BPJS for HRMS"
app_email = "imogi.indonesia@gmail.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "payroll_indonesia",
# 		"logo": "/assets/payroll_indonesia/logo.png",
# 		"title": "Payroll Indonesia",
# 		"route": "/payroll_indonesia",
# 		"has_permission": "payroll_indonesia.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/payroll_indonesia/css/payroll_indonesia.css"
# app_include_js = "/assets/payroll_indonesia/js/payroll_indonesia.js"

# include js, css files in header of web template
# web_include_css = "/assets/payroll_indonesia/css/payroll_indonesia.css"
# web_include_js = "/assets/payroll_indonesia/js/payroll_indonesia.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "payroll_indonesia/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# the Upah Minimum pickers and note (Minimum Wage, Branch, Employee); ?v=: a plain asset is not fingerprinted, so a
# browser kept the old one (its styles) after a change: raise it with each change of the file
app_include_js = ["/assets/payroll_indonesia/js/wage_region.js?v=20261119j"]

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "payroll_indonesia/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "payroll_indonesia.utils.jinja_methods",
# 	"filters": "payroll_indonesia.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "payroll_indonesia.install.before_install"
# after_install = "payroll_indonesia.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "payroll_indonesia.uninstall.before_uninstall"
# after_uninstall = "payroll_indonesia.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "payroll_indonesia.utils.before_app_install"
# after_app_install = "payroll_indonesia.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "payroll_indonesia.utils.before_app_uninstall"
# after_app_uninstall = "payroll_indonesia.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "payroll_indonesia.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "payroll_indonesia.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["payroll_indonesia.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"payroll_indonesia.tasks.all"
# 	],
# 	"daily": [
# 		"payroll_indonesia.tasks.daily"
# 	],
# 	"hourly": [
# 		"payroll_indonesia.tasks.hourly"
# 	],
# 	"weekly": [
# 		"payroll_indonesia.tasks.weekly"
# 	],
# 	"monthly": [
# 		"payroll_indonesia.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "payroll_indonesia.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "payroll_indonesia.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "payroll_indonesia.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "payroll_indonesia.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["payroll_indonesia.utils.before_request"]
# after_request = ["payroll_indonesia.utils.after_request"]

# Job Events
# ----------
# before_job = ["payroll_indonesia.utils.before_job"]
# after_job = ["payroll_indonesia.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"payroll_indonesia.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []


after_install = "payroll_indonesia.setup.install.after_install"
after_migrate = "payroll_indonesia.setup.install.after_migrate"

# BPJS and PPh 21 on the Salary Slip (salary_slip.py), where HRMS lets a country add its deductions
regional_overrides = {
	"Indonesia": {
		"hrms.payroll.doctype.salary_slip.salary_slip.apply_regional_deductions": "payroll_indonesia.salary_slip.apply_regional_deductions",
	},
}

# the payroll month by the company's cutoff (period.py)
override_whitelisted_methods = {
	"hrms.payroll.doctype.payroll_entry.payroll_entry.get_start_end_dates": "payroll_indonesia.period.get_start_end_dates",
}

doctype_js = {
	"Branch": "public/js/branch.js",
	"Payroll Entry": "public/js/payroll_entry.js",
	"Additional Salary": "public/js/additional_salary.js",
	"Employee": "public/js/employee.js",
}

doc_events = {
	# a new one's employees table split per employee (additional_salary.py)
	"Additional Salary": {
		"before_validate": "payroll_indonesia.additional_salary.split_employees",
		"after_insert": "payroll_indonesia.additional_salary.make_others",
	},
	# its TER category under the Tax Status (employee.py)
	"Employee": {
		"validate": "payroll_indonesia.employee.set_ter_category",
	},
	# a base under the upah minimum where the employee works: said (minimum_wage.py)
	"Salary Structure Assignment": {
		"validate": "payroll_indonesia.payroll_indonesia.doctype.minimum_wage.minimum_wage.warn_below_minimum",
	},
	"Salary Slip": {
		"before_validate": "payroll_indonesia.period.set_slip_period",
		"validate": "payroll_indonesia.salary_slip.note_totals",
	},
}

jinja = {
	"methods": [
		"payroll_indonesia.jinja.pi_payslip",
		"payroll_indonesia.jinja.pi_amount",
	],
}
