"""The Employee's TER category (pi_ter_category): the one of its Tax Status in Payroll Indonesia Settings > PTKP
(PP 58/2023: A, B, C), shown under the Tax Status, worked out again on every save and as the status is picked
(public/js/employee.js). The salary slip reads the category from the same table (salary_slip.ptkp_row)."""

import frappe


@frappe.whitelist()
def ter_category_of(tax_status: str | None = None) -> str:
	if not tax_status:
		return ""
	row = next(
		(row for row in frappe.get_cached_doc("Payroll Indonesia Settings").ptkp_rates if row.tax_status == tax_status),
		None,
	)
	return (row.ter_category or "") if row else ""


def set_ter_category(doc, method=None):
	"""(validate)"""
	doc.pi_ter_category = ter_category_of(doc.get("tax_status"))


def set_all():
	for name, status in frappe.get_all("Employee", fields=["name", "tax_status"], as_list=True):
		category = ter_category_of(status)
		if frappe.db.get_value("Employee", name, "pi_ter_category") != category:
			frappe.db.set_value("Employee", name, "pi_ter_category", category, update_modified=False)
