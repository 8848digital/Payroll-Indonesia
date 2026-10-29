import frappe
from frappe import _
from frappe.model.document import Document


class PayrollIndonesiaSettings(Document):
	def validate(self):
		self.validate_cutoffs()
		self.validate_ptkp()
		self.validate_ranges("ter_rates", "income_from", "income_to", key="ter_category")
		self.validate_ranges("progressive_rates", "pkp_from", "pkp_to")

	def validate_cutoffs(self):
		seen = set()
		for row in self.period_cutoffs:
			if not 1 <= (row.cutoff_day or 0) <= 28:
				frappe.throw(_("Row {0}: the period must start on day 1 to 28.").format(row.idx))
			if row.company in seen:
				frappe.throw(_("Row {0}: {1} is listed twice.").format(row.idx, frappe.bold(row.company)))
			seen.add(row.company)

	def validate_ptkp(self):
		seen = set()
		for row in self.ptkp_rates:
			if row.tax_status in seen:
				frappe.throw(_("PTKP row {0}: {1} is listed twice.").format(row.idx, frappe.bold(row.tax_status)))
			seen.add(row.tax_status)

	def validate_ranges(self, table, start, end, key=None):
		"""Each band (per TER category) runs on from the last one, the last one open-ended (To = 0)."""
		groups = {}
		for row in self.get(table):
			groups.setdefault(row.get(key) if key else "", []).append(row)
		for group, rows in groups.items():
			rows.sort(key=lambda row: row.get(start) or 0)
			for row, following in zip(rows, rows[1:]):
				if not row.get(end) or row.get(end) > following.get(start):
					frappe.throw(
						_("{0}: {1} overlaps the band from {2}.").format(
							self.meta.get_label(table) + (f" {group}" if group else ""),
							frappe.format(row.get(start), {"fieldtype": "Currency"}),
							frappe.format(following.get(start), {"fieldtype": "Currency"}),
						)
					)
