from odoo import api,fields,models,_
class Salenherit(models.Model):
    _inherit = 'sale.order'

    attachment_ids = fields.Many2many('ir.attachment', string="Attachments")

    def action_confirm(self):
        res = super().action_confirm()

        for order in self:
            pickings = self.env['stock.picking'].search([('sale_id', '=', order.id)])
            pickings.write({'from_sale_order': True})

        return res