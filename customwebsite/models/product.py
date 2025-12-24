# -*- coding: utf-8 -*-
from odoo import models, fields, api


class customwebsite(models.Model):
    _inherit = 'product.template'

    agency_price = fields.Monetary(string="Agency Price", currency_field="currency_id")
    currency_id = fields.Many2one('res.currency', string="Currency", required=True,
                                  default=lambda self: self.env.company.currency_id)

