// Employee: the Kategori TER under the Tax Status (PTKP), filled as the status is picked (employee.py works it out
// again on save): from Payroll Indonesia Settings > PTKP, never typed. Always shown, empty too (user, 2026-11-10:
// "selalu tampil biar layar konsisten"): Frappe hides a read-only field while it is empty. Its Lokasi Upah
// Minimum (wage_region.js) and the upah minimum in force for it, under the pickers.
frappe.ui.form.on("Employee", {
	refresh(frm) {
		const control = frm.fields_dict.pi_ter_category;
		if (control?.get_status && !control._pi_always_shown) {
			control._pi_always_shown = true;
			const get_status = control.get_status.bind(control);
			control.get_status = (explain) => {
				const status = get_status(explain);
				const hidden = control.df.hidden || control.df.hidden_due_to_dependency;
				return status === "None" && !hidden ? "Read" : status;
			};
			control.refresh();
		}
		show_employee_wage(frm);
	},

	// Lokasi Upah Minimum: the pickers and the upah minimum in force for the employee (theirs, else their Branch's)
	async onload(frm) {
		await payroll_indonesia.setup_wage_region(frm, "pi_wage_province", "pi_wage_city");
	},
	async pi_wage_province(frm) {
		await payroll_indonesia.on_wage_province(frm, "pi_wage_province", "pi_wage_city");
		show_employee_wage(frm);
	},
	async pi_wage_city(frm) {
		await payroll_indonesia.on_wage_city(frm, "pi_wage_province", "pi_wage_city");
		show_employee_wage(frm);
	},
	branch(frm) {
		show_employee_wage(frm);
	},

	async tax_status(frm) {
		const { message } = await frappe.call({
			method: "payroll_indonesia.employee.ter_category_of",
			args: { tax_status: frm.doc.tax_status || null },
		});
		frm.set_value("pi_ter_category", message || "");
	},
});

async function show_employee_wage(frm) {
	const field = frm.fields_dict.pi_wage_note;
	if (!field) return;
	const { pi_wage_province: province, pi_wage_city: city, branch } = frm.doc;
	let wage = null;
	let source = "";
	if (province || city) {
		wage = await frappe.xcall("payroll_indonesia.payroll_indonesia.doctype.minimum_wage.minimum_wage.for_place", { province, city });
		source = __("lokasi karyawan ini");
	} else if (branch) {
		const place = (await frappe.db.get_value("Branch", branch, ["pi_wage_province", "pi_wage_city"])).message || {};
		if (!place.pi_wage_province && !place.pi_wage_city) {
			field.$wrapper.html(
				`<div class="small pi-wage-note"><span class="text-warning">${__("Branch {0} belum diisi lokasi upah minimumnya.", [frappe.utils.escape_html(branch)])}</span>
				<a href="/app/branch/${encodeURIComponent(branch)}">${__("Isi di Branch")}</a>${__(", atau pilih lokasi di kiri.")}</div>`
			);
			return;
		}
		wage = await frappe.xcall("payroll_indonesia.payroll_indonesia.doctype.minimum_wage.minimum_wage.for_place", {
			province: place.pi_wage_province,
			city: place.pi_wage_city,
		});
		source = __("Branch {0}", [frappe.utils.escape_html(branch)]);
	}
	let html;
	if (wage) {
		html = `<span class="pi-wage-label">${__("Upah minimum berlaku (dari {0})", [source])}</span>${payroll_indonesia.wage_text(wage)}`;
	} else if (!province && !city && !branch) {
		html = `<span class="text-muted">${__("Isi Branch, atau pilih lokasi di kiri, untuk melihat upah minimum yang berlaku.")}</span>`;
	} else {
		html = `<span class="text-warning">${__("Belum ada UMP/UMK untuk {0}.", [source])}</span> <a href="/app/minimum-wage">${__("Buka daftar Upah Minimum")}</a>`;
	}
	field.$wrapper.html(`<div class="small pi-wage-note">${html}</div>`);
}
