from odoo import api,fields,models,_

class SaleChecklist(models.Model):
    _inherit = 'sale.order'

    checklist_ids=fields.One2many('sale.checklist','sale_id')
    payment_mode = fields.Many2one(comodel_name='sale.payment.mode',tracking=True)



class Checklist(models.Model):
    _name = 'sale.checklist'

    sale_id=fields.Many2one('sale.order',string="sale id")
    name = fields.Char(string="Checklist Item", required=True)
    is_done = fields.Boolean(string="Done")

class SalePaymentMode(models.Model):
    _name = 'sale.payment.mode'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Sale Payment Mode'

    name = fields.Char(string="Payment Mode", required=True,tracking=True)


class CommissionDetails(models.Model):
    _name = "commission.details"
    _description = "Commission Details"

    sale_order_id = fields.Many2one(
        'sale.order',
        string="Sale Order",
        ondelete='cascade'
    )
    user_id = fields.Many2one(
        comodel_name='res.users',
        string="Salesperson",)
    commission_amount = fields.Float(string="Commision Amount")
    order_date= fields.Datetime(string="Order Date")
    partner_id = fields.Many2one('res.partner', string="Partner")
