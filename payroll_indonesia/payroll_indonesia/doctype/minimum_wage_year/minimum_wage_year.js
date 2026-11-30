// Minimum Wage Year: the year's UMP by province, each province's UMK under it, in one table (search by province or
// city). Who may edit Minimum Wage (user 2026-11-19: "langsung ketik saja") types an amount straight into the table
// (saved on Enter / leaving it, checked as on the form: a UMK above its UMP), and adds a region from the table's
// Tambah Wilayah row (UMP of a province without one yet, or UMK of one of its cities). A name or the pencil opens the
// record (decree, date, notes).
const PI_WAGE_YEAR = "payroll_indonesia.payroll_indonesia.doctype.minimum_wage_year.minimum_wage_year";

frappe.ui.form.on("Minimum Wage Year", {
	async refresh(frm) {
		if (frm.is_new()) return;
		await frappe.model.with_doctype("Minimum Wage");
		frm._pi_can_edit = frappe.model.can_write("Minimum Wage");
		frm._pi_can_add = frappe.model.can_create("Minimum Wage");
		render_wages(frm);
		show_status(frm);
	},
});

// the year against today, said at the top: which records payroll takes and from when
function show_status(frm) {
	const now = frappe.datetime.str_to_obj(frappe.datetime.get_today()).getFullYear();
	const year = cint(frm.doc.year);
	let text;
	let color;
	if (year === now) {
		[text, color] = [__("Berlaku tahun ini: dipakai untuk gaji yang periodenya berakhir di tahun {0}.", [year]), "green"];
	} else if (year > now) {
		[text, color] = [__("Akan berlaku mulai 01-01-{0}: dipakai untuk gaji yang periodenya berakhir di {0}. Sampai saat itu yang dipakai upah minimum {1}.", [year, now]), "blue"];
	} else {
		[text, color] = [__("Sudah lewat: dipakai untuk gaji periode {0} (riwayat). Gaji sekarang memakai upah minimum {1}.", [year, now]), "gray"];
	}
	frm.dashboard.set_headline(`<span>${text}</span>`, color);
	frm.page.set_indicator(year === now ? __("Berlaku") : year > now ? __("Akan Berlaku") : __("Sudah Lewat"), color);
}

