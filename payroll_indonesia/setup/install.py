import json
import os

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from payroll_indonesia.components import DEFAULT_COMPONENTS, ROLES

DEFAULTS = os.path.join(os.path.dirname(__file__), "defaults.json")

TAX_STATUS = "\nTK/0\nTK/1\nTK/2\nTK/3\nK/0\nK/1\nK/2\nK/3\nHB/0\nHB/1\nHB/2\nHB/3"

# the employee's own PPh 21 / BPJS terms, on the Salary tab under Bank Details
CUSTOM_FIELDS = {
	"Employee": [
		{"fieldname": "pi_tax_bpjs_section", "fieldtype": "Section Break", "label": "PPh 21 and BPJS", "insert_after": "iban"},
		{"fieldname": "tax_status", "fieldtype": "Select", "label": "Tax Status (PTKP)", "options": TAX_STATUS,
			"insert_after": "pi_tax_bpjs_section", "description": ""},
		{"fieldname": "bpjs_kesehatan_exempt", "fieldtype": "Check", "label": "BPJS Kesehatan Exempt", "insert_after": "tax_status"},
		{"fieldname": "bpjs_jht_exempt", "fieldtype": "Check", "label": "BPJS JHT Exempt", "insert_after": "bpjs_kesehatan_exempt"},
		{"fieldname": "bpjs_jp_exempt", "fieldtype": "Check", "label": "BPJS JP Exempt", "insert_after": "bpjs_jht_exempt"},
		{"fieldname": "pi_bpjs_column", "fieldtype": "Column Break", "insert_after": "bpjs_jp_exempt"},
		{"fieldname": "jkk_risk_class", "fieldtype": "Link", "label": "JKK Risk Class", "options": "JKK Risk Class",
			"insert_after": "pi_bpjs_column", "default": "Sangat Rendah", "description": ""},
		# (beside BPJS Kesehatan Exempt)
		{"fieldname": "pph21_exempt", "fieldtype": "Check", "label": "PPh 21 Exempt", "insert_after": "jkk_risk_class"},
	],
	"Salary Component": [
		{"fieldname": "pi_role", "fieldtype": "Select", "label": "Payroll Indonesia Role", "options": "\n" + "\n".join(ROLES),
			"insert_after": "type", "description": "Worked out by Payroll Indonesia (BPJS, PPh 21) instead of a formula"},
		{"fieldname": "pi_bpjs_wage", "fieldtype": "Check", "label": "Part of BPJS Wage", "insert_after": "pi_role",
			"description": "Gaji pokok and fixed allowances: the wage BPJS contributions are worked out on"},
	],
	# how BPJS and PPh 21 were worked out (salary_slip.py); pi_pension / pi_pph21: read back by December's
	"Salary Slip": [
		{"fieldname": "pi_tab", "fieldtype": "Tab Break", "label": "PPh 21 & BPJS", "insert_after": "leave_details"},
		{"fieldname": "pi_bpjs_section", "fieldtype": "Section Break", "label": "BPJS", "insert_after": "pi_tab"},
		{"fieldname": "pi_bpjs_wage", "fieldtype": "Currency", "label": "BPJS Wage", "options": "currency", "read_only": 1, "no_copy": 1, "insert_after": "pi_bpjs_section"},
		{"fieldname": "pi_bpjs_column", "fieldtype": "Column Break", "insert_after": "pi_bpjs_wage"},
		{"fieldname": "pi_jkk_risk_class", "fieldtype": "Data", "label": "JKK Risk Class", "read_only": 1, "no_copy": 1, "insert_after": "pi_bpjs_column"},
		{"fieldname": "pi_jkk_rate", "fieldtype": "Float", "label": "JKK Rate (%)", "precision": "2", "read_only": 1, "no_copy": 1, "insert_after": "pi_jkk_risk_class"},
		{"fieldname": "pi_pph21_section", "fieldtype": "Section Break", "label": "PPh 21", "insert_after": "pi_jkk_rate"},
		{"fieldname": "pi_pph21_method", "fieldtype": "Data", "label": "Method", "read_only": 1, "no_copy": 1, "insert_after": "pi_pph21_section"},
		{"fieldname": "pi_tax_status", "fieldtype": "Data", "label": "Tax Status (PTKP)", "read_only": 1, "no_copy": 1, "insert_after": "pi_pph21_method"},
		{"fieldname": "pi_ter_category", "fieldtype": "Data", "label": "TER Category", "read_only": 1, "no_copy": 1, "insert_after": "pi_tax_status"},
		{"fieldname": "pi_pph21_column", "fieldtype": "Column Break", "insert_after": "pi_ter_category"},
		{"fieldname": "pi_bruto", "fieldtype": "Currency", "label": "Gross Income (Bruto)", "options": "currency", "read_only": 1, "no_copy": 1, "insert_after": "pi_pph21_column"},
		{"fieldname": "pi_ter_rate", "fieldtype": "Float", "label": "TER Rate (%)", "precision": "2", "read_only": 1, "no_copy": 1, "insert_after": "pi_bruto",
			"depends_on": "eval:doc.pi_pph21_method=='TER'"},
		{"fieldname": "pi_pension", "fieldtype": "Currency", "label": "Employee JHT + JP", "options": "currency", "read_only": 1, "no_copy": 1, "hidden": 1, "insert_after": "pi_ter_rate"},
		{"fieldname": "pi_pph21", "fieldtype": "Currency", "label": "PPh 21 Withheld", "options": "currency", "read_only": 1, "no_copy": 1, "hidden": 1, "insert_after": "pi_pension"},
		{"fieldname": "pi_annual_section", "fieldtype": "Section Break", "label": "Annual Calculation", "insert_after": "pi_pph21",
			"depends_on": "eval:doc.pi_pph21_method=='Annual'"},
		{"fieldname": "pi_months", "fieldtype": "Int", "label": "Months Worked", "read_only": 1, "no_copy": 1, "insert_after": "pi_annual_section"},
		{"fieldname": "pi_annual_bruto", "fieldtype": "Currency", "label": "Gross Income (Year)", "options": "currency", "read_only": 1, "no_copy": 1, "insert_after": "pi_months"},
		{"fieldname": "pi_biaya_jabatan", "fieldtype": "Currency", "label": "Biaya Jabatan", "options": "currency", "read_only": 1, "no_copy": 1, "insert_after": "pi_annual_bruto"},
		{"fieldname": "pi_annual_pension", "fieldtype": "Currency", "label": "Employee JHT + JP (Year)", "options": "currency", "read_only": 1, "no_copy": 1, "insert_after": "pi_biaya_jabatan"},
		{"fieldname": "pi_netto", "fieldtype": "Currency", "label": "Net Income (Netto)", "options": "currency", "read_only": 1, "no_copy": 1, "insert_after": "pi_annual_pension"},
		{"fieldname": "pi_annual_column", "fieldtype": "Column Break", "insert_after": "pi_netto"},
		{"fieldname": "pi_ptkp", "fieldtype": "Currency", "label": "PTKP", "options": "currency", "read_only": 1, "no_copy": 1, "insert_after": "pi_annual_column"},
		{"fieldname": "pi_pkp", "fieldtype": "Currency", "label": "Taxable Income (PKP)", "options": "currency", "read_only": 1, "no_copy": 1, "insert_after": "pi_ptkp"},
		{"fieldname": "pi_annual_pph21", "fieldtype": "Currency", "label": "PPh 21 for the Year", "options": "currency", "read_only": 1, "no_copy": 1, "insert_after": "pi_pkp"},
		{"fieldname": "pi_pph21_paid", "fieldtype": "Currency", "label": "PPh 21 Withheld Earlier", "options": "currency", "read_only": 1, "no_copy": 1, "insert_after": "pi_annual_pph21"},
	],
	# the employee's own allowances, read by the components' formulas (tunjangan_jabatan, ...)
	"Salary Structure Assignment": [
		{"fieldname": "pi_allowances_section", "fieldtype": "Section Break", "label": "Allowances", "insert_after": "variable"},
		{"fieldname": "tunjangan_jabatan", "fieldtype": "Currency", "label": "Tunjangan Jabatan", "options": "currency",
			"insert_after": "pi_allowances_section"},
		{"fieldname": "pi_allowances_column", "fieldtype": "Column Break", "insert_after": "tunjangan_jabatan"},
		{"fieldname": "tunjangan_transport", "fieldtype": "Currency", "label": "Tunjangan Transport", "options": "currency",
			"insert_after": "pi_allowances_column"},
		{"fieldname": "tunjangan_makan", "fieldtype": "Currency", "label": "Tunjangan Makan", "options": "currency",
			"insert_after": "tunjangan_transport"},
	],
}


