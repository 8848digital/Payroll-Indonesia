// Minimum Wage (UMP / UMK): pick the province, then (UMK) one of its regencies / cities; the year sets Berlaku
// Mulai to its 1 January; a headline sums it up: the amount, the rise on last year and the branches using it.
frappe.ui.form.on("Minimum Wage", {
	setup(frm) {
		frm.set_df_property("province", "placeholder", __("Pilih provinsi"));
		frm.set_df_property("city", "placeholder", __("Pilih kabupaten/kota"));
	},

	onload(frm) {
		if (frm.is_new() && !frm.doc.year) {
			// set in November / December for the coming year (the Governor's decision is out by then)
			const today = frappe.datetime.str_to_obj(frappe.datetime.get_today());
			frm.set_value("year", today.getMonth() >= 10 ? today.getFullYear() + 1 : today.getFullYear());
		}

	},

	async refresh(frm) {
		// (opened from a year, its year given after onload: Berlaku Mulai too)
		if (frm.is_new() && frm.doc.year > 1999 && !frm.doc.effective_from) frm.set_value("effective_from", `${frm.doc.year}-01-01`);
		await payroll_indonesia.setup_wage_region(frm, "province", "city");
		show_headline(frm);
		// back to its year (the list is of years), not to a list of every region
		if (frm.doc.year) {
			frm.add_custom_button(__("Lihat Tahun {0}", [frm.doc.year]), () => frappe.set_route("Form", "Minimum Wage Year", String(frm.doc.year)));
			$(".navbar-breadcrumbs a, #navbar-breadcrumbs a")
				.filter((_, a) => $(a).attr("href")?.endsWith("/minimum-wage"))
				.attr("href", `/app/minimum-wage-year/${frm.doc.year}`)
				.text(__("Upah Minimum {0}", [frm.doc.year]));
		}
	},

	year(frm) {
		if (frm.doc.year > 1999) frm.set_value("effective_from", `${frm.doc.year}-01-01`);
	},

	wage_type(frm) {
		if (frm.doc.wage_type === "UMP") frm.set_value("city", "");
	},

	province(frm) {
		payroll_indonesia.on_wage_province(frm, "province", "city");
	},

	city(frm) {
		payroll_indonesia.on_wage_city(frm, "province", "city");
	},
});

async function show_headline(frm) {
	frm.dashboard.clear_headline();
	if (frm.is_new() || !frm.doc.amount) return;
	const parts = [`${frappe.utils.escape_html(frm.doc.title)}: <b>${payroll_indonesia.format_idr(frm.doc.amount)}</b> ${__("per bulan")}`];
	if (frm.doc.previous_amount) {
		parts.push(__("naik {0}% dari {1} ({2})", [format_number(frm.doc.increase_percent, null, 2), frm.doc.year - 1, payroll_indonesia.format_idr(frm.doc.previous_amount)]));
	}
	// the branches taking their upah minimum from here
	const filters = frm.doc.wage_type === "UMK" ? { pi_wage_city: frm.doc.city } : { pi_wage_province: frm.doc.province, pi_wage_city: ["is", "not set"] };
	const branches = await frappe.db.get_list("Branch", { filters, pluck: "name", limit: 20 }).catch(() => []);
	// in force today, coming, or replaced by a later one of the same region
	const today = frappe.datetime.get_today();
	let status = "berlaku";
	if (frm.doc.effective_from > today) {
		status = "akan";
		parts.push(__("akan berlaku mulai {0}", [frappe.datetime.str_to_user(frm.doc.effective_from)]));
	} else {
		const region = frm.doc.wage_type === "UMK" ? { city: frm.doc.city } : { province: frm.doc.province, city: ["is", "not set"] };
		const later = await frappe.db
			.get_list("Minimum Wage", { filters: { ...region, wage_type: frm.doc.wage_type, effective_from: ["between", [frappe.datetime.add_days(frm.doc.effective_from, 1), today]] }, pluck: "name", limit: 1 })
			.catch(() => []);
		if (later.length) {
			status = "lewat";
			parts.push(__("sudah digantikan oleh {0}", [frappe.utils.escape_html(later[0])]));
		} else {
			parts.push(__("berlaku sekarang"));
		}
	}
	frm.page.set_indicator(status === "akan" ? __("Akan Berlaku") : status === "lewat" ? __("Sudah Lewat") : __("Berlaku"), status === "akan" ? "blue" : status === "lewat" ? "gray" : "green");
	if (branches.length) parts.push(__("dipakai Branch: {0}", [branches.map(frappe.utils.escape_html).join(", ")]));
	// (as markup: plain text is taken for a selector)
	frm.dashboard.set_headline(`<span>${parts.join(" · ")}</span>`, frm.doc.wage_type === "UMK" ? "green" : "blue");
}
