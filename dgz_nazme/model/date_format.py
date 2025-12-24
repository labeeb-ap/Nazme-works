from odoo import fields,api,models

DEFAULT_DATE_FORMAT = '%d/%m/%Y'
class ResLang(models.Model):
    _inherit = 'res.lang'

    date_format = fields.Char(string='Date Format', required=True, default='%d/%m/%Y')

    @api.model
    def update_default_date_format(self):
        # Find all res.lang records and update the date_format field
        languages = self.search([])
        for lang in languages:
            lang.date_format = DEFAULT_DATE_FORMAT
        return True