def after_install():
	after_migrate()


def after_migrate():
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)
	seed_defaults()


def seed_defaults():
	"""Inserts the starting rates and components once; what is there (edited by the user) is left as it is."""
	defaults = json.load(open(DEFAULTS))
	for row in DEFAULT_COMPONENTS:
		if not frappe.db.exists("Salary Component", row["salary_component"]):
			frappe.get_doc(row).insert(ignore_permissions=True)
	for row in defaults["jkk_risk_classes"]:
		if not frappe.db.exists("JKK Risk Class", row["risk_class_name"]):
			frappe.get_doc({"doctype": "JKK Risk Class", **row}).insert(ignore_permissions=True)

	settings = frappe.get_single("Payroll Indonesia Settings")
	changed = False
	# (a single never saved has no values yet, not even the fields' defaults)
	for df in settings.meta.fields:
		if df.default and settings.get(df.fieldname) in (None, ""):
			settings.set(df.fieldname, df.default)
			changed = True
	for table, key in (("ptkp_rates", "ptkp"), ("ter_rates", "ter_rates"), ("progressive_rates", "progressive_rates")):
		if not settings.get(table):
			for row in defaults[key]:
				settings.append(table, row)
			changed = True
	if changed:
		settings.flags.ignore_permissions = True
		settings.save()
