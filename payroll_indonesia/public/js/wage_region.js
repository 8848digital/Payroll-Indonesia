// Upah minimum (Minimum Wage, Branch, Employee): the Provinsi / Kabupaten/Kota pickers (the province's cities
// only, a city picked first filling its province) and the note of the upah minimum in force at the place.
frappe.provide("payroll_indonesia");

payroll_indonesia.wage_regions = function () {
	if (!payroll_indonesia._wage_regions) {
		payroll_indonesia._wage_regions = frappe
			.xcall("payroll_indonesia.payroll_indonesia.doctype.minimum_wage.minimum_wage.regions")
			.catch(() => {
				payroll_indonesia._wage_regions = null;
				return { provinces: [], cities: {} };
			});
	}
	return payroll_indonesia._wage_regions;
};

// an Autocomplete's choices (set_df_property alone leaves its open list as it was)
payroll_indonesia.set_choices = function (frm, fieldname, choices) {
	frm.set_df_property(fieldname, "options", choices);
	frm.fields_dict[fieldname]?.set_data?.(choices);
	// (the box as wide as its longest choice, where the site sizes inputs: Auto Trust's form_field_fit)
	window.auto_trust?.fit_form_fields?.(frm);
};

// fields: [province fieldname, city fieldname] on frm
payroll_indonesia.setup_wage_region = async function (frm, province_field, city_field) {
	const data = await payroll_indonesia.wage_regions();
	const all_cities = Object.values(data.cities).flat().sort();
	payroll_indonesia.set_choices(frm, province_field, data.provinces);
	payroll_indonesia.set_choices(frm, city_field, data.cities[frm.doc[province_field]] || all_cities);
	return data;
};

payroll_indonesia.on_wage_province = async function (frm, province_field, city_field) {
	const data = await payroll_indonesia.wage_regions();
	const cities = data.cities[frm.doc[province_field]];
	payroll_indonesia.set_choices(frm, city_field, cities || Object.values(data.cities).flat().sort());
	// a city of another province: cleared
	if (frm.doc[city_field] && cities && !cities.includes(frm.doc[city_field])) frm.set_value(city_field, "");
};

payroll_indonesia.on_wage_city = async function (frm, province_field, city_field) {
	const city = frm.doc[city_field];
	if (!city) return;
	const data = await payroll_indonesia.wage_regions();
	const province = Object.keys(data.cities).find((p) => data.cities[p].includes(city));
	if (province && province !== frm.doc[province_field]) await frm.set_value(province_field, province);
};

payroll_indonesia.format_idr = (amount) => format_currency(amount, "IDR", 0);

// an amount box: thousands marked as it is typed ("3300000" -> "3.300.000", the system's number format), the
// cursor kept in place; flt() reads it back
payroll_indonesia.live_number = function ($input) {
	const { decimal_str, group_sep } = get_number_format_info(get_number_format());
	$input.on("input", function () {
		const from_end = this.value.length - (this.selectionStart ?? this.value.length);
		let [whole, decimals] = this.value.split(decimal_str);
		whole = (whole || "").replace(/\D/g, "").replace(/^0+(?=\d)/, "");
		whole = whole.replace(/\B(?=(\d{3})+(?!\d))/g, group_sep);
		this.value = decimals === undefined ? whole : `${whole}${decimal_str}${decimals.replace(/\D/g, "").slice(0, 2)}`;
		const caret = Math.max(0, this.value.length - from_end);
		this.setSelectionRange(caret, caret);
	});
};

// the upah minimum in force: its name and amount on one line ("UMK Kota Bekasi 2026 · Rp 5.690.753"), the date it
// holds from on hover
payroll_indonesia.wage_text = function (wage) {
	if (!wage) return "";
	const place = wage.wage_type === "UMK" ? wage.city : wage.province;
	const since = __("berlaku sejak {0}", [frappe.datetime.str_to_user(wage.effective_from)]);
	return `<span class="pi-wage-value" title="${since}"><b>${frappe.utils.escape_html(`${wage.wage_type} ${place} ${wage.year}`)}</b> · <b>${payroll_indonesia.format_idr(wage.amount)}</b></span>`;
};

// (the year's UMP / UMK table, Minimum Wage Year: styles injected once, the app having no stylesheet)
if (!document.getElementById("pi-wage-style")) {
	const style = document.createElement("style");
	style.id = "pi-wage-style";
	style.textContent = `
		.pi-wage-toolbar { display: flex; align-items: center; gap: 12px; margin-bottom: 8px; }
		.pi-wage-toolbar .pi-wage-search { max-width: 320px; }
		.pi-wage-table { margin: 0; }
		.pi-wage-table th { color: var(--text-muted); font-weight: 500; font-size: var(--text-sm, 12px); border-top: none; }
		.pi-wage-table td { padding: 6px 8px; vertical-align: middle; white-space: nowrap; }
		.pi-wage-table .pi-wage-group + .pi-wage-group { border-top: 1px solid var(--border-color); }
		.pi-wage-table tr.pi-wage-umk td:first-child { padding-left: 32px; }
		.pi-wage-table tr.pi-wage-umk td { border-top: none; color: var(--text-color); }
		.pi-wage-badge { display: inline-block; min-width: 38px; margin-right: 8px; padding: 0 6px; border-radius: 999px; font-size: 10px; font-weight: 600; line-height: 18px; text-align: center; background: var(--control-bg); color: var(--text-muted); }
		.pi-wage-badge-ump { background: var(--blue-100, #dbeafe); color: var(--blue-700, #1d4ed8); }
		.pi-wage-badge-umk { background: var(--green-100, #dcfce7); color: var(--green-700, #15803d); }
		.pi-wage-rise { color: var(--green-700, #15803d); font-size: var(--text-sm, 12px); }
		.pi-wage-empty { padding: 16px; border: 1px dashed var(--border-color); border-radius: 8px; color: var(--text-muted); text-align: center; }
	`;
	document.head.appendChild(style);
}

