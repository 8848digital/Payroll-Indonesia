"""Print helpers: a Salary Slip's lines grouped as a payslip shows them."""

import frappe
from frappe.utils import flt

from payroll_indonesia import components as roles

# (role, the label printed) in the order printed
EMPLOYEE_LINES = (
	(roles.KESEHATAN_EMPLOYEE, "BPJS Kesehatan"),
	(roles.JHT_EMPLOYEE, "Jaminan Hari Tua"),
	(roles.JP_EMPLOYEE, "Jaminan Pensiun"),
)
EMPLOYER_LINES = (
	(roles.KESEHATAN_EMPLOYER, "BPJS Kesehatan"),
	(roles.JHT_EMPLOYER, "Jaminan Hari Tua"),
	(roles.JP_EMPLOYER, "Jaminan Pensiun"),
	(roles.JKK_EMPLOYER, "Jaminan Kecelakaan Kerja"),
	(roles.JKM_EMPLOYER, "Jaminan Kematian"),
)


def pi_payslip(doc):
	"""{earnings, employee, tax, other, employer}: lists of {label, amount}; the BPJS and PPh 21 lines always (0 when
	not paid), the others as on the slip (statistical / out-of-total lines left out)."""
	by_component = {
		row.name: row.pi_role
		for row in frappe.get_all("Salary Component", filters={"pi_role": ["is", "set"]}, fields=["name", "pi_role"])
	}

	def amounts(table):
		out = {}
		for row in doc.get(table) or []:
			role = by_component.get(row.salary_component)
			if role:
				out[role] = out.get(role, 0) + flt(row.amount)
		return out

	deductions, employer = amounts("deductions"), amounts("employer_contributions")
	return frappe._dict(
		earnings=[
			{"label": row.salary_component, "amount": flt(row.amount)}
			for row in doc.earnings
			if not (row.statistical_component or row.do_not_include_in_total)
		],
		employee=[{"label": label, "amount": deductions.get(role, 0)} for role, label in EMPLOYEE_LINES],
		tax=[{"label": "PPh Pasal 21", "amount": deductions.get(roles.PPH21, 0)}],
		other=[
			{"label": row.salary_component, "amount": flt(row.amount)}
			for row in doc.deductions
			if row.salary_component not in by_component and not (row.statistical_component or row.do_not_include_in_total)
		],
		employer=[{"label": label, "amount": employer.get(role, 0)} for role, label in EMPLOYER_LINES],
	)


def pi_amount(value):
	"""1234567.5 -> "1.234.567,50" (the payslip's figures, no currency)."""
	text = f"{flt(value):,.2f}".replace(",", "\x00").replace(".", ",").replace("\x00", ".")
	return text
