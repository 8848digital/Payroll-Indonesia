// Branch: its Lokasi Upah Minimum (the province, and the regency / city when it has a UMK), which its employees'
// upah minimum is taken from (minimum_wage.py): the pickers (wage_region.js), a city of the province only.
frappe.ui.form.on("Branch", {
	async refresh(frm) {
		await payroll_indonesia.setup_wage_region(frm, "pi_wage_province", "pi_wage_city");
	},
	pi_wage_province(frm) {
		payroll_indonesia.on_wage_province(frm, "pi_wage_province", "pi_wage_city");
	},
	pi_wage_city(frm) {
		payroll_indonesia.on_wage_city(frm, "pi_wage_province", "pi_wage_city");
	},
});
