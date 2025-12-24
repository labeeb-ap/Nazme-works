from odoo import models, fields, api,_
from odoo.exceptions import ValidationError


class ScheduleDeliveryWizard(models.TransientModel):
    _name = 'schedule.delivery.wizard'
    _description = 'Schedule Delivery Wizard'

    sale_order_id = fields.Many2one('sale.order', string='Sales Order', required=True)
    product_line_ids = fields.One2many(
        'schedule.delivery.wizard.line',
        'wizard_id',
        string='Product Lines',
        readonly=False
    )
    delivery_agent_id=fields.Many2one('res.users',string='Delivery Agent')
    delivery_location=fields.Char(string="Delivery Location")
    delivery_date=fields.Datetime(string="Delivery Date")
    attachment_ids = fields.Many2many(
        'ir.attachment',
        string='Attachments',
        readonly=True,
        help='Attachments from the sale order'
    )
    attachment_url = fields.Char(string="Attachment url")
    location_dest_id = fields.Many2one(
        'stock.location', "Warehouse Location", store=True, readonly=False)
    courier_need_or_not = fields.Selection(
        [('courier_need', 'Need Courier'), ('no_need_courier', 'Not Need ')], string='Courier')
    def action_confirm(self):
        """Confirm the delivery scheduling"""
        # Call the original schedule_delivery logic
        # self.sale_order_id.write({'state': 'delivery_completed'})
        courier_value=""
        if self.courier_need_or_not == 'courier_need':
            courier_value = "Courier need"
        else:
            courier_value = "not"
        collections = self.env['collection.details'].create({
            'partner_id': self.sale_order_id.partner_id.id,
            'delivery_date': self.sale_order_id.delivery_date,
            'origin': self.sale_order_id.name,
            'name': self.sale_order_id.name,
            'collection_agent': self.delivery_agent_id.id,
            'delivery_location': self.delivery_location,
            'customer_phone': self.sale_order_id.order_phone_number,
            'customer_contact_name': self.sale_order_id.order_concern_person,
            'customer_email': self.sale_order_id.order_email_id,
            'customer_contact_phone': self.sale_order_id.order_phone_number,
            'picking_payment_term_id':self.sale_order_id.payment_term_id.id,
            'location_dest_id':self.location_dest_id.id,
            'is_final_delivery': True,
            'courier': courier_value,
            'art_attachment_ids': [(6, 0, self.attachment_ids.ids)],
            'attachment_url': self.attachment_url,
        })
        for line in self.product_line_ids:
            self.env['collection.product.line'].create({
                'collection_id': collections.id,
                'product_id': line.product_id.id,
                'demand_quantity': line.demand_quantity,
                'ordered_quantity': line.required_qty,
                'box_count': line.box_count,
                'image_128': line.image_128,
            })
        for rec in self.sale_order_id.checklist_ids:
            checklist_lines = {
                'collection_id': collections.id,
                'name': rec.name,

            }
            self.env['collection.check'].create(checklist_lines)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _("Success"),
                'message': _("Delivery have been created successfully."),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'}  # Close wizard after notification
            }
        }

class ScheduleDeliveryWizardLine(models.TransientModel):
    _name = 'schedule.delivery.wizard.line'
    _description = 'Schedule Delivery Wizard Line'

    wizard_id = fields.Many2one('schedule.delivery.wizard', string='Wizard')
    product_id = fields.Many2one('product.product', string='Product', readonly=True)
    demand_quantity = fields.Float(string='Demand Quantity',)
    required_qty = fields.Float(string='Required Quantity',)
    box_count = fields.Float(string='Box Count',)
    product_state = fields.Char(string='Product State', readonly=True)
    delivered_quantity = fields.Float(string='Delivered Quantity')
    image_128 = fields.Image(string="Image")

    @api.onchange('product_id')
    def onchange_sake_product_image(self):
    	for product in self:
    		product.image_128 = product.product_id.image_1920

    @api.constrains('demand_quantity', 'delivered_quantity')
    def _check_required_qty(self):
        for line in self:
            delivered = line.delivered_quantity or 0.0
            demand = line.demand_quantity or 0.0
            required = line.required_qty or 0.0

            # Case 1: Delivered quantity exists → check combined quantity
            if delivered > 0:
                if line.delivered_quantity + demand > required:
                    raise ValidationError(
                        "Delivered Quantity + Demand Quantity cannot exceed Required Quantity."
                    )

            # Case 2: No delivered qty → check demand alone
            else:
                if demand > required:
                    raise ValidationError(
                        "Demand Quantity cannot be greater than Required Quantity."
                    )