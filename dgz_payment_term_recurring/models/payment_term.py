from odoo import models, fields, api
from datetime import timedelta

class AccountMove(models.Model):
    _inherit = 'account.move'

    payment_due_date = fields.Date(
        string='Payment Due Date',
        compute='_compute_payment_due_date',
        store=True,
        help="The date by which the payment is due based on the invoice date and payment terms."
    )
    url=fields.Char()

    @api.depends('invoice_date', 'invoice_payment_term_id')
    def _compute_payment_due_date(self):
        for move in self:
            if move.invoice_date and move.invoice_payment_term_id:
                payment_term_lines = move.invoice_payment_term_id.line_ids
                if payment_term_lines:
                    due_days = payment_term_lines[0].days
                    move.payment_due_date = move.invoice_date + timedelta(days=due_days)
                else:
                    move.payment_due_date = move.invoice_date
            else:
                move.payment_due_date = False

    def send_due_date_reminder(self):
        """Method to send payment due reminder email."""
        today = fields.Date.today()
        for move in self:
            if move.payment_due_date and move.payment_due_date == today and move.state == 'posted' and move.schedule_next_month == False:
                # Generate payment link
                payment_link = move.get_portal_url()
                base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
                full_payment_link = f"{base_url}{payment_link}"
                print(full_payment_link, 'full_payment_link')

                # Store payment link in url field
                move.url = full_payment_link

                template = self.env.ref('dgz_payment_term_recurring.mail_template_payment_due_reminder')
                print(template, 'temp')
                if move.partner_id.email:
                    template.send_mail(move.id, force_send=True,
                                       email_values={
                                           'subject': 'You need to pay the invoice',
                                           'email_to': move.partner_id.email,

                                       },
                                       )

    @api.model
    def cron_send_payment_due_reminders(self):
        """Cron job to send payment due reminders for all eligible invoices."""
        today = fields.Date.today()
        invoices = self.search([
            ('move_type', '=', 'out_invoice'),
            ('state', '=', 'posted'),
            ('payment_due_date', '=', today),
        ])
        print(invoices, 'hhiii')
        if invoices:
            invoices.send_due_date_reminder()