async function render_wages(frm) {
	const $wrapper = frm.fields_dict.wages_html.$wrapper;
	const [provinces, regions] = await Promise.all([
		frappe.xcall(`${PI_WAGE_YEAR}.year_wages`, { year: frm.doc.year }),
		payroll_indonesia.wage_regions(),
	]);
	const esc = frappe.utils.escape_html;
	const money = (v) => format_currency(v, "IDR", 0);
	const rise = (row) => (row && row.increase_percent ? `<span class="pi-wage-rise">+${format_number(row.increase_percent, null, 2)}%</span>` : "");
	const open = (row, label) => `<a href="/app/minimum-wage/${encodeURIComponent(row.name)}" title="${__("Buka detail")}">${esc(label)}</a>`;
	const pencil = (row) => `<a class="pi-wage-action" href="/app/minimum-wage/${encodeURIComponent(row.name)}" title="${__("Detail: SK, tanggal berlaku, catatan")}">${frappe.utils.icon("edit", "sm")}</a>`;
	// the amount as text; for who may edit, a click (or Enter on it) turns it into a box (setup_amounts)
	const amount = (row, bold) =>
		`<span class="pi-wage-amount${bold ? " bold" : ""}${frm._pi_can_edit ? " pi-wage-editable" : ""}"
			data-name="${esc(row.name)}" data-value="${flt(row.amount)}"
			${frm._pi_can_edit ? `tabindex="0" title="${__("Klik untuk mengubah")}"` : ""}>${money(row.amount)}</span>`;

	const body = provinces
		.map((p) => {
			const umk_rows = p.umks
				.map(
					(row) => `<tr class="pi-wage-umk" data-search="${esc((p.province + " " + row.city).toLowerCase())}">
						<td><span class="pi-wage-badge pi-wage-badge-umk">UMK</span>${open(row, row.city)}</td>
						<td class="text-right">${amount(row, false)}</td>
						<td class="text-right">${rise(row)}</td>
						<td class="text-right pi-wage-actions">${pencil(row)}</td>
					</tr>`
				)
				.join("");
			const ump = p.ump
				? `<td><span class="pi-wage-badge pi-wage-badge-ump">UMP</span>${open(p.ump, p.province)}</td>
					<td class="text-right">${amount(p.ump, true)}</td>
					<td class="text-right">${rise(p.ump)}</td>
					<td class="text-right pi-wage-actions">${pencil(p.ump)}</td>`
				: `<td><span class="pi-wage-badge">—</span>${esc(p.province)} <span class="text-muted small">${__("(UMP belum dicatat)")}</span></td><td></td><td></td><td></td>`;
			const search = (p.province + " " + p.umks.map((u) => u.city).join(" ")).toLowerCase();
			return `<tbody class="pi-wage-group" data-search="${esc(search)}"><tr class="pi-wage-ump">${ump}</tr>${umk_rows}</tbody>`;
		})
		.join("");

	const hint = frm._pi_can_edit ? __("Klik nominal untuk mengubah · Enter untuk simpan") : "";
	$wrapper.html(`
		<div class="pi-wage-toolbar">
			<input type="search" class="form-control input-sm pi-wage-search" placeholder="${__("Cari provinsi atau kabupaten/kota")}">
			<span class="text-muted small pi-wage-shown"></span>
			<span class="text-muted small pi-wage-hint">${hint}</span>
			${frm._pi_can_add ? `<button type="button" class="btn btn-primary btn-sm pi-wage-add-toggle">${frappe.utils.icon("add", "sm")} ${__("Tambah Wilayah")}</button>` : ""}
		</div>
		<div class="pi-wage-add hide"></div>
		${
			provinces.length
				? `<table class="table pi-wage-table">
					<thead><tr><th>${__("Wilayah")}</th><th class="text-right">${__("Upah Minimum / Bulan")}</th><th class="text-right">${__("Kenaikan")}</th><th></th></tr></thead>
					${body}
				</table>`
				: `<div class="pi-wage-empty">${__("Belum ada UMP/UMK untuk tahun {0}. Klik Tambah Wilayah.", [frm.doc.year])}</div>`
		}`);

	setup_search(frm, $wrapper);
	setup_amounts(frm, $wrapper);
	setup_add(frm, $wrapper, provinces, regions);
	if (frm._pi_flash) {
		const $row = $wrapper.find(`[data-name="${CSS.escape(frm._pi_flash)}"]`).closest("tr");
		$row.addClass("pi-wage-flash");
		$row.get(0)?.scrollIntoView({ block: "center" });
		frm._pi_flash = null;
	}
}

function setup_search(frm, $wrapper) {
	const $groups = $wrapper.find(".pi-wage-group");
	const $input = $wrapper.find(".pi-wage-search");
	const apply = () => {
		const q = ($input.val() || "").trim().toLowerCase();
		frm._pi_search = q;
		$groups.each((_, g) => {
			const $g = $(g);
			$g.toggle(!q || String($g.data("search")).includes(q));
			// a city searched: its province's UMP and that city only
			const province_hit = $g.find(".pi-wage-ump").text().toLowerCase().includes(q);
			$g.find(".pi-wage-umk").each((_, r) => $(r).toggle(!q || province_hit || String($(r).data("search")).includes(q)));
		});
		$wrapper.find(".pi-wage-shown").text($groups.length ? __("{0} provinsi", [$groups.filter(":visible").length]) : "");
	};
	$input.val(frm._pi_search || "").on("input", apply);
	apply();
}

// an amount clicked (or Enter on it): a box in its place, the number selected; Enter / leaving saves, Esc puts it back;
// saved: the table drawn again, the row lit
function setup_amounts(frm, $wrapper) {
	$wrapper.on("click keydown", ".pi-wage-editable", (e) => {
		if (e.type === "keydown" && e.key !== "Enter") return;
		e.preventDefault();
		edit_amount(frm, $(e.currentTarget));
	});
}

