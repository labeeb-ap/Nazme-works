from odoo import fields,models,api,_

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    image_128 = fields.Image(string="Image")

    @api.onchange('product_id')
    def description_change(self):
        if self.product_id:
            self.image_128 = self.product_id.image_1920



    @api.model
    def create(self, vals):
        # Check if `product_id` is provided in `vals`
        if 'product_id' in vals:
            product = self.env['product.product'].browse(vals['product_id'])
            # Set the `custom_field` to the product's `description_purchase`
            vals['image_128'] = product.image_1920
        # Call the super to create the record
        return super(AccountMoveLine, self).create(vals)
