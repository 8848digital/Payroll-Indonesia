"""BPJS and PPh 21 on the Salary Slip, worked out where HRMS lets a country add its own deductions
(regional_overrides: SalarySlip.apply_regional_deductions, run by calculate_net_pay after the earnings and the
structure's deductions and before the totals).

BPJS: on the BPJS wage (the earnings marked Part of BPJS Wage; not under the upah minimum where the employee
works, Minimum Wage), Kesehatan and JP up to their wage caps, JKK at the
employee's JKK Risk Class; an exempted programme (Employee) is left out on both sides.

PPh 21 (PP 58/2023, PMK 168/2023): January to November the monthly TER rate of the employee's category on the
month's gross income (taxable earnings + the employer's Kesehatan, JKK and JKM). December, or the month the
employee leaves, the year's tax at the progressive rates on the year's actual gross income, less what January to
November withheld (it can be negative: a refund)."""

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate

from payroll_indonesia import components as roles


def apply_regional_deductions(slip):
	if frappe.get_cached_value("Company", slip.company, "country") != "Indonesia" or not slip.employee:
		return

	settings = frappe.get_cached_doc("Payroll Indonesia Settings")
	employee = frappe.get_cached_doc("Employee", slip.employee)
	by_role = role_components()

	bpjs = work_out_bpjs(slip, settings, employee)
	for role, amount in bpjs.items():
		table = "employer_contributions" if role in roles.EMPLOYER else "deductions"
		set_row(slip, table, by_role.get(role), role, amount)

	set_row(slip, "deductions", by_role.get(roles.PPH21), roles.PPH21, work_out_pph21(slip, settings, employee, bpjs))


def role_components():
	return {
		row.pi_role: row.name
		for row in frappe.get_all(
			"Salary Component", filters={"pi_role": ["is", "set"], "disabled": 0}, fields=["name", "pi_role"], order_by="creation"
		)
	}


def set_row(slip, table, component, role, amount):
	"""The component's row in the table at the amount (added, updated, or taken out when 0)."""
	row = next((row for row in slip.get(table) if row.salary_component == component), None) if component else None
	if not amount:
		if row:
			slip.remove(row)
		return
	if not component:
		frappe.throw(
			_("No Salary Component has the Payroll Indonesia Role {0}.").format(frappe.bold(role)), title=_("Missing Component")
		)
	if not row:
		abbr = frappe.get_cached_value("Salary Component", component, "salary_component_abbr")
		row = slip.append(table, {"salary_component": component, "abbr": abbr})
	row.amount = row.default_amount = amount
	row.depends_on_payment_days = 0


# BPJS ----------------------------------------------------------------------------------------------------------


def bpjs_amount(row):
	"""A BPJS wage component's amount for the month in full (user, 2026-11-10: "iuran BPJS penuh satu bulan"): BPJS bills
	per month of membership, so a month joined or left mid-period (or with unpaid leave) still pays the whole month's
	contributions, while the salary itself is prorated by payment days (HRMS keeps the unprorated amount in
	default_amount)."""
	if row.depends_on_payment_days and flt(row.default_amount):
		return flt(row.default_amount)
	return flt(row.amount)


