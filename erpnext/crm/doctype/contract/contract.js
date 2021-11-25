// Copyright (c) 2018, Frappe Technologies Pvt. Ltd. and contributors
// For license information, please see license.txt

cur_frm.add_fetch("contract_template", "contract_terms", "contract_terms");
cur_frm.add_fetch("contract_template", "requires_fulfilment", "requires_fulfilment");

// Add fulfilment terms from contract template into contract
frappe.ui.form.on("Contract", {
	load: function(frm) {
		// frm.set_df_property("work_hour_template_detail", "read_only", 1);	
		// $('*[data-fieldname="work_hour_template_detail"]').find('.grid-add-row').hide();
		// if(this.frm.doc.__islocal){
		// 	frm.set_value("work_hour_template","Default Work Hours")
		// }
	},


	setup: function(frm) {

	},



	contract_template: function (frm) {
		// Populate the fulfilment terms table from a contract template, if any
		if (frm.doc.contract_template) {
			frappe.model.with_doc("Contract Template", frm.doc.contract_template, function () {
				var tabletransfer = frappe.model.get_doc("Contract Template", frm.doc.contract_template);

				frm.doc.fulfilment_terms = [];
				$.each(tabletransfer.fulfilment_terms, function (index, row) {
					var d = frm.add_child("fulfilment_terms");
					d.requirement = row.requirement;
					frm.refresh_field("fulfilment_terms");
				});
			});
		}
	},



	custom_work_hour_template: function(frm) {

		if(frm.doc.custom_work_hour_template){
			if(frm.doc.work_hour_template){
			frappe.model.with_doc("Work Hour Template", frm.doc.work_hour_template, function () {
				var tabletransfer = frappe.model.get_doc("Work Hour Template", frm.doc.work_hour_template);
				// console.log(tabletransfer)
				frm.doc.work_hour_template_detail = [];
				$.each(tabletransfer.work_hours, function (index, row) {
					var d = frm.add_child("work_hour_template_detail");
					d.day = row.day;
					d.work_hour_type = row.work_hour_type;
					d.start_time = row.start_time;
					d.time_type = row.time_type;
					d.work_hours = row.work_hours;
					frm.refresh_field("work_hour_template_detail");
				});
			});
			}
			else{
				alert("Template not Selected")
			}
		}
		else{
			frm.doc.work_hour_template_detail = [];
			frm.refresh_field("work_hour_template_detail");

		}


	},


	work_hour_template: function (frm) {
		// Populate the fulfilment terms table from a contract template, if any
		if (frm.doc.work_hour_template) {
			if(frm.doc.custom_work_hour_template){
			frappe.model.with_doc("Work Hour Template", frm.doc.work_hour_template, function () {
				var tabletransfer = frappe.model.get_doc("Work Hour Template", frm.doc.work_hour_template);
				// console.log(tabletransfer)
				frm.doc.work_hour_template_detail = [];
				$.each(tabletransfer.work_hours, function (index, row) {
					var d = frm.add_child("work_hour_template_detail");
					d.day = row.day;
					d.work_hour_type = row.work_hour_type;
					d.start_time = row.start_time;
					d.time_type = row.time_type;
					d.work_hours = row.work_hours;
					frm.refresh_field("work_hour_template_detail");
				});
			});
			}
		}
	},
});


// frappe.ui.form.on('Employee Role', {
// 	before_employee_role_remove:function(frm, doctype, name) {
// 		var row = frappe.get_doc(doctype, name);
// 		var id = row.name
// 		frappe.call({
// 				method: 'erpnext.crm.doctype.contract.contract.remove_user_role',
// 				args: {
// 				"id" : id , 
// 		    },
// 		    callback: function(r) {
// 		        if (r.message) {
// 		        	console.log(" Message : "+ r.message)
// 		        }
// 		    }
// 		});
// 	},
//});