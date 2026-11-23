frappe.ui.form.on("CAD Pack", {
	setup(frm) {
		// As the server's before_cancel: an approved Change Order stays on record, so the "cancel all linked
		// documents" dialog must not offer it (found in the 14 Nov UI walk: it hid the real reason).
		frm.ignore_doctypes_on_cancel_all = ["Construction Change Order"];
	},
	refresh(frm) {
		frm.set_df_property("dispatch_date", "read_only", frm.doc.override_dispatch_date ? 0 : 1);
	},
	override_dispatch_date(frm) {
		frm.set_df_property("dispatch_date", "read_only", frm.doc.override_dispatch_date ? 0 : 1);
		// Show the worked-out date straight away; the server sets it again on save.
		if (!frm.doc.override_dispatch_date && frm.doc.worked_out_dispatch_date) {
			frm.set_value("dispatch_date", frm.doc.worked_out_dispatch_date);
		}
	},
	item_category(frm) {
		// Choosing a category proposes its drawing requirement; a value staff already chose is kept.
		if (!frm.doc.item_category || frm.doc.drawing_requirement || frm.doc.docstatus !== 0) return;
		frappe.call({
			method: "fabrication_works.api.drawing_requirement_for",
			args: { category: frm.doc.item_category },
			callback: ({ message }) => message && frm.set_value("drawing_requirement", message),
		});
	},
});

// Total Runs and Total Landings follow the tables as rows are added or removed; the server sets them again on save.
function count_rows(frm) {
	frm.set_value("total_runs", (frm.doc.runs || []).length);
	frm.set_value("total_landings", (frm.doc.landings || []).length);
}
frappe.ui.form.on("CAD Pack Run", { runs_add: count_rows, runs_remove: count_rows });
frappe.ui.form.on("CAD Pack Landing", { landings_add: count_rows, landings_remove: count_rows });
