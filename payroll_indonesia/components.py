"""The salary components Payroll Indonesia works with, found by their role (Salary Component.pi_role), not their
name: the BPJS contributions and PPh 21 it works out."""

KESEHATAN_EMPLOYER = "BPJS Kesehatan Employer"
JKK_EMPLOYER = "BPJS JKK Employer"
JKM_EMPLOYER = "BPJS JKM Employer"
JHT_EMPLOYER = "BPJS JHT Employer"
JP_EMPLOYER = "BPJS JP Employer"
KESEHATAN_EMPLOYEE = "BPJS Kesehatan Employee"
JHT_EMPLOYEE = "BPJS JHT Employee"
JP_EMPLOYEE = "BPJS JP Employee"
PPH21 = "PPh 21"

EMPLOYER = (KESEHATAN_EMPLOYER, JKK_EMPLOYER, JKM_EMPLOYER, JHT_EMPLOYER, JP_EMPLOYER)
EMPLOYEE = (KESEHATAN_EMPLOYEE, JHT_EMPLOYEE, JP_EMPLOYEE)
# the employer's contributions that are part of the employee's gross income for PPh 21 (PMK 168/2023); JHT and JP
# are not
TAXABLE_EMPLOYER = (KESEHATAN_EMPLOYER, JKK_EMPLOYER, JKM_EMPLOYER)

ROLES = (*EMPLOYER, *EMPLOYEE, PPH21)


def component(name, abbr, type, role=None, bpjs_wage=0, taxable=1, payment_days=1, formula=None):
	return {
		"doctype": "Salary Component",
		"salary_component": name,
		"salary_component_abbr": abbr,
		"type": type,
		"pi_role": role,
		"pi_bpjs_wage": bpjs_wage,
		"is_tax_applicable": taxable if type == "Earning" else 0,
		"depends_on_payment_days": payment_days,
		"amount_based_on_formula": 1 if formula else 0,
		"formula": formula,
		"round_to_the_nearest_integer": 1,
		"remove_if_zero_valued": 1,
	}


# the starting set (inserted once, by name: edited / added ones are left alone). Tunjangan per employee: the
# Salary Structure Assignment's fields. The employer's BPJS: HRMS's Employer Contribution components (expense and
# liability account each, booked by the Payroll Entry in their own journal entry, out of the slip's totals).
DEFAULT_COMPONENTS = [
	component("Gaji Pokok", "GP", "Earning", bpjs_wage=1, formula="base"),
	component("Tunjangan Jabatan", "TJ", "Earning", bpjs_wage=1, formula="tunjangan_jabatan"),
	component("Tunjangan Transport", "TT", "Earning", formula="tunjangan_transport"),
	component("Tunjangan Makan", "TM", "Earning", formula="tunjangan_makan"),
	component("Lembur", "LBR", "Earning", payment_days=0),
	component("Insentif Penjualan", "INS", "Earning", payment_days=0),
	component("THR", "THR", "Earning", payment_days=0),
	component("Bonus", "BNS", "Earning", payment_days=0),
	component("BPJS Kesehatan Perusahaan", "BKS-P", "Employer Contribution", KESEHATAN_EMPLOYER, payment_days=0),
	component("BPJS JKK Perusahaan", "JKK-P", "Employer Contribution", JKK_EMPLOYER, payment_days=0),
	component("BPJS JKM Perusahaan", "JKM-P", "Employer Contribution", JKM_EMPLOYER, payment_days=0),
	component("BPJS JHT Perusahaan", "JHT-P", "Employer Contribution", JHT_EMPLOYER, payment_days=0),
	component("BPJS JP Perusahaan", "JP-P", "Employer Contribution", JP_EMPLOYER, payment_days=0),
	component("BPJS Kesehatan Karyawan", "BKS-K", "Deduction", KESEHATAN_EMPLOYEE, payment_days=0),
	component("BPJS JHT Karyawan", "JHT-K", "Deduction", JHT_EMPLOYEE, payment_days=0),
	component("BPJS JP Karyawan", "JP-K", "Deduction", JP_EMPLOYEE, payment_days=0),
	component("PPh 21", "PPH21", "Deduction", PPH21, payment_days=0),
]