def work_out_bpjs(slip, settings, employee):
	wage = sum(
		bpjs_amount(row)
		for row in slip.earnings
		if frappe.get_cached_value("Salary Component", row.salary_component, "pi_bpjs_wage")
	)
	slip.pi_bpjs_wage = wage

	risk_class = employee.get("jkk_risk_class")
	if not risk_class:
		frappe.throw(
			_("Employee {0} has no JKK Risk Class: set it on the Employee (Personal Details).").format(
				frappe.bold(f"{employee.name}: {employee.employee_name}")
			),
			title=_("JKK Risk Class Missing"),
		)
	jkk_rate = flt(frappe.get_cached_value("JKK Risk Class", risk_class, "rate"))
	slip.pi_jkk_risk_class, slip.pi_jkk_rate = risk_class, jkk_rate

	def pct(base, rate):
		return round_half_up(base * flt(rate) / 100)

	# the wage the contributions are worked out on: the BPJS wage, raised to the upah minimum (UMK / UMP) where the
	# employee works when under it (Settings > BPJS from Upah Minimum; user 2026-11-19)
	base = wage
	slip.pi_minimum_wage = slip.pi_minimum_wage_ref = slip.pi_bpjs_base = None
	if cint(settings.get("bpjs_minimum_wage_floor")):
		from payroll_indonesia.payroll_indonesia.doctype.minimum_wage.minimum_wage import employee_minimum_wage

		minimum = employee_minimum_wage(employee, slip.end_date or slip.posting_date)
		if minimum and wage < flt(minimum.amount):
			base = flt(minimum.amount)
			slip.pi_minimum_wage = base
			slip.pi_minimum_wage_ref = minimum.name
			slip.pi_bpjs_base = base

	def capped(cap):
		return min(base, flt(cap)) if flt(cap) else base

	kesehatan, jp = capped(settings.kesehatan_wage_cap), capped(settings.jp_wage_cap)
	amounts = {
		roles.JKK_EMPLOYER: pct(base, jkk_rate),
		roles.JKM_EMPLOYER: pct(base, settings.jkm_rate),
	}
	if not employee.get("bpjs_kesehatan_exempt"):
		amounts[roles.KESEHATAN_EMPLOYER] = pct(kesehatan, settings.kesehatan_employer_rate)
		amounts[roles.KESEHATAN_EMPLOYEE] = pct(kesehatan, settings.kesehatan_employee_rate)
	if not employee.get("bpjs_jht_exempt"):
		amounts[roles.JHT_EMPLOYER] = pct(base, settings.jht_employer_rate)
		amounts[roles.JHT_EMPLOYEE] = pct(base, settings.jht_employee_rate)
	if not employee.get("bpjs_jp_exempt"):
		amounts[roles.JP_EMPLOYER] = pct(jp, settings.jp_employer_rate)
		amounts[roles.JP_EMPLOYEE] = pct(jp, settings.jp_employee_rate)
	return {role: amounts.get(role, 0) for role in (*roles.EMPLOYER, *roles.EMPLOYEE)}


# PPh 21 --------------------------------------------------------------------------------------------------------


def gross_income(slip, bpjs):
	"""The month's gross income for PPh 21: its taxable earnings and the employer's taxable contributions."""
	earnings = sum(
		flt(row.amount)
		for row in slip.earnings
		if not row.do_not_include_in_total
		and frappe.get_cached_value("Salary Component", row.salary_component, "is_tax_applicable")
	)
	return earnings + sum(bpjs.get(role, 0) for role in roles.TAXABLE_EMPLOYER)


def work_out_pph21(slip, settings, employee, bpjs):
	bruto = gross_income(slip, bpjs)
	clear_pph21_fields(slip)
	slip.pi_bruto = bruto
	slip.pi_tax_status = employee.get("tax_status")

	if employee.get("pph21_exempt"):
		slip.pi_pph21_method = "Exempt"
		return 0
	ptkp = ptkp_row(settings, employee)
	slip.pi_ter_category = ptkp.ter_category

	if is_last_month(slip, employee):
		return annual_pph21(slip, settings, ptkp, bruto, bpjs)

	rate = ter_rate(settings, ptkp.ter_category, bruto)
	slip.pi_pph21_method, slip.pi_ter_rate = "TER", rate
	return round_down(bruto * rate / 100)


def ptkp_row(settings, employee):
	status = employee.get("tax_status")
	if not status:
		frappe.throw(
			_("Employee {0} has no Tax Status (PTKP): set it on the Employee (Personal Details).").format(
				frappe.bold(f"{employee.name}: {employee.employee_name}")
			),
			title=_("Tax Status Missing"),
		)
	row = next((row for row in settings.ptkp_rates if row.tax_status == status), None)
	if not row:
		frappe.throw(_("Tax Status {0} is not in the PTKP table of Payroll Indonesia Settings.").format(frappe.bold(status)))
	return row


def ter_rate(settings, category, bruto):
	for row in settings.ter_rates:
		if row.ter_category == category and bruto >= flt(row.income_from) and (not flt(row.income_to) or bruto <= flt(row.income_to)):
			return flt(row.rate)
	frappe.throw(
		_("No TER {0} rate for a gross income of {1} in Payroll Indonesia Settings.").format(
			category, frappe.format(bruto, {"fieldtype": "Currency"})
		)
	)


