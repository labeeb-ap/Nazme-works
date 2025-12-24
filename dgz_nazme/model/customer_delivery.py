from odoo import models, fields

class CustomerDeliveryHistory(models.Model):
    _name = 'customer.delivery.history'
    _description = 'Customer Delivery History'
    _order = 'id desc'

    name = fields.Char(string="History No.", readonly=True, copy=False, default="New")

    sale_order_id = fields.Many2one('sale.order', string="Sale Order")
    partner_id = fields.Many2one('res.partner', string="Customer")
    date = fields.Date(string="Delivery Date")
    agent_id = fields.Many2one('res.users', string="Delivery Agent")
    picked_customer = fields.Char(string="Picked Customer")
    picking_id = fields.Many2one('stock.picking', string="Stock Picking")
    customer = fields.Many2one('res.partner', string='Customer')
    delivery_date = fields.Datetime(string="Delivery Date", help="Add Delivery date")
    is_courier = fields.Boolean(string="Courier" ,default=False)
    is_direct_customer = fields.Boolean(string="Direct customer" ,default=False)
    is_direct_courier = fields.Boolean(string="Direct courier" ,default=False)

    courier_partner = fields.Char(string='Courier Partner')




    signature = fields.Binary(string="Signature")

    delivery_lines = fields.One2many(
        'customer.delivery.history.line',
        'history_id',
        string="Delivered Products"
    )

    def print_delivery_note(self):
        return self.env.ref(
            'dgz_nazme.action_report_delivery_note_customer'
        ).report_action(self)


class CustomerDeliveryHistoryLine(models.Model):
    _name = 'customer.delivery.history.line'
    _description = 'Delivered Products'

    history_id = fields.Many2one('customer.delivery.history', string="History")

    product_id = fields.Many2one('product.product', string="Product")
    delivered_qty = fields.Float(string="Delivered Quantity")
    box_count = fields.Float(string="Box Count")
    image_128 = fields.Image(string="Image")