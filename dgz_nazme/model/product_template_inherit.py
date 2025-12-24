from odoo import fields,api,models,_
class ProductTemplateInherit(models.Model):
    _inherit = 'product.template'

    def name_get(self):
        res = []
        for product in self:
            name = product.name or ''
            if product.default_code:
                name = f"{name} [{product.default_code}]"
            res.append((product.id, name))
        return res
class ProductProductInherit(models.Model):
    _inherit = 'product.product'

    def name_get(self):
        res = []
        for product in self:
            name = product.name or ''
            if product.default_code:
                name = f"{name} [{product.default_code}]"
            # If it has variant attributes, append them
            if product.product_template_attribute_value_ids:
                variant = ", ".join(product.product_template_attribute_value_ids.mapped('name'))
                name = f"{name} ({variant})"
            res.append((product.id, name))
        return res