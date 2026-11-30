// Minimum Wage: not listed on its own (user 2026-11-19: a list of every region is hard to search): the years are
// (Minimum Wage Year), each opening its UMP / UMK. Opened plainly (the sidebar of old, a breadcrumb) it goes there;
// with filters (a link narrowing it, e.g. one province) it stays.
frappe.listview_settings["Minimum Wage"] = {
	add_fields: ["wage_type", "amount", "increase_percent"],
	onload(listview) {
		const filtered = Object.keys(frappe.route_options || {}).length || (listview.filters || []).length;
		if (!filtered) frappe.set_route("List", "Minimum Wage Year");
	},
	get_indicator(doc) {
		return doc.wage_type === "UMK" ? [__("UMK"), "green", "wage_type,=,UMK"] : [__("UMP"), "blue", "wage_type,=,UMP"];
	},
	formatters: {
		amount: (value) => `<span>${format_currency(value, "IDR", 0)}</span>`,
		increase_percent: (value) => (value ? `<span>${format_number(value, null, 2)}%</span>` : ""),
	},
};
