// Additional Salary: many employees in one new form (user, 2026-11-09): the Employee and Amount of one employee
// replaced, on a new one, by the Employees table (pi_employees: employee, amount per row; "Tambah Semua Karyawan"
// fills it with the company's employees with a salary structure). On save the server makes one Additional Salary
// per row (payroll_indonesia/additional_salary.py), all of one batch; then "Submit Semua" submits the batch.
frappe.ui.form.on("Additional Salary", {
	setup(frm) {
		frm.set_query("employee", "pi_employees", () => ({ filters: { company: frm.doc.company, status: "Active" } }));
	},

	refresh(frm) {
		const many = frm.is_new();
		// (a new one: its employees in the table; a saved one: its own employee, as HRMS)
		for (const field of ["employee", "employee_name", "department", "amount"]) {
			frm.toggle_display(field, !many);
			if (["employee", "amount"].includes(field)) frm.toggle_reqd(field, !many);
		}
		if (many) {
			frm.fields_dict.pi_employees.grid.add_custom_button(__("Tambah Semua Karyawan"), () => add_all(frm));
			if (!frm.doc.currency && frm.doc.company) {
				frm.set_value("currency", frappe.get_doc(":Company", frm.doc.company)?.default_currency || "IDR");
			}
		}
		if (frm.doc.pi_batch && !frm.is_new()) show_batch(frm);
	},

	company(frm) {
		if (frm.is_new() && frm.doc.company) frm.set_value("currency", frappe.get_doc(":Company", frm.doc.company)?.default_currency || frm.doc.currency);
	},

	before_save(frm) {
		frm._pi_rows = (frm.doc.pi_employees || []).filter((r) => r.employee && flt(r.amount) > 0).length;
	},

	after_save(frm) {
		if (frm._pi_rows > 1 && frm.doc.pi_batch) {
			// (after a note HRMS shows on saving, e.g. "Overwrite Salary Structure Amount is disabled...", is closed:
			// not one dialog over the other)
			setTimeout(() => {
				const $note = frappe.msg_dialog?.$wrapper;
				if ($note?.is(":visible")) $note.one("hidden.bs.modal", () => offer_submit(frm, true));
				else offer_submit(frm, true);
			}, 300);
		}
		frm._pi_rows = 0;
	},
});

function add_all(frm) {
	if (!frm.doc.company) {
		frappe.msgprint(__("Pilih Company dulu."));
		return;
	}
	frappe.prompt(
		[{ fieldname: "amount", fieldtype: "Currency", label: __("Amount untuk semua (bisa diedit per orang)") }],
		async ({ amount }) => {
			const { message: employees = [] } = await frappe.call({
				method: "payroll_indonesia.additional_salary.get_employees",
				args: { company: frm.doc.company, payroll_date: frm.doc.payroll_date || null },
			});
			const have = new Set((frm.doc.pi_employees || []).map((r) => r.employee));
			// (an empty first row, Frappe's, taken over)
			(frm.doc.pi_employees || []).filter((r) => !r.employee).forEach((r) => frm.get_field("pi_employees").grid.grid_rows_by_docname[r.name]?.remove());
			for (const e of employees) {
				if (have.has(e.name)) continue;
				const row = frm.add_child("pi_employees", { employee: e.name, employee_name: e.employee_name, department: e.department, amount: flt(amount) });
				row.employee_name = e.employee_name;
			}
			frm.refresh_field("pi_employees");
		},
		__("Tambah Semua Karyawan"),
		__("Tambah")
	);
}

async function show_batch(frm) {
	const { message: rows = [] } = await frappe.call({
		method: "payroll_indonesia.additional_salary.get_batch",
		args: { batch: frm.doc.pi_batch },
	});
	const drafts = rows.filter((r) => r.docstatus === 0).length;
	frm.dashboard.clear_comment?.();
	frm.dashboard.add_comment(
		__("Dibuat bersama {0} Additional Salary lain ({1} masih Draft).", [rows.length - 1, drafts]) +
			` <a href="/app/additional-salary?pi_batch=${encodeURIComponent(frm.doc.pi_batch)}">${__("Lihat semua")}</a>`,
		"blue",
		true
	);
	if (drafts) frm.add_custom_button(__("Submit Semua ({0})", [drafts]), () => offer_submit(frm, false));
}

async function offer_submit(frm, just_made) {
	const { message: rows = [] } = await frappe.call({
		method: "payroll_indonesia.additional_salary.get_batch",
		args: { batch: frm.doc.pi_batch },
	});
	const drafts = rows.filter((r) => r.docstatus === 0);
	if (!drafts.length) return;
	const total = drafts.reduce((sum, r) => sum + flt(r.amount), 0);
	const list = drafts
		.map((r) => `<tr><td>${frappe.utils.escape_html(r.employee_name || r.employee)}</td><td style="text-align:right">${format_currency(r.amount, frm.doc.currency, 0)}</td></tr>`)
		.join("");
	frappe.confirm(
		(just_made ? `<p>${__("{0} Additional Salary dibuat (Draft), satu per karyawan:", [rows.length])}</p>` : "") +
			`<table class="table table-sm">${list}<tr><td><b>${__("Total")}</b></td><td style="text-align:right"><b>${format_currency(total, frm.doc.currency, 0)}</b></td></tr></table>` +
			`<p>${__("Submit semuanya sekarang?")}</p>`,
		async () => {
			const { message } = await frappe.call({
				method: "payroll_indonesia.additional_salary.submit_batch",
				args: { batch: frm.doc.pi_batch },
				freeze: true,
			});
			const failed = message?.failed || [];
			frappe.msgprint({
				title: __("Submit Semua"),
				indicator: failed.length ? "orange" : "green",
				message:
					`<p>${__("{0} disubmit.", [(message?.submitted || []).length])}</p>` +
					(failed.length ? `<ul>${failed.map((f) => `<li>${frappe.utils.escape_html(f.name)}: ${frappe.utils.escape_html(f.error)}</li>`).join("")}</ul>` : ""),
			});
			frm.reload_doc();
		}
	);
}
