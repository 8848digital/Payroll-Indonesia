"""A company's payroll month by its cutoff (Payroll Indonesia Settings > Payroll Period): with the period starting on
the 25th, October's runs 25 September to 24 October. A company not listed: the calendar month (HRMS's own)."""

import frappe
from frappe.utils import add_months, getdate
from hrms.payroll.doctype.payroll_entry import payroll_entry


def cutoff_day(company):
	if not company:
		return 1
	for row in frappe.get_cached_doc("Payroll Indonesia Settings").period_cutoffs:
		if row.company == company:
			return row.cutoff_day or 1
	return 1


@frappe.whitelist()
def get_start_end_dates(payroll_frequency: str, start_date: str | None = None, company: str | None = None) -> frappe._dict:
	"""HRMS's get_start_end_dates; a monthly period by the company's cutoff: the one ending in the date's month."""
	day = cutoff_day(company or frappe.defaults.get_user_default("Company"))
	if payroll_frequency != "Monthly" or day == 1 or not start_date:
		return payroll_entry.get_start_end_dates(payroll_frequency, start_date, company)
	date = getdate(start_date)
	end = date.replace(day=day - 1)
	return frappe._dict({"start_date": add_months(end, -1).replace(day=day), "end_date": end})


def set_slip_period(slip, method=None):
	"""(before_validate) A slip made by itself: its period by the cutoff, as HRMS would set a calendar month."""
	if slip.payroll_frequency == "Monthly" and not slip.end_date and cutoff_day(slip.company) > 1:
		slip.update(get_start_end_dates("Monthly", slip.start_date or slip.posting_date, slip.company))
