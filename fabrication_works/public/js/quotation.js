frappe.ui.form.on("Quotation", {
	custom_item_category(frm) {
		const category = frm.doc.custom_item_category;
		if (!category || frm.doc.docstatus !== 0) return;
		frappe.db
			.get_value("Item Category - Enquiry", category, [
				"default_fabrication_working_days",
				"default_finishing_working_days",
			])
			.then(({ message }) => {
				// An empty number field reads as 0, so no fabrication days means no defaults are set.
				if (!message || !message.default_fabrication_working_days) return;
				// Choosing a product proposes its figures; the user can still change them.
				frm.set_value("fabrication_working_days", message.default_fabrication_working_days);
				frm.set_value("finishing_working_days", message.default_finishing_working_days);
			});
	},
});
