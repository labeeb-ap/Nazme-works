from odoo import models, fields

class ProductStatus(models.Model):
    _name = 'product.status'
    _description = 'Product Status'

    name = fields.Char(string='Status Name', required=True)
    description = fields.Text(string='Description')