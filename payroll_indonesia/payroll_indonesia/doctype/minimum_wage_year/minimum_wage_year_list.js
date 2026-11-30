// Minimum Wage Year list: a row per year, its counts and UMP range; a click anywhere on a row opens the year (its
// UMP and UMK). The columns as plain text (formatters): Frappe makes a value a filter link, so a click on "38"
// filtered the list instead of opening it (user 2026-11-19).
const plain = (text) => `<span>${frappe.utils.escape_html(String(text ?? ""))}</span>`;
const rupiah = (value) => plain(value ? format_currency(value, "IDR", 0) : "");

// a year's status against today: Berlaku (this year), Akan Berlaku (a coming one), Sudah Lewat (an earlier one)
const year_status = (year) => {
	const now = frappe.datetime.str_to_obj(frappe.datetime.get_today()).getFullYear();
	if (year == now) return [__("Berlaku"), "green"];
	return year > now ? [__("Akan Berlaku"), "blue"] : [__("Sudah Lewat"), "gray"];
};

frappe.listview_settings["Minimum Wage Year"] = {
	add_fields: ["year"],
	get_indicator(doc) {
		const [label, color] = year_status(doc.year);
		return [label, color, `year,=,${doc.year}`];
	},
	formatters: {
		ump_count: (value) => plain(cint(value)),
		umk_count: (value) => plain(cint(value)),
		highest_ump: rupiah,
		lowest_ump: rupiah,
		average_ump: rupiah,
	},
};
