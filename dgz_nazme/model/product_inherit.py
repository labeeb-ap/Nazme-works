from odoo import fields, api, models, _, exceptions
from odoo.exceptions import ValidationError


class productinherit(models.Model):
    _inherit ='product.template'

    extra_price = fields.Integer(
        string="Extra Price",
        help="Enter any additional cost for the product here. This will be added to the product's base price."
    )
    Customer_price = fields.Integer(
        string="Customer Price",
    )
    screen_printing = fields.Boolean(string="Screen Printing")
    uv_printing = fields.Boolean(string="UV Printing")
    laser_engraving = fields.Boolean(string="Laser Engraving")
    debossing=fields.Boolean(string="Debossing")
    embossing=fields.Boolean(string="Embossing")
    embroidery=fields.Boolean(string="Embroidery")
    dtf_printing=fields.Boolean(string="DTF Printing")
    uvdtfPrinting=fields.Boolean(string="UV DTF Printing")
    round_uv=fields.Boolean(string="Round UV")


    def default_get(self, fields_list):
        """ Set default 5% VAT when creating new products """
        res = super(productinherit, self).default_get(fields_list)
        tax_5_percent = self.env['account.tax'].search([('amount', '=', 5), ('type_tax_use', '=', 'sale')], limit=1)
        if tax_5_percent:
            res['taxes_id'] = [(6, 0, tax_5_percent.ids)]
        return res

    @api.onchange('extra_price')
    def _onchange_extra_price(self):
        for record in self:
            # Add the extra_price value to the base price
            record.list_price = (record.list_price or 0.0) + (record.extra_price or 0.0)

    @api.model
    def create(self, vals):
        """ Restrict product creation to Inventory Admins """
        user = self.env.user
        if not user.has_group('stock.group_stock_manager'):
            raise exceptions.AccessError(
                "You do not have permission to create products. Only Inventory Admins can create products."
            )
        return super(productinherit, self).create(vals)

    def write(self, vals):
        """ Restrict product editing to Inventory Admins """
        user = self.env.user
        if not user.has_group('stock.group_stock_manager'):
            raise exceptions.AccessError(
                "You do not have permission to edit products. Only Inventory Admins can edit products."
            )
        return super(productinherit, self).write(vals)
class ProductProductInherit(models.Model):
    _inherit = 'product.product'

    @api.model
    def create(self, vals):
        """ Restrict product creation to Inventory Admins """
        user = self.env.user
        if not user.has_group('stock.group_stock_manager'):
            raise exceptions.AccessError(
                "You do not have permission to create products. Only Inventory Admins can create products."
            )
        return super(ProductProductInherit, self).create(vals)

    def write(self, vals):
        """ Restrict product editing to Inventory Admins """
        user = self.env.user
        if not user.has_group('stock.group_stock_manager'):
            raise exceptions.AccessError(
                "You do not have permission to edit products. Only Inventory Admins can edit products."
            )
        return super(ProductProductInherit, self).write(vals)


class ProductCategory(models.Model):
    _inherit = 'product.category'  # Inherit the existing model

    name = fields.Char(string='Category Name', required=True)
    parent_id = fields.Many2one('product.category', string='Parent Category')

    @api.constrains('name', 'parent_id')
    def _check_unique_category_name_in_parent(self):
        for record in self:
            # Check if there is another category with the same name under the same parent category
            existing_category = self.search([
                ('name', '=', record.name),
                ('parent_id', '=', record.parent_id.id),
                ('id', '!=', record.id)  # Exclude the current record
            ], limit=1)

            if existing_category:
                raise ValidationError('A product category with this name already exists under the selected parent category.')



