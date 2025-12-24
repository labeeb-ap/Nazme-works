from odoo import fields,api,models,_

class CrmInherit(models.Model):
    _inherit = 'crm.lead'

    partner_id = fields.Many2one(
        'res.partner', string='Customer', check_company=True, index=True, tracking=10,
        domain="[('type', '=', 'contact'), ('company_id', 'in', (False, company_id))]",
        help="Linked partner (optional). Usually created when converting the lead. You can find a partner by its Name, TIN, Email or Internal Reference.")

    order_concern_person= fields.Char("Concern Person")