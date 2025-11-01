// Copyright (c) 2024, husam hammad and contributors
// For license information, please see license.txt

frappe.query_reports["Multi Payment Entry"] = {
	"filters": [
        {
            "fieldname": "employee",
            "label": __("Employee"),
            "fieldtype": "Link",
            "options": "Employee",
            "default": "",
            "reqd": 0
        },
        {
            "fieldname": "customer",
            "label": __("Customer"),
            "fieldtype": "Link",
            "options": "Customer",
            "default": "",
            "reqd": 0
        },
        {
            "fieldname": "posting_date_from",
            "label": __("Posting Date From"),
            "fieldtype": "Date",
            "default": frappe.datetime.add_days(frappe.datetime.nowdate(), -30),
            "reqd": 0
        },
        {
            "fieldname": "posting_date_to",
            "label": __("Posting Date To"),
            "fieldtype": "Date",
            "default": frappe.datetime.nowdate(),
            "reqd": 0
        }
    ]
};
