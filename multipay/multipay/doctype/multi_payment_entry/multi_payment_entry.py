# Copyright (c) 2024, husam hammad and contributors
# For license information, please see license.txt


from erpnext.accounts.doctype.sales_invoice.sales_invoice import get_bank_cash_account
from erpnext.accounts.doctype.payment_entry.payment_entry import get_party_details
import frappe
from frappe.model.document import Document
from frappe import _

class MultiPaymentEntry(Document):

    def validate(self):
        # Validate duplicate parties in the references table
        self.validate_duplicate_parties()

        # Validate if any invoices have customers that are not in the references
        self.validate_invoices_parties()

        # Validate total paid amount in invoices
        self.validate_total_paid_amount()

    def validate_duplicate_parties(self):
        """Ensure no duplicate parties in the references table."""
        party_set = set()
        for reference in self.references:
            if reference.party in party_set:
                frappe.throw(f"Party {reference.party} is already added. Please avoid duplicates.")
            party_set.add(reference.party)

    def validate_invoices_parties(self):
        """Ensure all invoices belong to valid customers in the references table."""
        party_set = {reference.party for reference in self.references}
        invoices_to_remove = []
        for invoice in self.invoices:
            if invoice.customer not in party_set:
                invoices_to_remove.append(invoice.name)

        # Remove invoices with invalid customers and notify the user
        if invoices_to_remove:
            for invoice_name in invoices_to_remove:
                self.remove_invoice(invoice_name)
            
    def validate_total_paid_amount(self):
        """Ensure total paid amount in invoices does not exceed the allocated amount."""
        total_paid_amount = sum([invoice.paid_amount for invoice in self.invoices if invoice.paid_amount])

        if total_paid_amount > self.amount:
            frappe.throw(
                _("The total paid amount ({0}) exceeds the allocated amount ({1}). Please adjust the payments.").format(
                    frappe.format_value(total_paid_amount, "Currency"),
                    frappe.format_value(self.amount, "Currency")
                )
            )
        elif total_paid_amount < self.amount:
            frappe.throw(
                _("The total paid amount ({0}) is less than the allocated amount ({1}). Please adjust the payments.").format(
                    frappe.format_value(total_paid_amount, "Currency"),
                    frappe.format_value(self.amount, "Currency")
                )
            )

    def remove_invoice(self, invoice_name):
        """Helper function to remove an invoice by name."""
        self.invoices = [invoice for invoice in self.invoices if invoice.name != invoice_name]

    def on_submit(self):
        """Create single Payment Entry for each customer, with multiple invoice references."""
        customer_invoices_map = self.get_customer_invoices_map()

        # Iterate over each customer and create a single Payment Entry for multiple invoices
        for customer, invoices in customer_invoices_map.items():
            self.create_payment_entry_for_customer(customer, invoices)

    def get_customer_invoices_map(self):
        """Create a mapping of customers to their respective invoices."""
        customer_invoices_map = {}
        
        for row in self.get("invoices"):
            if row.paid_amount and row.paid_amount > 0:
                if row.customer:
                    if row.customer not in customer_invoices_map:
                        customer_invoices_map[row.customer] = []
                    customer_invoices_map[row.customer].append(row)
                else:
                   continue

        return customer_invoices_map

    def create_payment_entry_for_customer(self, customer, invoices):
        if not invoices:
            return

        # Calculate the total paid amount for the specific customer
        paid_amount = sum([invoice.paid_amount for invoice in invoices if invoice.customer == customer])

        if paid_amount == 0:
            frappe.throw(_("No valid paid amounts found for customer {0}").format(customer))

        # Get the posting date from the corresponding reference table row (assuming it is the same for all)
        reference_row = next((row for row in self.references if row.party == customer), None)
        if not reference_row:
            frappe.throw(_("Could not find reference data for customer {0}").format(customer))
        remark = reference_row.remarks
        

        # Get party account details
        party_type = "Customer"
        party_details = get_party_details(self.company, party_type, customer, self.posting_date)

        # Fetch the company bank or cash account (paid_to)
        bank = get_bank_cash_account(self.mode_of_payment, self.company)

        if not bank:
            frappe.throw(_("Please define a default bank or cash account for the company."))
        
        
        # Create the payment entry
        pe = frappe.new_doc("Payment Entry")
        pe.payment_type = "Receive"
        pe.company = self.company
        pe.party_type = party_type
        pe.party = customer
        pe.posting_date = self.posting_date
        pe.mode_of_payment = self.mode_of_payment
        pe.paid_amount = paid_amount
        pe.received_amount = paid_amount
        pe.paid_from = party_details['party_account']
        pe.party_balance = party_details['party_balance']
        pe.account_balance = party_details['account_balance']
        pe.party_bank_account = party_details["party_bank_account"]
        pe.paid_to = bank['account']
        pe.bank_account =party_details["bank_account"]
        pe.reference_no = str(self.reference_no + " \ " + self.employee_name)
        pe.reference_date = self.reference_date
        pe.custom_employee = self.employee
        pe.custom_employee_name = self.employee_name
        pe.custom_remark = remark
        

        # Add invoice references
        for invoice in invoices:
            allocated_amount = min(invoice.paid_amount, invoice.outstanding_amount)
            pe.append("references", {
                "reference_doctype": invoice.reference_type,
                "reference_name": invoice.reference_name,
                "total_amount": invoice.grand_total,
                "outstanding_amount": invoice.outstanding_amount,
                "allocated_amount": allocated_amount
            })

        # Insert and submit the Payment Entry
        pe.insert()
        pe.submit()

        frappe.msgprint(
            _("Payment Entry created for Customer {0} with total Paid Amount {1}").format(
                customer,
                frappe.format_value(paid_amount, "Currency")
            )
        )


    def get_reference_row_for_customer(self, customer):
        """Fetch the reference row from the Multi Payment Entry Reference table for the given customer."""
        for row in self.get("references"):
            if row.party == customer:
                return row
        return None
