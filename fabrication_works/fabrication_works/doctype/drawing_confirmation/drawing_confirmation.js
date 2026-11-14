frappe.ui.form.on("Drawing Confirmation", {
	setup(frm) {
		// As the server's before_cancel: an approved Change Order stays on record, so the "cancel all linked
		// documents" dialog must not offer it (found in the 14 Nov UI walk: it hid the real reason).
		frm.ignore_doctypes_on_cancel_all = ["Construction Change Order"];
	},
	refresh(frm) {
		if (frm.doc.docstatus === 0 && !frm.is_new()) {
			frm.page.set_primary_action(__("Send to customer"), () => frm.savesubmit());
		}
		if (frm.doc.docstatus === 1) {
			frm.add_custom_button(__("Copy customer link"), () => {
				frappe.utils.copy_to_clipboard(`${window.location.origin}/drawing-confirmation/${frm.doc.name}`);
			});
		}
		if (frm.doc.docstatus === 1 && frm.doc.status === "Changes requested") {
			// EN 1090: a change to the specification is recorded on a Change Order; Revise is for drawing corrections.
			frm.add_custom_button(__("Raise Change Order"), () => {
				frappe.model.open_mapped_doc({
					method: "fabrication_works.fabrication_works.doctype.construction_change_order.construction_change_order.make_from_confirmation",
					frm,
				});
			});
			frm.add_custom_button(__("Revise"), () => {
				frappe.confirm(
					__("Use Revise only to correct the drawings when the specification is unchanged. If the customer is changing the specification, use Raise Change Order instead. Revise cancels this confirmation and its CAD Pack, and creates a new version of each. Continue?"),
					() =>
						frappe
							.call("fabrication_works.fabrication_works.doctype.drawing_confirmation.drawing_confirmation.revise", { name: frm.doc.name })
							.then(({ message }) => frappe.set_route("Form", "Drawing Confirmation", message))
				);
			});
		}
	},
});
