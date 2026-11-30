# Copyright (c) 2026, Imogi Indonesia and contributors
# For license information, please see license.txt

"""Upah minimum (PP 36/2021 jo. PP 51/2023, user 2026-11-19): a province's UMP or a regency / city's UMK of a year,
set by the Governor and in force from 1 January. A UMK must be above its province's UMP (PP 36/2021 art. 30).

Where an employee works decides which one applies: the UMK of the city, else the UMP of the province (the
employee's own Lokasi Upah Minimum, else that of their Branch). Used as the floor of the BPJS wage
(salary_slip.py) and checked against a Salary Structure Assignment's base (warn_below_minimum)."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, fmt_money, getdate, nowdate


class MinimumWage(Document):
	def autoname(self):
		self.set_title()
		# (said plainly, before the database refuses the name)
		if frappe.db.exists("Minimum Wage", self.title):
			frappe.throw(_("{0} sudah dicatat: buka data itu untuk mengubahnya.").format(frappe.bold(self.title)), title=_("Sudah Ada"))
		self.name = self.title

	def validate(self):
		self.province = (self.province or "").strip()
		self.city = (self.city or "").strip() if self.wage_type == "UMK" else None
		if not 2000 <= (self.year or 0) <= 2100:
			frappe.throw(_("Tahun tidak valid: isi tahun berlakunya, misalnya {0}.").format(getdate(nowdate()).year), title=_("Tahun"))
		if not self.effective_from:
			self.effective_from = f"{self.year}-01-01"
		self.check_region()
		self.check_unique()
		self.check_against_ump()
		self.set_previous()
		self.set_title()

	def on_update(self):
		self.warn_umk_not_above()
		# the year's record (the list of years) follows; the year it moved from too
		from payroll_indonesia.payroll_indonesia.doctype.minimum_wage_year.minimum_wage_year import refresh_year

		refresh_year(self.year)
		before = self.get_doc_before_save()
		if before and before.year != self.year:
			refresh_year(before.year)

	def on_trash(self):
		self.flags.year_to_refresh = self.year

	def after_delete(self):
		from payroll_indonesia.payroll_indonesia.doctype.minimum_wage_year.minimum_wage_year import refresh_year

		refresh_year(self.flags.year_to_refresh or self.year)

	def set_title(self):
		self.title = f"{self.wage_type} {self.city if self.wage_type == 'UMK' else self.province} {self.year}"

	def check_region(self):
		"""The province and city as in the region masters (Province / City), when the site has them."""
		if not frappe.db.exists("DocType", "Province"):
			return
		if not frappe.db.exists("Province", self.province):
			frappe.throw(_("Provinsi {0} tidak dikenal: pilih dari daftar.").format(frappe.bold(self.province)), title=_("Provinsi"))
		if self.city and frappe.db.exists("DocType", "City"):
			province = frappe.db.get_value("City", self.city, "province")
			if not province:
				frappe.throw(_("Kabupaten/Kota {0} tidak dikenal: pilih dari daftar.").format(frappe.bold(self.city)), title=_("Kabupaten/Kota"))
			if province != self.province:
				frappe.throw(
					_("{0} ada di provinsi {1}, bukan {2}.").format(frappe.bold(self.city), frappe.bold(province), frappe.bold(self.province)),
					title=_("Kabupaten/Kota"),
				)

	def region_filters(self):
		return {"wage_type": self.wage_type, "province": self.province, "city": self.city if self.wage_type == "UMK" else ["is", "not set"]}

	def check_unique(self):
		other = frappe.db.get_value("Minimum Wage", {**self.region_filters(), "year": self.year, "name": ["!=", self.name or ""]}, "name")
		if other:
			frappe.throw(_("{0} sudah dicatat: buka {1} untuk mengubahnya.").format(frappe.bold(self.title_text()), frappe.bold(other)), title=_("Sudah Ada"))

	def check_against_ump(self):
		"""A UMK above its province's UMP of the year (PP 36/2021 art. 30), when that UMP is recorded."""
		if self.wage_type != "UMK":
			return
		ump = frappe.db.get_value("Minimum Wage", {"wage_type": "UMP", "province": self.province, "year": self.year}, ["name", "amount"], as_dict=True)
		if ump and flt(self.amount) <= flt(ump.amount):
			frappe.throw(
				_("UMK wajib lebih tinggi dari UMP provinsinya (PP 36/2021 Pasal 30). UMP {0} {1}: {2}.").format(
					self.province, self.year, frappe.bold(money(ump.amount))
				),
				title=_("UMK di Bawah UMP"),
			)

	def warn_umk_not_above(self):
		"""A UMP raised to or above a recorded UMK of its province: those UMK to look at."""
		if self.wage_type != "UMP":
			return
		below = frappe.get_all(
			"Minimum Wage",
			{"wage_type": "UMK", "province": self.province, "year": self.year, "amount": ["<=", flt(self.amount)]},
			pluck="name",
		)
		if below:
			frappe.msgprint(
				_("UMK berikut tidak lebih tinggi dari UMP ini, padahal wajib lebih tinggi: {0}.").format(", ".join(frappe.bold(n) for n in below)),
				title=_("Periksa UMK"),
				indicator="orange",
			)

	def set_previous(self):
		previous = frappe.db.get_value("Minimum Wage", {**self.region_filters(), "year": self.year - 1}, "amount")
		self.previous_amount = flt(previous) or None
		self.increase_percent = flt((flt(self.amount) - flt(previous)) / flt(previous) * 100, 2) if flt(previous) else None

	def title_text(self):
		return f"{self.wage_type} {self.city or self.province} {self.year}"


