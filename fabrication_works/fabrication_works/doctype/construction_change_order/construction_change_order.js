frappe.ui.form.on("Construction Change Order", {
	refresh(frm) {
		if (frm.doc.docstatus === 0 && !frm.is_new()) {
			frm.page.set_primary_action(__("Send to customer"), () => frm.savesubmit());
		}
		if (frm.doc.docstatus === 1) {
			frm.add_custom_button(__("Copy customer link"), () => {
				frappe.utils.copy_to_clipboard(`${window.location.origin}/change-order/${frm.doc.name}`);
			});
		}
		if (frm.doc.status === "Approved" && frm.doc.approval_problem) {
			frm.dashboard.set_headline(__("The customer has approved this, but a follow-up step failed. See Approval Problem, put it right, then Retry."), "red");
			frm.add_custom_button(__("Retry"), () =>
				frappe
					.call("fabrication_works.fabrication_works.doctype.construction_change_order.construction_change_order.retry_approval_steps", { name: frm.doc.name })
					.then(() => frm.reload_doc())
			);
		}
	},
});
