from odoo import api,fields,models,_


class ScrapInherit(models.Model):
    _inherit = 'stock.scrap'

    def action_create_purchase_order(self):
        self.ensure_one()
        if not self.product_id:
            return

        # Create new purchase order
        purchase_order = self.env['purchase.order'].create({
            'partner_id': self.env['res.partner'].search([('supplier_rank', '>', 0)], limit=1).id,
            'origin': self.name,
            'company_id': self.company_id.id,
        })

        # Create purchase order line
        self.env['purchase.order.line'].create({
            'order_id': purchase_order.id,
            'product_id': self.product_id.id,
            'name': self.product_id.name,
            'product_qty': self.scrap_qty,
            'product_uom': self.product_uom_id.id,
            'price_unit': self.product_id.standard_price,
            'date_planned': fields.Datetime.now(),
        })

        # Return action to open the created purchase order
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.order',
            'view_mode': 'form',
            'res_id': purchase_order.id,
            'target': 'current',
        }