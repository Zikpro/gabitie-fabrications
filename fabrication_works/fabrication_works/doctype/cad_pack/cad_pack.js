frappe.ui.form.on("CAD Pack", {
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
});
