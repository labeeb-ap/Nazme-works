from odoo import api, fields, models, _


class SaleOrderCancel(models.TransientModel):
    _name = 'sale.order.cancel'
    _description = 'Sale Order Cancel Wizard'

    reason = fields.Text(string="Cancellation Reason", required=True)
    order_id = fields.Many2one('sale.order', string="Order")

    def action_confirm_cancel(self):
        """Called when user clicks 'Save' in wizard"""
        self.ensure_one()
        order = self.order_id

        # Store reason on sale.order (create a new field if needed)
        order.cancel_reason = self.reason

        # Call normal cancel
        return order._action_cancel()

