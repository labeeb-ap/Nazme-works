from odoo import models, fields, api
from odoo.exceptions import UserError

class ScheduleDeliveryWizard(models.TransientModel):
    _name = 'delivery.wizard'
    _description = 'Schedule Delivery Wizard'

    product_line_ids = fields.One2many(
        'delivery.wizard.line',
        'wizard_id',
        string="Products"
    )
    customer_name = fields.Many2one(
        'res.partner',
        string='Customer',
        domain=[('customer_rank', '>', 0)],  # Only show customers
        context={'show_address': True, 'show_vat': True}
    )

    delivery_address = fields.Many2one(
        'res.partner',
        string='Delivery Address',
        domain=[('customer_rank', '>', 0)],  # Only show customers
        context={'show_address': True, 'show_vat': True},
        invisible=True  # Optional: if you want to mimic the XML invisible
    )
    sale_order_no= fields.Char(string="Sale Ref")
    shipping_date = fields.Datetime(string="Shipping Date")
    signed_by = fields.Char(string="Signed By")
    signature_delivery = fields.Binary(string="Signature")
    name = fields.Char(string="DN Number")


    def action_print_custom_delivery_note(self):
        self.ensure_one()

        # Get active sale order
        sale = self.env['sale.order'].browse(self.env.context.get('active_id'))

        # Save signature from wizard → sale.order
        if self.signature_delivery:
            sale.signature_sale = self.signature_delivery

        return self.env.ref('dgz_nazme.action_report_delivery_note').report_action(self)

    @api.model
    def default_get(self, fields_list):
        res = super(ScheduleDeliveryWizard, self).default_get(fields_list)

        active_id = self.env.context.get('active_id')
        if active_id:
            sale_order = self.env['sale.order'].browse(active_id)
            res['shipping_date'] = sale_order.delivery_date
            res['signature_delivery'] = sale_order.signature_sale

            if sale_order.name:
                # Extract numbers only (keep leading zeros)
                numeric_part = ''.join(ch for ch in sale_order.name if ch.isdigit())

                # Store clean sale number if you want
                res['clean_sale_number'] = numeric_part

                # Build DN Number
                dn_no = f"DN{numeric_part}"
                res['dn_number'] = dn_no

        return res


class ScheduleDeliveryWizardLine(models.TransientModel):
    _name = 'delivery.wizard.line'
    _description = 'Delivery Wizard Line'

    wizard_id = fields.Many2one('delivery.wizard', string="Wizard")
    product_id = fields.Many2one('product.product', string="Product")
    demand_quantity = fields.Float(string="Demand Quantity")
    required_qty = fields.Float(string="Quantity")

    box_count = fields.Integer(string="Box Count")
    product_status = fields.Char(string="Product State")
    image_128 = fields.Binary(string="Image")