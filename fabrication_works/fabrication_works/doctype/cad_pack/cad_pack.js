frappe.ui.form.on("CAD Pack", {
	refresh(frm) {
		frm.set_df_property("dispatch_date", "read_only", frm.doc.override_dispatch_date ? 0 : 1);
	},
	override_dispatch_date(frm) {
		frm.set_df_property("dispatch_date", "read_only", frm.doc.override_dispatch_date ? 0 : 1);
	},
});