function edit_amount(frm, $text) {
	const original = flt($text.data("value"));
	const name = $text.data("name");
	const $input = $(`<input class="pi-wage-amount-input${$text.hasClass("bold") ? " bold" : ""}" inputmode="decimal">`)
		.val(format_number(original, null, original % 1 ? 2 : 0));
	$text.addClass("hide").after($input);
	payroll_indonesia.live_number($input);
	$input.trigger("focus").trigger("select");
	let done = false;
	const close = () => {
		$input.remove();
		$text.removeClass("hide");
	};
	const save = async () => {
		if (done) return;
		done = true;
		const value = flt($input.val());
		if (!value || value === original) return close();
		$input.prop("disabled", true);
		try {
			await frappe.xcall("frappe.client.set_value", { doctype: "Minimum Wage", name, fieldname: "amount", value });
			frappe.show_alert({ message: __("{0} disimpan: {1}", [name, format_currency(value, "IDR", 0)]), indicator: "green" });
			frm._pi_flash = name;
			await frm.reload_doc();
		} catch (e) {
			// (the reason shown by the server, e.g. a UMK not above its UMP)
			close();
		}
	};
	$input.on("keydown", (e) => {
		if (e.key === "Enter") {
			e.preventDefault();
			save();
		} else if (e.key === "Escape") {
			done = true;
			close();
		}
	});
	$input.on("blur", save);
}

