from odoo import models,api,fields

class ProformaPayment(models.TransientModel):
    _name = 'invoice.advance.payment'


    partner_id=fields.Many2one('res.partner',"Customer")
    invoice_payment_amount = fields.Monetary(currency_field='invoice_currency_id',string="Payment Amount", store=True, readonly=False,)
    invoice_currency_id = fields.Many2one('res.currency')
    payment_date = fields.Date(string="Payment Date", default=fields.Date.context_today)
    invoice_communication = fields.Char(string="Memo")
    sale_ref=fields.Char("Sale Reference")

    def confirm_payment(self):
        # Create a new record in the course.cost model
        advance_payment=self.env['account.payment'].create({
            'date': self.payment_date,
            'partner_id': self.partner_id.id,
            'amount': self.invoice_payment_amount,
            'sale_ref': self.sale_ref,
        })
        return {
            'type': 'ir.actions.act_window',
            'name': 'Advance Payment',
            'res_model': 'account.payment',
            'res_id': advance_payment.id,
            'view_mode': 'form',
        }


