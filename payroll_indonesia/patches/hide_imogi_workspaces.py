"""Hide the HRIS Imogi and Imogi Finance module workspaces from regular users."""

import frappe

WORKSPACES_TO_HIDE = [
	"HRIS Imogi",
	"Company List",
	"FINANCE IMOGI",
	"Accounting & Reporting",
	"Asset Management",
	"Budget Control",
	"Finance Operations",
	"Tax & Compliance",
	"Treasury & Payments",
]


def execute():
	for workspace in WORKSPACES_TO_HIDE:
		if frappe.db.exists("Workspace", workspace):
			frappe.db.set_value("Workspace", workspace, "is_hidden", 1, update_modified=False)
	frappe.clear_cache(doctype="Workspace")
