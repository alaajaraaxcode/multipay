# Copyright (c) 2024, husam hammad and contributors
# For license information, please see license.txt

import frappe
from frappe import _

def execute(filters=None):
    if not filters:
        filters = {}

    # Define columns
    columns = get_columns()

    # Fetch data based on filters
    data = get_data(filters)

    return columns, data

def get_columns():
    return [
        {"label": _("Employee"), "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 200},
        {"label": _("Employee Name"), "fieldname": "employee_name", "fieldtype": "Data", "width": 200},
        {"label": _("Collected Amount"), "fieldname": "collected_amount", "fieldtype": "Currency", "width": 150},
        {"label": _("Customer"), "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 150},
        {"label": _("Posting Date"), "fieldname": "posting_date", "fieldtype": "Date", "width": 120},
        {"label": _("Invoice Number"), "fieldname": "invoice_number", "fieldtype": "Link", "options": "Sales Invoice", "width": 150},
        {"label": _("Invoice Amount"), "fieldname": "invoice_amount", "fieldtype": "Currency", "width": 150},
        {"label": _("Collected Amount (Invoice)"), "fieldname": "collected_amount_invoice", "fieldtype": "Currency", "width": 150},
        {"label": _("Remark"), "fieldname": "remark", "fieldtype": "Data", "width": 350},
    ]

def get_data(filters):
    mpe_conditions = {}
    mpe_conditions["docstatus"] = 1
    if filters.get("employee"):
        mpe_conditions["employee"] = filters["employee"]

    if filters.get("posting_date_from"):
        mpe_conditions["posting_date"] = [">=", filters["posting_date_from"]]
    if filters.get("posting_date_to"):
        mpe_conditions["posting_date"] = ["<=", filters["posting_date_to"]]


    multi_payment_entries = frappe.get_all(
        "Multi Payment Entry",
        fields=["name", "employee", "employee_name", "amount", "posting_date"],
        filters=mpe_conditions
    )
    
    ref_conditions = {"parent": ["in", [mpe.name for mpe in multi_payment_entries]]}
    references = frappe.get_all(
        "Multi Payment Entry Reference",
        fields=["name", "parent", "remarks"],
        filters=ref_conditions
    )

    invoice_conditions = {"parent": ["in", [mpe.name for mpe in multi_payment_entries]]}
    if filters.get("customer"):
        invoice_conditions["customer"] = filters["customer"]

    invoices = frappe.get_all(
        "Invoices",
        fields=["parent", "customer", "reference_name", "grand_total", "outstanding_amount", "paid_amount"],
        filters=invoice_conditions
    )

    data = []
    seen_invoices = set() 

    for mpe in multi_payment_entries:
        data.append({
            "employee": mpe.employee,
            "employee_name": mpe.employee_name,
            "collected_amount": mpe.amount,
            "customer": "",
            "posting_date": "",
            "invoice_number": "",
            "invoice_amount": "",
            "collected_amount_invoice": "",
            "remark": ""

        })

        for ref in references:
            if ref.parent == mpe.name:
                for inv in invoices:
                    if inv.parent == mpe.name and inv.reference_name not in seen_invoices:
                        seen_invoices.add(inv.reference_name) 
                        data.append({
                            "employee": "",  
                            "employee_name": "",
                            "collected_amount": None, 
                            "customer": inv.customer,
                            "posting_date": mpe.posting_date,
                            "invoice_number": inv.reference_name,
                            "invoice_amount": inv.grand_total,
                            "collected_amount_invoice": inv.paid_amount,
                            "remark": ref.remarks

                        })

    return data
