# -*- coding: utf-8 -*-
# Part of Browseinfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models,_

class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    image_128 = fields.Image(string="Image")

    @api.onchange('product_id')
    def _onchange_product_id_warning(self):
        res = super(SaleOrderLine, self)._onchange_product_id_warning()

        if self.product_id:
            product = self.product_id

            name = product.name or ''
            if product.default_code:
                name = f"{name} [{product.default_code}]"
            self.name = ''
        return res

    @api.onchange('product_id')
    def onchange_sake_product_image(self):
    	for product in self:
    		product.image_128 = product.product_id.image_1920


class SaleOrder(models.Model):
    _inherit = "sale.order"

    extra_info_page = fields.Boolean(string="Extra Information",default=True)  # Just to enable visibility if needed
    standard_business_cards = fields.Boolean(string="Standard Business Cards",default=True)
    a4_letterhead = fields.Boolean(string="A4 LetterHead",default=True)
    dl_envelope = fields.Boolean(string="DL Envelope",default=True)
    a4_envelope = fields.Boolean(string="A4 Envelope",default=True)
    a5_flyer = fields.Boolean(string="A5 Flyer",default=True)
    roll_up = fields.Boolean(string="Roll up",default=True)

    def _get_report_name(self):
        self.ensure_one()
        return 'dgz_quotation_template.dgz_report_sale_quotation_document_custom'