if (!document.getElementById("pi-wage-style-actions")) {
	const style = document.createElement("style");
	style.id = "pi-wage-style-actions";
	style.textContent = `
		.pi-wage-toolbar .pi-wage-hint { margin-left: auto; }
		.pi-wage-table .pi-wage-actions { width: 1%; }
		.pi-wage-action { display: inline-flex; align-items: center; margin-left: 8px; padding: 2px 6px; border-radius: 6px; color: var(--text-muted); font-size: var(--text-sm, 12px); cursor: pointer; opacity: 0; }
		.pi-wage-table tr:hover .pi-wage-action { opacity: 1; }
		.pi-wage-action:hover { background: var(--control-bg); color: var(--text-color); text-decoration: none; }
	`;
	document.head.appendChild(style);
}

if (!document.getElementById("pi-wage-style-edit")) {
	const style = document.createElement("style");
	style.id = "pi-wage-style-edit";
	style.textContent = `
		/* an amount as text; editable ones show a pencil cursor and a soft highlight on hover */
		.pi-wage-amount { display: inline-block; padding: 2px 6px; border-radius: 6px; font-variant-numeric: tabular-nums; }
		.pi-wage-amount.bold { font-weight: 600; }
		.pi-wage-editable { cursor: pointer; transition: background 0.12s; }
		.pi-wage-editable:hover, .pi-wage-editable:focus-visible { background: var(--at-sidebar-active-bg, #eef4ff); color: var(--at-sidebar-active-text, #1d4ed8); outline: none; }
		.pi-wage-amount-input { width: 150px; padding: 2px 6px; border: 1px solid var(--at-sidebar-active-bar, #2563eb); border-radius: 6px; background: var(--fg-color, #fff); color: var(--text-color); text-align: right; font-variant-numeric: tabular-nums; outline: none; box-shadow: 0 0 0 3px var(--at-sidebar-active-bg, #dbeafe); }
		.pi-wage-amount-input.bold { font-weight: 600; }
		/* Tambah Wilayah: the fields side by side, their labels above */
		.pi-wage-add { margin-bottom: 12px; padding: 12px 14px 10px; border: 1px solid var(--border-color); border-radius: 10px; background: var(--subtle-fg, #f8f9fa); }
		.pi-wage-add-row { display: grid; grid-template-columns: 150px minmax(0, 1fr) minmax(0, 1fr) 190px auto; align-items: end; gap: 12px; }
		.pi-wage-add-row:has(.pi-add-city.hide) { grid-template-columns: 150px minmax(0, 1fr) 190px auto; }
		.pi-wage-add-row .pi-add-field .frappe-control { margin: 0 !important; }
		.pi-wage-add-row .pi-add-field .form-group { display: block !important; margin: 0 !important; }
		.pi-wage-add-row .pi-add-field .control-label { margin-bottom: 4px; font-size: var(--text-sm, 12px); color: var(--text-muted); white-space: nowrap; }
		.pi-wage-add-row .pi-add-field .help-box { display: none; }
		.pi-wage-add-row .pi-add-field .form-control { background: var(--fg-color, #fff); }
		.pi-wage-add-row .pi-add-label { display: block; margin-bottom: 4px; font-size: var(--text-sm, 12px); color: var(--text-muted); white-space: nowrap; }
		.pi-wage-add-row .pi-add-amount-input { width: 100%; height: var(--input-height, 28px); padding: 0 8px; border: 1px solid transparent; border-radius: var(--border-radius, 6px); background: var(--fg-color, #fff); color: var(--text-color); text-align: right; font-variant-numeric: tabular-nums; outline: none; }
		.pi-wage-add-row .pi-add-amount-input:focus { border-color: var(--at-sidebar-active-bar, #2563eb); box-shadow: 0 0 0 2px var(--at-sidebar-active-bg, #dbeafe); }
		.pi-wage-add-row .pi-add-buttons { display: flex; gap: 6px; }
		.pi-wage-add-row .pi-add-buttons .btn { height: 28px; display: inline-flex; align-items: center; }
		.pi-add-note { margin-top: 8px; }
		.pi-wage-add-toggle { display: inline-flex; align-items: center; gap: 4px; white-space: nowrap; }
		.pi-wage-toolbar .pi-wage-shown, .pi-wage-toolbar .pi-wage-hint { white-space: nowrap; }
		/* Branch / Employee: "Upah minimum berlaku" above, the value on one line under it */
		.pi-wage-note .pi-wage-label { display: block; color: var(--text-muted); font-size: var(--text-sm, 12px); }
		.pi-wage-note .pi-wage-value { display: block; white-space: nowrap; }
		@keyframes pi-wage-flash { from { background: var(--at-sidebar-active-bg, #dbeafe); } to { background: transparent; } }
		.pi-wage-flash td { animation: pi-wage-flash 2.5s ease-out; }
	`;
	document.head.appendChild(style);
}
