frappe.ui.form.on("Drawing Confirmation", {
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
			frm.add_custom_button(__("Revise"), () => {
				frappe.confirm(
					__("This cancels this confirmation and its CAD Pack, and creates a new version of each. Continue?"),
					() =>
						frappe
							.call("fabrication_works.fabrication_works.doctype.drawing_confirmation.drawing_confirmation.revise", { name: frm.doc.name })
							.then(({ message }) => frappe.set_route("Form", "Drawing Confirmation", message))
				);
			});
		}
	},
});
