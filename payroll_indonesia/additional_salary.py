"""Additional Salary for many employees in one form (user, 2026-11-09: "gabungan aja di dalam tombol add additional
salary ... ganti jadi table input"): a new Additional Salary takes its employees and amounts in a table
(pi_employees, Additional Salary Employee) instead of one Employee / Amount. HRMS pays an Additional Salary per
employee, so on save the table is split: this document the first row, one more Additional Salary per other row
(the same component, date and settings), all marked with one batch (pi_batch: the first one's name) to be submitted
together (submit_batch, from the form: public/js/additional_salary.js)."""

import frappe
from frappe import _
from frappe.utils import add_months, flt, get_last_day, getdate

from payroll_indonesia.period import cutoff_day


def period_of(company, date):
	"""(start, end) of the company's payroll month the date falls in (its cutoff: from the 25th, the next month's)."""
	date = getdate(date)
	day = cutoff_day(company)
	if day <= 1:
		return date.replace(day=1), get_last_day(date)
	end = (add_months(date, 1) if date.day >= day else date).replace(day=day - 1)
	return add_months(end, -1).replace(day=day), end


def split_employees(doc, method=None):
	"""(before_validate) A new one with the table: this document the first row, the others kept for after_insert."""
	if not doc.is_new() or not doc.get("pi_employees"):
		return
	rows = [row for row in doc.pi_employees if row.employee and flt(row.amount) > 0]
	if not rows:
		frappe.throw(_("Isi minimal satu karyawan dengan Amount di tabel Employees."))
	seen = set()
	for row in rows:
		if row.employee in seen:
			frappe.throw(_("Karyawan {0} tercantum lebih dari sekali.").format(frappe.bold(row.employee)))
		seen.add(row.employee)
	first, *others = rows
	doc.employee, doc.amount = first.employee, flt(first.amount)
	doc.employee_name = frappe.db.get_value("Employee", first.employee, "employee_name")
	doc.department = frappe.db.get_value("Employee", first.employee, "department")
	if not doc.currency and doc.company:
		doc.currency = frappe.get_cached_value("Company", doc.company, "default_currency")
	doc.flags.pi_others = [(row.employee, flt(row.amount)) for row in others]
	doc.set("pi_employees", [])
	warn_existing(doc, [first.employee] + [e for e, _a in doc.flags.pi_others])


def make_others(doc, method=None):
	"""(after_insert) One Additional Salary per other row, the batch marked on all."""
	others = doc.flags.get("pi_others")
	if not others:
		return
	doc.flags.pi_others = None
	doc.db_set("pi_batch", doc.name, update_modified=False)
	made = []
	# (HRMS's notes on saving, e.g. "Overwrite Salary Structure Amount is disabled...", shown once: for this one)
	muted = frappe.flags.mute_messages
	frappe.flags.mute_messages = True
	try:
		made = make_rows(doc, others)
	finally:
		frappe.flags.mute_messages = muted
	doc.flags.pi_made = made


def make_rows(doc, others):
	made = []
	for employee, amount in others:
		new = frappe.copy_doc(doc)
		name, department = frappe.db.get_value("Employee", employee, ["employee_name", "department"])
		new.update({"employee": employee, "amount": amount, "employee_name": name, "department": department, "pi_batch": doc.name})
		new.set("pi_employees", [])
		new.insert()
		made.append(new.name)
	return made


def warn_existing(doc, employees):
	"""A note (not a stop) for employees already given this component in the payroll month."""
	if not (doc.salary_component and doc.company and doc.payroll_date and not doc.is_recurring):
		return
	start, end = period_of(doc.company, doc.payroll_date)
	existing = frappe.get_all(
		"Additional Salary",
		filters={
			"employee": ["in", employees],
			"salary_component": doc.salary_component,
			"docstatus": 1,
			"payroll_date": ["between", [start, end]],
		},
		fields=["employee", "employee_name", "name"],
	)
	if existing:
		frappe.msgprint(
			_("Sudah punya {0} di periode ini: {1}").format(
				frappe.bold(doc.salary_component), ", ".join(f"{e.employee_name} ({e.name})" for e in existing)
			),
			indicator="orange",
			title=_("Cek Dobel"),
		)


@frappe.whitelist()
def get_batch(batch):
	frappe.has_permission("Additional Salary", "read", throw=True)
	return frappe.get_all(
		"Additional Salary",
		filters={"pi_batch": batch},
		fields=["name", "employee", "employee_name", "amount", "docstatus"],
		order_by="creation",
	)


@frappe.whitelist()
def submit_batch(batch):
	"""Every draft of the batch submitted; one that fails (its message) leaves the others."""
	submitted, failed = [], []
	for name in frappe.get_all("Additional Salary", filters={"pi_batch": batch, "docstatus": 0}, pluck="name"):
		frappe.db.savepoint("pi_submit_batch")
		try:
			doc = frappe.get_doc("Additional Salary", name)
			doc.submit()
			submitted.append(name)
		except Exception as e:
			frappe.db.rollback(save_point="pi_submit_batch")
			frappe.clear_messages()
			failed.append({"name": name, "error": frappe.utils.strip_html(str(e))[:300]})
	return {"submitted": submitted, "failed": failed}


@frappe.whitelist()
def get_employees(company, payroll_date=None):
	"""The company's active employees with a salary structure on the date (the others get no salary slip)."""
	frappe.has_permission("Additional Salary", "create", throw=True)
	date = payroll_date or frappe.utils.today()
	with_structure = set(
		frappe.get_all(
			"Salary Structure Assignment",
			filters={"company": company, "docstatus": 1, "from_date": ["<=", date]},
			pluck="employee",
		)
	)
	employees = frappe.get_all(
		"Employee",
		filters={"company": company, "status": "Active"},
		fields=["name", "employee_name", "department"],
		order_by="employee_name",
	)
	return [e for e in employees if e.name in with_structure]
