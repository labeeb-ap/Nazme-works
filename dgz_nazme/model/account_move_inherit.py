from odoo import api,fields,_,models
from odoo.exceptions import UserError


class AccountMoveInherit(models.Model):
    _inherit = 'account.move'

    delivery_date=fields.Date("Delivery date")
    delivery_ref=fields.Char("Delivery Reference")
    payment_term_id=fields.Many2one('account.payment.term',string="Payment Terms")
    source_ref=fields.Char("Source ref")
    supplier_copy = fields.Many2many('ir.attachment', string="Vendor Bill")

    def action_print_delivery_note(self):
        picking_ids = self.env['stock.picking'].search([
            ('origin', '=', self.invoice_origin),
            ('picking_type_id.code', '=', 'outgoing'),
            ('from_sale_order', '=', True),
        ])

        if not picking_ids:
            raise UserError("No related Delivery Orders found.")

        return self.env.ref('stock.action_report_delivery').report_action(picking_ids)


    @api.model_create_multi
    def create(self, records):
        """Create account moves and their corresponding lines with the appropriate fields filled."""
        recordset = super(AccountMoveInherit, self).create(records)
        for rec in recordset:
            # Update fields based on related sale order if necessary
            sale_orders = rec.line_ids.mapped('sale_line_ids.order_id')
            if sale_orders:
                sale_order = sale_orders[0]
                # rec.payment_terms = sale_order.payment_term_id.name
                rec.delivery_date = sale_order.delivery_schedule_date
                rec.delivery_ref = sale_order.delivery_ref
                rec.payment_term_id = sale_order.payment_term_id.id
                rec.source_ref = sale_order.name
        return recordset

    # Overriding the action_post method in account.move
    def action_post(self):
        # Call the original action_post method (super)
        res = super(AccountMoveInherit, self).action_post()

        # Iterate through all posted account moves (invoices)
        for move in self:
            # Check if the move is related to a sale order
            if move.invoice_origin:
                # Find the related sale order using the invoice_origin field
                sale_order = self.env['sale.order'].search([('name', '=', move.invoice_origin)], limit=1)
                if sale_order:
                    # Write the payment_reference from account.move into the invoice_number field in sale.order
                    sale_order.invoice_number = move.payment_reference
                    if sale_order.payment_status and sale_order.invoice_number:
                        sale_order.is_payment_info_set = True

        return res

class AccountpaymentInherit(models.Model):

    _inherit = "account.payment"

    sale_ref=fields.Char("Sale ref")