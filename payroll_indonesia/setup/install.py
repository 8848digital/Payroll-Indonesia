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
		# (each with its plain explanation behind an info icon: INFO_ICONS)
		{"fieldname": "bpjs_kesehatan_exempt", "fieldtype": "Check", "label": "BPJS Kesehatan Exempt", "insert_after": "pi_tax_bpjs_section",
			"description": "Aktifkan kalau karyawan ini tidak ikut BPJS Kesehatan lewat perusahaan (misalnya sudah ditanggung di tempat lain). "
			"Potongan karyawan (1%) dan iuran perusahaan (4%) BPJS Kesehatan tidak dihitung di slip gajinya."},
		{"fieldname": "bpjs_jht_exempt", "fieldtype": "Check", "label": "BPJS JHT Exempt", "insert_after": "bpjs_kesehatan_exempt",
			"description": "Aktifkan kalau karyawan ini tidak ikut Jaminan Hari Tua (JHT). "
			"Potongan karyawan (2%) dan iuran perusahaan (3,7%) JHT tidak dihitung di slip gajinya."},
		{"fieldname": "bpjs_jp_exempt", "fieldtype": "Check", "label": "BPJS JP Exempt", "insert_after": "bpjs_jht_exempt",
			"description": "Aktifkan kalau karyawan ini tidak ikut Jaminan Pensiun (JP), misalnya sudah melewati usia pensiun. "
			"Potongan karyawan (1%) dan iuran perusahaan (2%) JP tidak dihitung di slip gajinya."},
		# (user, 2026-11-10: PPh 21 Exempt with the other exemptions, under BPJS JP Exempt)
		{"fieldname": "pph21_exempt", "fieldtype": "Check", "label": "PPh 21 Exempt", "insert_after": "bpjs_jp_exempt",
			"description": "Aktifkan kalau gaji karyawan ini tidak dipotong PPh 21 (misalnya dibebaskan dari pajak). "
			"PPh 21 di slip gajinya jadi 0, dan Tax Status (PTKP) tidak wajib diisi."},
		{"fieldname": "pi_bpjs_column", "fieldtype": "Column Break", "insert_after": "pph21_exempt"},
		# (user, 2026-11-10: Tax Status, its TER category under it, then JKK Risk Class)
		{"fieldname": "tax_status", "fieldtype": "Select", "label": "Tax Status (PTKP)", "options": TAX_STATUS,
			"insert_after": "pi_bpjs_column", "description": ""},
		# the TER category of the Tax Status (Payroll Indonesia Settings > PTKP), set by employee.py: shown, never typed
		{"fieldname": "pi_ter_category", "fieldtype": "Data", "label": "Kategori TER", "read_only": 1, "no_copy": 1,
			"insert_after": "tax_status"},
		{"fieldname": "jkk_risk_class", "fieldtype": "Link", "label": "JKK Risk Class", "options": "JKK Risk Class",
			"insert_after": "pi_ter_category", "default": "Sangat Rendah",
			"description": "Tingkat risiko pekerjaan karyawan untuk iuran Jaminan Kecelakaan Kerja (JKK), dibayar penuh oleh perusahaan. "
			"Makin berisiko pekerjaannya, makin besar iurannya: Sangat Rendah 0,24% sampai Sangat Tinggi 1,74% dari upah."},
		# where the employee's upah minimum (UMP / UMK) is taken from, when not their Branch's (minimum_wage.py)
		{"fieldname": "pi_wage_section", "fieldtype": "Section Break", "label": "Upah Minimum", "insert_after": "jkk_risk_class"},
		{"fieldname": "pi_wage_province", "fieldtype": "Autocomplete", "label": "Provinsi Tempat Kerja", "insert_after": "pi_wage_section",
			"description": "Kosongkan kalau karyawan bekerja di lokasi Branch-nya: upah minimum ikut Branch. Isi kalau tempat kerjanya berbeda."},
		{"fieldname": "pi_wage_city", "fieldtype": "Autocomplete", "label": "Kabupaten/Kota Tempat Kerja", "insert_after": "pi_wage_province",
			"description": "Isi kalau kabupaten/kota itu punya UMK sendiri. Kosong: dipakai UMP provinsinya."},
		{"fieldname": "pi_wage_column", "fieldtype": "Column Break", "insert_after": "pi_wage_city"},
		{"fieldname": "pi_wage_note", "fieldtype": "HTML", "label": "Upah Minimum Berlaku", "insert_after": "pi_wage_column"},
	],
	# the place of a branch's upah minimum (UMP of the province, UMK of the regency / city), its employees' by default;
	# no note of the amount on the Branch (user 2026-11-19: not needed there)
	"Branch": [
		# (on the Details tab, after its accounts; where there is no such field, at the end)
		{"fieldname": "pi_wage_section", "fieldtype": "Section Break", "label": "Upah Minimum", "insert_after": "warehouse"},
		{"fieldname": "pi_wage_province", "fieldtype": "Autocomplete", "label": "Provinsi", "insert_after": "pi_wage_section",
			"description": "Provinsi lokasi Branch: dipakai UMP-nya untuk karyawan Branch ini."},
		{"fieldname": "pi_wage_city", "fieldtype": "Autocomplete", "label": "Kabupaten/Kota", "insert_after": "pi_wage_province",
			"description": "Kabupaten/kota lokasi Branch: dipakai UMK-nya kalau sudah dicatat, kalau belum dipakai UMP provinsinya."},
	],
	# a new one's employees and amounts in a table, split per employee on save (additional_salary.py)
	"Additional Salary": [
		{"fieldname": "pi_employees_section", "fieldtype": "Section Break", "label": "Employees", "insert_after": "overwrite_salary_structure_amount",
			"depends_on": "eval:doc.__islocal"},
		{"fieldname": "pi_employees", "fieldtype": "Table", "label": "Employees", "options": "Additional Salary Employee",
			"insert_after": "pi_employees_section", "no_copy": 1},
		{"fieldname": "pi_batch", "fieldtype": "Data", "label": "Batch", "read_only": 1, "no_copy": 1, "hidden": 1,
			"insert_after": "ref_docname"},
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
		# the upah minimum the BPJS wage was raised to, when under it (salary_slip.py, Settings > BPJS from Upah Minimum)
		{"fieldname": "pi_minimum_wage", "fieldtype": "Currency", "label": "Upah Minimum", "options": "currency", "read_only": 1, "no_copy": 1,
			"insert_after": "pi_bpjs_wage", "depends_on": "eval:doc.pi_minimum_wage"},
		{"fieldname": "pi_minimum_wage_ref", "fieldtype": "Data", "label": "Upah Minimum Ref", "read_only": 1, "no_copy": 1,
			"insert_after": "pi_minimum_wage", "depends_on": "eval:doc.pi_minimum_wage"},
		{"fieldname": "pi_bpjs_base", "fieldtype": "Currency", "label": "BPJS Base", "options": "currency", "read_only": 1, "no_copy": 1,
			"insert_after": "pi_minimum_wage_ref", "depends_on": "eval:doc.pi_minimum_wage"},
		{"fieldname": "pi_bpjs_column", "fieldtype": "Column Break", "insert_after": "pi_bpjs_base"},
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


# the fields whose description shows behind an info icon by the label, not under the field: Employee's (user,
# 2026-11-10) and Salary Component's switches (user, 2026-11-16: their long descriptions under each switch made
# the form ragged)
INFO_ICONS = {
	"Employee": ["bpjs_kesehatan_exempt", "bpjs_jht_exempt", "bpjs_jp_exempt", "pph21_exempt", "jkk_risk_class"],
	"Salary Component": [
		"pi_bpjs_wage",
		"variable_based_on_taxable_salary",
		"is_income_tax_component",
		"exempted_from_income_tax",
		"statistical_component",
		"accrual_component",
		"do_not_include_in_accounts",
		"remove_if_zero_valued",
		"arrear_component",
	],
}


def show_info_icons():
	"""(Custom Field has no show_description_on_click: a property setter on each)"""
	from frappe.custom.doctype.property_setter.property_setter import make_property_setter

	for doctype, fieldnames in INFO_ICONS.items():
		for fieldname in fieldnames:
			if frappe.db.get_value(
				"Property Setter",
				{"doc_type": doctype, "field_name": fieldname, "property": "show_description_on_click", "value": "1"},
			):
				continue
			make_property_setter(
				doctype, fieldname, "show_description_on_click", 1, "Check", validate_fields_for_doctype=False
			)


def after_migrate():
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)
	show_info_icons()
	switch_on_new_settings()
	# (the TER category of employees saved before the field, or whose status's category changed in the settings)
	from payroll_indonesia.employee import set_all

	set_all()
	seed_defaults()


# Settings checks on by default, set once when the field is new (a check reads 0, not empty, so seed_defaults
# leaves it); what the user sets afterwards is kept
NEW_SETTINGS_ON = ["bpjs_minimum_wage_floor"]


def switch_on_new_settings():
	for fieldname in NEW_SETTINGS_ON:
		if not frappe.db.sql(
			"select 1 from `tabSingles` where doctype = 'Payroll Indonesia Settings' and field = %s", fieldname
		):
			frappe.db.set_single_value("Payroll Indonesia Settings", fieldname, 1)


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
