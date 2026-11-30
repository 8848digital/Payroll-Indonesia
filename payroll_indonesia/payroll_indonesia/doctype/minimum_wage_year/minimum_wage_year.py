# Copyright (c) 2026, Imogi Indonesia and contributors
# For license information, please see license.txt

"""A year of upah minimum (user 2026-11-19: the list shows the years, a year opens its UMP and UMK): its counts and
UMP summary, worked out from its Minimum Wage records, and the records themselves shown on the form (year_wages).
Made and kept up to date by Minimum Wage (refresh_year); the records stay the ones payroll reads."""

import frappe
from frappe.model.document import Document
from frappe.utils import flt


class MinimumWageYear(Document):
	def validate(self):
		self.set_summary()

	def set_summary(self):
		umps = frappe.get_all("Minimum Wage", {"year": self.year, "wage_type": "UMP"}, ["province", "amount"], order_by="amount desc")
		self.ump_count = len(umps)
		self.umk_count = frappe.db.count("Minimum Wage", {"year": self.year, "wage_type": "UMK"})
		if umps:
			self.highest_ump, self.highest_ump_region = umps[0].amount, umps[0].province
			self.lowest_ump, self.lowest_ump_region = umps[-1].amount, umps[-1].province
			self.average_ump = flt(sum(flt(row.amount) for row in umps) / len(umps), 0)
		else:
			self.highest_ump = self.lowest_ump = self.average_ump = 0
			self.highest_ump_region = self.lowest_ump_region = None


def refresh_year(year):
	"""The year's record made when missing, its summary worked out again."""
	if not year:
		return
	if frappe.db.exists("Minimum Wage Year", str(year)):
		doc = frappe.get_doc("Minimum Wage Year", str(year))
		doc.flags.ignore_permissions = True
		doc.save()
	else:
		frappe.get_doc({"doctype": "Minimum Wage Year", "year": year}).insert(ignore_permissions=True)


@frappe.whitelist()
def year_wages(year: int) -> list:
	"""The year's UMP by province, each with its UMK (and a province with UMK but no UMP recorded yet): for the
	form's table. [{province, ump: {...} | None, umks: [{...}]}] in province order."""
	frappe.has_permission("Minimum Wage", "read", throw=True)
	rows = frappe.get_all(
		"Minimum Wage",
		{"year": year},
		["name", "wage_type", "province", "city", "amount", "previous_amount", "increase_percent", "effective_from", "decree_no"],
		order_by="province asc, city asc",
	)
	provinces = {}
	for row in rows:
		entry = provinces.setdefault(row.province, {"province": row.province, "ump": None, "umks": []})
		if row.wage_type == "UMP":
			entry["ump"] = row
		else:
			entry["umks"].append(row)
	return list(provinces.values())
