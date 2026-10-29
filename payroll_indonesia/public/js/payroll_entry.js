// the period by the company's cutoff (payroll_indonesia.period): HRMS asks for the dates without the company
frappe.ui.form.on("Payroll Entry", {
	set_start_end_dates(frm) {
		if (!frm.doc.payroll_frequency) return;
		frappe.call({
			method: "payroll_indonesia.period.get_start_end_dates",
			args: { payroll_frequency: frm.doc.payroll_frequency, start_date: frm.doc.posting_date, company: frm.doc.company },
			callback(r) {
				if (!r.message) return;
				frm.set_value("start_date", r.message.start_date);
				frm.set_value("end_date", r.message.end_date);
			},
		});
	},
	company(frm) {
		frm.trigger("set_start_end_dates");
	},
});