// Tambah Wilayah: Frappe fields in a row, the lists loaded (no typing): the type, every province of Indonesia, its
// regencies / cities (UMK only), the amount (thousands marked as it is typed). A province / city already recorded this
// year is marked "sudah ada": picked, its amount is filled in and Simpan changes it (no second record)
function setup_add(frm, $wrapper, provinces, regions) {
	const $panel = $wrapper.find(".pi-wage-add");
	const existing = {}; // "UMP|province" / "UMK|city" -> record
	for (const p of provinces) {
		if (p.ump) existing[`UMP|${p.province}`] = p.ump;
		for (const u of p.umks) existing[`UMK|${u.city}`] = u;
	}
	$panel.html(`
		<div class="pi-wage-add-row">
			<div class="pi-add-field pi-add-type"></div>
			<div class="pi-add-field pi-add-province"></div>
			<div class="pi-add-field pi-add-city"></div>
			<div class="pi-add-field pi-add-amount"></div>
			<div class="pi-add-buttons">
				<button type="button" class="btn btn-primary btn-sm pi-add-save">${__("Simpan")}</button>
				<button type="button" class="btn btn-default btn-sm pi-add-cancel">${__("Batal")}</button>
			</div>
		</div>
		<div class="small pi-add-note"></div>`);
	const make = (cls, df) =>
		frappe.ui.form.make_control({ parent: $panel.find(cls), df: { ...df, fieldname: cls.slice(1) }, render_input: true, only_input: false });
	const type = make(".pi-add-type", { fieldtype: "Select", label: __("Jenis"), options: "UMP\nUMK" });
	const province = make(".pi-add-province", { fieldtype: "Select", label: __("Provinsi"), options: "" });
	const city = make(".pi-add-city", { fieldtype: "Select", label: __("Kabupaten/Kota"), options: "" });
	// (a plain box, not a Frappe Data field: that one wrote its own value back over the marked-up number)
	$panel.find(".pi-add-amount").html(`
		<label class="pi-add-label">${__("Upah Minimum / Bulan")}</label>
		<input type="text" class="pi-add-amount-input" inputmode="decimal" placeholder="Rp" autocomplete="off">`);
	const amount = { $input: $panel.find(".pi-add-amount-input") };
	payroll_indonesia.live_number(amount.$input);
	type.set_value("UMP");
	const money = (v) => format_currency(v, "IDR", 0);
	const set_options = (control, items, empty) => {
		control.df.options = [{ label: empty, value: "" }, ...items];
		control.set_options();
		control.$input.val("");
	};
	const record = () => {
		const umk = type.$input.val() === "UMK";
		return existing[umk ? `UMK|${city.$input.val()}` : `UMP|${province.$input.val()}`] || null;
	};
	const $note = $panel.find(".pi-add-note");
	const $save = $panel.find(".pi-add-save");
	// the chosen region: recorded already (its amount filled in, Simpan changes it) or new
	const show_state = () => {
		const umk = type.$input.val() === "UMK";
		const found = (umk ? city.$input.val() : province.$input.val()) && record();
		if (found) {
			amount.$input.val(format_number(found.amount, null, found.amount % 1 ? 2 : 0));
			$note.html(`<span class="text-warning">${__("{0} sudah ada ({1}). Ubah nominalnya lalu Simpan untuk merevisi.", [frappe.utils.escape_html(found.name), money(found.amount)])}</span>`);
			$save.text(__("Simpan Perubahan"));
		} else {
			if (amount.$input.data("prefilled")) amount.$input.val("");
			$note.html(`<span class="text-muted">${umk ? __("UMK wajib lebih tinggi dari UMP provinsinya.") : __("Pilih provinsi, lalu isi nominal UMP-nya.")}</span>`);
			$save.text(__("Simpan"));
		}
		amount.$input.data("prefilled", !!found);
	};
	const fill_provinces = () => {
		const umk = type.$input.val() === "UMK";
		const items = regions.provinces.map((p) => ({ value: p, label: !umk && existing[`UMP|${p}`] ? `${p} · ${__("sudah ada")}` : p }));
		set_options(province, items, __("Pilih provinsi"));
		$panel.find(".pi-add-city").toggleClass("hide", !umk);
		fill_cities();
	};
	const fill_cities = () => {
		const chosen = province.$input.val();
		const items = (regions.cities[chosen] || []).map((c) => ({ value: c, label: existing[`UMK|${c}`] ? `${c} · ${__("sudah ada")}` : c }));
		set_options(city, items, chosen ? __("Pilih kabupaten/kota") : __("Pilih provinsi dulu"));
		city.$input.prop("disabled", !chosen);
		show_state();
	};
	type.$input.on("change", fill_provinces);
	province.$input.on("change", fill_cities);
	city.$input.on("change", show_state);
	fill_provinces();
	$wrapper.find(".pi-wage-add-toggle").on("click", () => {
		$panel.toggleClass("hide");
		if (!$panel.hasClass("hide")) province.$input.trigger("focus");
	});
	$panel.find(".pi-add-cancel").on("click", () => $panel.addClass("hide"));
	const save = async () => {
		const wage_type = type.$input.val();
		const values = { province: province.$input.val(), city: wage_type === "UMK" ? city.$input.val() : "", amount: flt(amount.$input.val()) };
		if (!values.province) return frappe.show_alert({ message: __("Pilih provinsinya."), indicator: "orange" });
		if (wage_type === "UMK" && !values.city) return frappe.show_alert({ message: __("Pilih kabupaten/kotanya."), indicator: "orange" });
		if (!values.amount) return frappe.show_alert({ message: __("Isi nominal upah minimumnya."), indicator: "orange" });
		$save.prop("disabled", true);
		try {
			const found = record();
			let name;
			if (found) {
				await frappe.xcall("frappe.client.set_value", { doctype: "Minimum Wage", name: found.name, fieldname: "amount", value: values.amount });
				name = found.name;
				frappe.show_alert({ message: __("{0} direvisi: {1}", [name, money(values.amount)]), indicator: "green" });
			} else {
				const saved = await frappe.xcall("frappe.client.insert", {
					doc: { doctype: "Minimum Wage", wage_type, year: frm.doc.year, effective_from: `${frm.doc.year}-01-01`, ...values },
				});
				name = saved.name;
				frappe.show_alert({ message: __("{0} ditambahkan", [name]), indicator: "green" });
			}
			frm._pi_flash = name;
			frm._pi_search = "";
			await frm.reload_doc();
		} catch (e) {
			$save.prop("disabled", false);
		}
	};
	$save.on("click", save);
	// (a handler returning false would block every key: only Enter acts)
	amount.$input.on("keydown", (e) => {
		if (e.key === "Enter") save();
	});
}