def is_last_month(slip, employee):
	"""December, or the month the employee leaves: the year's tax is settled."""
	end = getdate(slip.end_date)
	relieving = employee.get("relieving_date")
	return end.month == 12 or bool(relieving and getdate(slip.start_date) <= getdate(relieving) <= end)


def annual_pph21(slip, settings, ptkp, bruto, bpjs):
	earlier = earlier_slips(slip)
	months = len(earlier) + 1

	year_bruto = sum(flt(row.pi_bruto) for row in earlier) + bruto
	# biaya jabatan: 5% of the gross, at most 500.000 a month worked (6.000.000 a year)
	cap = flt(settings.biaya_jabatan_cap) * months / 12
	biaya_jabatan = min(round_down(year_bruto * flt(settings.biaya_jabatan_rate) / 100), round_down(cap))
	# the employee's own JHT and JP (iuran pensiun / THT) reduce the gross
	pension = sum(flt(row.pi_pension) for row in earlier) + bpjs.get(roles.JHT_EMPLOYEE, 0) + bpjs.get(roles.JP_EMPLOYEE, 0)
	netto = year_bruto - biaya_jabatan - pension
	pkp = max(round_down(netto - flt(ptkp.ptkp_amount), 1000), 0)
	year_tax = progressive_tax(settings, pkp)
	paid = sum(flt(row.pi_pph21) for row in earlier)

	slip.update(
		{
			"pi_pph21_method": "Annual",
			"pi_months": months,
			"pi_annual_bruto": year_bruto,
			"pi_biaya_jabatan": biaya_jabatan,
			"pi_annual_pension": pension,
			"pi_netto": netto,
			"pi_ptkp": ptkp.ptkp_amount,
			"pi_pkp": pkp,
			"pi_annual_pph21": year_tax,
			"pi_pph21_paid": paid,
		}
	)
	return year_tax - paid


def earlier_slips(slip):
	"""The employee's submitted slips of the year before this one (by end date), with what this module noted on them."""
	year = getdate(slip.end_date).year
	return frappe.get_all(
		"Salary Slip",
		filters={
			"employee": slip.employee,
			"company": slip.company,
			"docstatus": 1,
			"name": ["!=", slip.name or ""],
			"end_date": ["between", [f"{year}-01-01", slip.start_date]],
		},
		fields=["name", "pi_bruto", "pi_pension", "pi_pph21"],
	)


def progressive_tax(settings, pkp):
	tax = 0
	for row in sorted(settings.progressive_rates, key=lambda row: flt(row.pkp_from)):
		low, high = flt(row.pkp_from), flt(row.pkp_to)
		if pkp <= low:
			break
		tax += ((min(pkp, high) if high else pkp) - low) * flt(row.rate) / 100
	return round_down(tax)


def clear_pph21_fields(slip):
	for field in ("pi_pph21_method", "pi_ter_category", "pi_ter_rate", "pi_months", "pi_annual_bruto", "pi_biaya_jabatan",
		"pi_annual_pension", "pi_netto", "pi_ptkp", "pi_pkp", "pi_annual_pph21", "pi_pph21_paid"):
		slip.set(field, None)


def note_totals(slip, method=None):
	"""(validate) What the next months' and December's calculations read back: this month's own JHT + JP and PPh 21."""
	by_role = {v: k for k, v in role_components().items()}
	amounts = {}
	for row in slip.deductions:
		role = by_role.get(row.salary_component)
		if role:
			amounts[role] = amounts.get(role, 0) + flt(row.amount)
	slip.pi_pension = amounts.get(roles.JHT_EMPLOYEE, 0) + amounts.get(roles.JP_EMPLOYEE, 0)
	slip.pi_pph21 = amounts.get(roles.PPH21, 0)


def round_half_up(value):
	return cint(flt(value) + 0.5) if value >= 0 else -cint(-flt(value) + 0.5)


def round_down(value, step=1):
	return (int(flt(value)) // step) * step if value >= 0 else -((int(-flt(value)) // step) * step)
