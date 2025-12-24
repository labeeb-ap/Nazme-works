from odoo import fields, models,api
from datetime import datetime
from dateutil.relativedelta import relativedelta


class AccountMove(models.Model):
    _inherit = 'account.move'

    schedule_next_month = fields.Boolean(
        string="Enable Recurring",
        default=False,
        help="If checked, a new record with the same products will be created, confirmed, and an email sent to the customer automatically next month with this field set to False."
    )
    url=fields.Char()

    def _cron_create_recurring_moves(self):
        """
        Cron job to create and confirm new account.move records with product information
        for records with schedule_next_month=True and state='posted'.
        New records will have schedule_next_month=False and trigger an email to the customer.
        """
        # Find all account.move records with schedule_next_month=True and state='posted'
        moves_to_process = self.search([('schedule_next_month', '=', True), ('state', '=', 'posted')])
        print(moves_to_process)

        for move in moves_to_process:
            print(move.name, "name")

            # Prepare invoice line values
            invoice_lines = [
                (0, 0, {
                    'product_id': line.product_id.id if line.product_id else False,
                    'name': line.name,
                    'quantity': line.quantity,
                    'price_unit': line.price_unit,
                    'account_id': line.account_id.id if line.account_id else False,
                    'tax_ids': [(6, 0, line.tax_ids.ids)],
                }) for line in move.invoice_line_ids
            ]

            # Generate payment link
            payment_link = move.get_portal_url()
            base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
            full_payment_link = f"{base_url}{payment_link}"
            print(full_payment_link, 'full_payment_link')

            # Prepare values for the new record
            new_vals = {
                'partner_id': move.partner_id.id if move.partner_id else False,
                'move_type': move.move_type,
                'date': (datetime.strptime(str(move.date), '%Y-%m-%d') + relativedelta(months=1)).date(),
                'journal_id': move.journal_id.id if move.journal_id else False,
                'company_id': move.company_id.id if move.company_id else False,
                'schedule_next_month': False,
                'invoice_line_ids': invoice_lines if invoice_lines else False,
                'url': full_payment_link,  # Set the full payment link here
            }

            # Create the new account.move record
            new_move = self.create(new_vals)

            # Automatically confirm the new invoice
            try:
                new_move.action_post()
            except Exception as e:
                self.env['ir.logging'].create({
                    'name': f"Error posting account move {new_move.name}",
                    'type': 'server',
                    'dbname': self.env.cr.dbname,
                    'level': 'ERROR',
                    'message': str(e),
                    'path': 'account_move.py',
                    'func': '_cron_create_recurring_moves',
                    'line': '1',
                })
                continue  # Skip email sending if posting fails

            # Send email to the customer
            try:
                if new_move.partner_id and new_move.partner_id.email:
                    print(new_move.partner_id.email, "new_move.partner_id.email")

                    template = self.env.ref('dgz_invoice_recurring.mail_template_recurring_invoice')
                    # print(template, 'tempp')
                    template.send_mail(
                        new_move.id,
                        force_send=True,
                        email_values={
                            'subject': 'You need to pay the invoice',
                            'email_to': new_move.partner_id.email,
                            # Replace with new_move.partner_id.email in production
                        },
                    )

            except Exception as e:
                self.env['ir.logging'].create({
                    'name': f"Error sending email for account move {new_move.name}",
                    'type': 'server',
                    'dbname': self.env.cr.dbname,
                    'level': 'ERROR',
                    'message': str(e),
                    'path': 'account_move.py',
                    'func': '_cron_create_recurring_moves',
                    'line': '2',
                })

# class ResPartner(models.Model):
#     _inherit = 'res.partner'
#
#     # @api.model
#     # def create(self, vals):
#     #     if 'name' in vals and isinstance(vals['name'], str):
#     #         vals['name'] = vals['name'].title()
#     #     return super().create(vals)
#     #
#     # def write(self, vals):
#     #     if 'name' in vals and isinstance(vals['name'], str):
#     #         vals['name'] = vals['name'].title()
#     #     return super().write(vals)