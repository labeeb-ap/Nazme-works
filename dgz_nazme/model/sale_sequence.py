# models/sale_order.py
from odoo import models, fields, api

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    seq=fields.Char('seq')

    def _generate_custom_sequence(self, state):
        """
        Generate a custom sequence based on the state.
        :param state: The state of the sale order ('draft' or 'sale')
        :return: The generated sequence (string)
        """
        if state == 'draft':
            return self.env['ir.sequence'].next_by_code('sale.order.draft')
        elif state == 'saleconfirm':
            return self.env['ir.sequence'].next_by_code('sale.order.sale')
        return False

    @api.model
    def create(self, vals):
        """
        Override the create method to set the draft sequence when the order is created.
        """
        if vals.get('state', 'draft') == 'draft' and not vals.get('name'):
            # Generate draft sequence for new orders
            sequence_value = self._generate_custom_sequence('draft')
            vals['name'] = sequence_value
            vals['seq'] = sequence_value  # Use the same value for seq
        return super(SaleOrder, self).create(vals)

    def write(self, vals):
        """
        Override the write method to update the sequence when the state changes to 'sale'.
        """
        for order in self:
            if 'state' in vals:
                new_state = vals['state']
                if new_state == 'saleconfirm' and order.state != 'saleconfirm' and order.is_sales_order != True:
                    # Generate sale sequence when the state changes to 'sale'
                    vals['name'] = self._generate_custom_sequence('saleconfirm')
        return super(SaleOrder, self).write(vals)