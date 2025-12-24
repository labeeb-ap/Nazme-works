from odoo import models, fields,api

class CourierAgent(models.Model):
    _name = 'courier.agent'
    _description = 'Courier Agent'
    _inherit = ['mail.thread','mail.activity.mixin']


    name = fields.Char(string="Courier Partner", required=True)
    phone = fields.Char(string="Phone Number")
    email = fields.Char(
        string="Email",
    )
    sale_order_ids=fields.One2many('sale.order','direct_courier_partner_new',string='sale orders')
    sale_order_count=fields.Integer(compute='compute_sale_order_count')

    @api.depends('sale_order_ids')
    def compute_sale_order_count(self):
        self.sale_order_count=len(self.sale_order_ids)




    def action_open_sale_order(self):
        return {
            'name': 'Sale Orders',
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'view_mode': 'tree,form',
            'domain': [('direct_courier_partner_new', '=', self.id)],
            'target': 'current',
        }



