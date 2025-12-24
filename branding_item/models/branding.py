from odoo import fields,models,api,exceptions
from odoo.exceptions import ValidationError

# class Branding_new(models.Model):
#     _name = 'branding.data'
#
#     name=fields.Char(string='Brand Name')
#     brand_amount=fields.Float(string='Amount')
#
#
# class SalesInherit(models.Model):
#     _inherit = 'sale.order.line'
#
#
#     branding_id=fields.Many2one('branding.data',string='Brand')
#     branding_amount=fields.Float(string='Brand Amount')
#     brand_position_id=fields.Many2one('brand.position.data',string='Position')
#     brand_position_amount=fields.Float(string='Amount')
#     new_unit_price=fields.Float(string='Price')
#     hide_prices = fields.Boolean(compute="_compute_hide_prices")
#
#
#
#
#     @api.onchange('product_template_id')
#     def _display_work(self):
#         for i in self:
#             if i.product_template_id:
#                 i.new_unit_price = i.product_template_id.list_price
#             else:
#                 i.new_unit_price = False
#
#     @api.onchange('brand_position_id','product_uom_qty')
#     def calculating_position_amount(self):
#         self.brand_position_amount=(self.brand_position_id.position_amount)/(self.product_uom_qty)
#         self.price_unit = self.new_unit_price + self.brand_position_amount + self.branding_amount
#
#
#
#
#     @api.onchange('branding_id','product_uom_qty','new_unit_price')
#     def calculating_total(self):
#         self.branding_amount=(self.branding_id.brand_amount)/(self.product_uom_qty)
#         self.price_unit =self.new_unit_price + self.brand_position_amount + self.branding_amount
#
#
#     @api.constrains('new_unit_price', 'product_template_id')
#     def _check_new_price_unit(self):
#         user = self.env.user  # Get the current user
#
#         # Check if the user is in the Salesman group but NOT in Sales Manager or Sales User groups
#         if user.has_group("sales_team.group_sale_salesman") and not (
#                 user.has_group("sales_team.group_sale_manager") or
#                 user.has_group("sales_team.group_sale_user")
#         ):
#             for line in self:
#                 if line.new_unit_price < line.product_template_id.list_price:
#                     raise exceptions.ValidationError(
#                         f"The new price ({line.new_unit_price}) cannot be less than the product's list price ({line.product_template_id.list_price})."
#                     )
#
#
#
#
#
#
# class Brand_position(models.Model):
#     _name = 'brand.position.data'
#
#     name=fields.Char(string='Brand Position Name')
#     position_amount=fields.Float(string="Amount")


class SaleInheritt(models.Model):
    _inherit = 'sale.order'
    om_boolean = fields.Boolean('om boolean',compute="_compute_om_boolean")
    # show_chatter = fields.Boolean(default=True)
    #
    # def button(self):
    #     """Toggle the visibility of the Chatter"""
    #     self.ensure_one()
    #     self.show_chatter = not self.show_chatter  # Toggle field
    #
    #     return {
    #         'type': 'ir.actions.client',
    #         'tag': 'reload',
    #     }
    def _compute_om_boolean(self):
        if self.user_has_groups('dgz_nazme.nazme_user_access') and not self.user_has_groups("base.group_system"):
            self.om_boolean = True
        else:
            self.om_boolean = False