from odoo import fields, models, api, _, http
from odoo.exceptions import ValidationError
from collections import defaultdict


class CreateRFQWizard(models.TransientModel):
    _name = 'create.rfq.wizard'
    _description = 'Create RFQ Wizard'

    delivery_date = fields.Datetime(string="Delivery Date")
    required_product_ids = fields.One2many('create.rfq.wizard.line', 'wizard_id', string="Required Products")
    art_attachment_ids= fields.Many2many(
        'ir.attachment',
        'rfq_art_attachment_ids_rel',
        'art_attachment_id',
        'attachment_id',
        string='Art Attachment'
    )
    art_link=fields.Char('Art Link')
    partner_id=fields.Many2one('res.partner',string="Customer")

    def action_create_rfq_required(self):
        # Group lines by vendor
        vendor_lines = {}
        for line in self.required_product_ids:
            if not line.vendor_id:
                raise ValidationError(_("Please select a vendor for the product '%s'.") % line.product_id.name)
            if line.purchase_qty <= 0:
                raise ValidationError(
                    _("Purchase quantity for product '%s' must be greater than 0.") % line.product_id.display_name)
            if line.unit_price <= 0:
                raise ValidationError(
                    _("Unit price for product '%s' must be greater than 0.") % line.product_id.display_name)

            if line.vendor_id.id not in vendor_lines:
                vendor_lines[line.vendor_id.id] = []
            vendor_lines[line.vendor_id.id].append(line)

        # Create a purchase order for each vendor
        for vendor_id, lines in vendor_lines.items():
            purchase_order = self.env['purchase.order'].create({
                'partner_id': vendor_id,
                'client_id': self.partner_id.id,
                'origin': lines[0].source_document,
                'delivery_date': self.delivery_date,
                'art_attachment_ids': [(6, 0, self.art_attachment_ids.ids)],
                'order_customer_id': self.partner_id.id,
                'art_link': self.art_link,
            })
            for line in lines:
                self.env['purchase.order.line'].create({
                    'order_id': purchase_order.id,
                    'product_id': line.product_id.id,
                    'product_qty': line.purchase_qty,
                    'selling_price': line.selling_price,
                    'ordered_quantity': line.needed_quantity,
                    'image_128': line.image_128,
                    'price_unit': line.unit_price or line.product_id.standard_price,
                })

        # Show notification and close wizard
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _("Success"),
                'message': _("RFQs have been created successfully."),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'}  # Close wizard after notification
            }
        }

    # def action_create_rfq(self):
    #     # Create the RFQ
    #     purchase_order = self.env['purchase.order'].create({
    #         'partner_id': self.vendor_id.id,
    #         'origin': self.source_document,
    #     })
    #     for line in self.required_product_ids:
    #         self.env['purchase.order.line'].create({
    #             'order_id': purchase_order.id,
    #             'product_id': line.product_id.id,
    #             'product_qty': line.needed_quantity,
    #             'price_unit': line.product_id.standard_price,
    #         })
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Request for Quotation',
    #         'res_model': 'purchase.order',
    #         'res_id': purchase_order.id,
    #         'view_mode': 'form',
    #     }


class CreateRFQWizardLine(models.TransientModel):
    _name = 'create.rfq.wizard.line'
    _description = 'Create RFQ Wizard Line'

    wizard_id = fields.Many2one('create.rfq.wizard', string="Wizard", ondelete='cascade')
    product_id = fields.Many2one('product.product', string="Product",)
    ordered_quantity=fields.Float(string="Ordered Quantity")
    image_128 = fields.Image(string="Image")
    available_quantity = fields.Float(string="Available Quantity")
    needed_quantity = fields.Float(string="Ordered Quantity",)
    unit_price=fields.Float("Unit Price")
    selling_price=fields.Float("Selling Price")
    vendor_id = fields.Many2one(
        'res.partner',
        string="Vendor",
        domain="[('supplier_rank', '>', 0)]"
    )
    source_document = fields.Char("Source Document")
    purchase_qty=fields.Float(string="Purchase Qty")

    @api.onchange('product_id')
    def onchange_sake_product_image(self):
    	for product in self:
    		product.image_128 = product.product_id.image_1920
    #
    # def action_create_rfq_required(self):
    #     # Validate that all lines have a vendor assigned
    #     if not self.vendor_id:
    #         raise ValidationError(_("Please select a vendor for the product '%s'.") % self.product_id.name)
    #
    #     # Create the RFQ
    #     purchase_order = self.env['purchase.order'].create({
    #         'partner_id': self.vendor_id.id,
    #         'origin': self.source_document,
    #         'delivery_date': self.wizard_id.delivery_date,
    #     })
    #     # Create the Purchase Order Line
    #     self.env['purchase.order.line'].create({
    #         'order_id': purchase_order.id,
    #         'product_id': self.product_id.id,
    #         'ordered_quantity': self.needed_quantity,
    #         'price_unit': self.unit_price or self.product_id.standard_price,
    #         'product_qty': self.purchase_qty,
    #     })
    #