def money(amount):
	return fmt_money(amount, precision=0, currency="IDR")


def minimum_wage_for(province=None, city=None, date=None):
	"""The upah minimum in force on the date at a place: the city's UMK, else its province's UMP (the latest
	one from before the date). None when nothing is recorded there."""
	date = getdate(date or nowdate())
	fields = ["name", "wage_type", "province", "city", "year", "amount", "effective_from"]
	order = "effective_from desc, year desc"
	if city:
		umk = frappe.get_all("Minimum Wage", {"wage_type": "UMK", "city": city, "effective_from": ["<=", date]}, fields, order_by=order, limit=1)
		if umk:
			return umk[0]
		if not province and frappe.db.exists("DocType", "City"):
			province = frappe.db.get_value("City", city, "province")
	if province:
		ump = frappe.get_all("Minimum Wage", {"wage_type": "UMP", "province": province, "effective_from": ["<=", date]}, fields, order_by=order, limit=1)
		if ump:
			return ump[0]
	return None


def work_location(employee):
	"""Where an employee's upah minimum is taken from: their own Lokasi Upah Minimum, else their Branch's.
	(province, city, source)"""
	if isinstance(employee, str):
		employee = frappe.get_cached_doc("Employee", employee)
	if employee.get("pi_wage_province") or employee.get("pi_wage_city"):
		return employee.get("pi_wage_province"), employee.get("pi_wage_city"), "Employee"
	if employee.get("branch"):
		place = frappe.db.get_value("Branch", employee.branch, ["pi_wage_province", "pi_wage_city"], as_dict=True)
		if place and (place.pi_wage_province or place.pi_wage_city):
			return place.pi_wage_province, place.pi_wage_city, "Branch"
	return None, None, None


def employee_minimum_wage(employee, date=None):
	province, city, source = work_location(employee)
	wage = minimum_wage_for(province, city, date) if (province or city) else None
	if wage:
		wage.source = source
	return wage


@frappe.whitelist()
def regions() -> dict:
	"""The provinces and their regencies / cities for the pickers: {"provinces": [...], "cities": {province: [...]}}
	from the region masters (Province / City) when the site has them, else from what is recorded already."""
	if frappe.db.exists("DocType", "Province") and frappe.db.count("Province"):
		provinces = frappe.get_all("Province", pluck="name", order_by="name asc")
		cities = {}
		if frappe.db.exists("DocType", "City"):
			for row in frappe.get_all("City", fields=["name", "province"], order_by="name asc"):
				cities.setdefault(row.province, []).append(row.name)
		return {"provinces": provinces, "cities": cities}
	rows = frappe.get_all("Minimum Wage", fields=["province", "city"], distinct=True)
	cities = {}
	for row in rows:
		cities.setdefault(row.province, [])
		if row.city and row.city not in cities[row.province]:
			cities[row.province].append(row.city)
	return {"provinces": sorted(cities), "cities": {p: sorted(c) for p, c in cities.items()}}


@frappe.whitelist()
def for_employee(employee: str, date: str | None = None) -> dict | None:
	"""The upah minimum in force for an employee (the Employee form's note)."""
	frappe.has_permission("Employee", "read", employee, throw=True)
	return employee_minimum_wage(employee, date)


@frappe.whitelist()
def for_place(province: str | None = None, city: str | None = None, date: str | None = None) -> dict | None:
	"""The upah minimum in force at a place (the Branch / Employee form's note while picking)."""
	return minimum_wage_for(province or None, city or None, date)


def warn_below_minimum(doc, method=None):
	"""Salary Structure Assignment: a base under the upah minimum where the employee works, said (not refused:
	the minimum binds workers of under a year; longer serving ones are paid by the company's wage scale)."""
	if not doc.employee or not flt(doc.base):
		return
	wage = employee_minimum_wage(doc.employee, doc.from_date)
	if not wage or flt(doc.base) >= flt(wage.amount):
		return
	frappe.msgprint(
		_("Gaji pokok {0} di bawah {1} ({2}). Upah minimum wajib untuk pekerja dengan masa kerja kurang dari 1 tahun (PP 36/2021 Pasal 23). Kalau gaji pokok ini belum termasuk tunjangan tetap, pastikan totalnya tidak di bawah upah minimum.").format(
			frappe.bold(money(doc.base)), frappe.bold(f"{wage.wage_type} {wage.city or wage.province} {wage.year}"), money(wage.amount)
		),
		title=_("Di Bawah Upah Minimum"),
		indicator="orange",
	)
