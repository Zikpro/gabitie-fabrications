frappe.ui.form.on("Sales Order", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1) return;
		frappe.db.get_value("Company", frm.doc.company, "issues_cad_packs").then(({ message }) => {
			if (!message || !message.issues_cad_packs) return;
			frm.add_custom_button(
				__("CAD Pack"),
				() => {
					frappe.model.open_mapped_doc({
						method: "fabrication_works.api.make_cad_pack",
						frm,
					});
				},
				__("Create")
			);
			frm.add_custom_button(
				__("Change Order"),
				() => {
					frappe.model.open_mapped_doc({
						method: "fabrication_works.fabrication_works.doctype.construction_change_order.construction_change_order.make_from_order",
						frm,
					});
				},
				__("Create")
			);
			frm.add_custom_button(
				__("Drawing Confirmation"),
				() => {
					frappe.model.open_mapped_doc({
						method: "fabrication_works.fabrication_works.doctype.drawing_confirmation.drawing_confirmation.make_from_order",
						frm,
					});
				},
				__("Create")
			);
		});
	},
});
