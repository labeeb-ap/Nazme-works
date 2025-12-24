from odoo import models, fields, api

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    user_ids = fields.Many2many('res.users', string="Dismissed Users")

    @api.model
    def get_new_orders(self):
        current_user = self.env.user
        orders = self.search([
            ('state', '=', 'draft'),
            ('user_ids', '!=', current_user.id)
        ])
        return orders.read(['id', 'name'])

    def dismiss_order_for_user(self):
        self.ensure_one()
        if self.env.user.id not in self.user_ids.ids:
            self.user_ids = [(4, self.env.user.id)]
