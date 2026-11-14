frappe.ui.form.on("Sales Order", {
	refresh(frm) {
		// The Connections "+" for our documents runs the Create buttons below (filled from the order), and shows
		// only where those buttons do: a submitted order of a company that issues CAD Packs.
		frm.custom_make_buttons = Object.assign(frm.custom_make_buttons || {}, {
			"CAD Pack": "CAD Pack",
			"Drawing Confirmation": "Drawing Confirmation",
			"Construction Change Order": "Change Order",
		});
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
			// The Connections panel decided its "+" before these buttons existed (found in the 14 Nov walk):
			// run the same check now, so the "+" shows for our documents.
			const links = frm.dashboard && frm.dashboard.links_area && frm.dashboard.links_area.body;
			if (links) {
				["CAD Pack", "Drawing Confirmation", "Construction Change Order"].forEach((doctype) => {
					if (frm.can_create(doctype)) {
						links.find(`.btn-new[data-doctype="${doctype}"]`).removeClass("hidden");
					}
				});
			}
		});
	},
});
