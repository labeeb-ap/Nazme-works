from odoo import models,api,fields,_

class ResUsers(models.Model):
    _inherit = 'res.users'

    agency_id = fields.Many2one('agency.registration', string="Agency")

    def action_show_agency(self):
        self.ensure_one()
        agency = self.agency_id  # Fetch related agency
        if not agency:
            return {'type': 'ir.actions.act_window_close'}

        return {
            'name': _('Related Agency'),
            'type': 'ir.actions.act_window',
            'res_model': 'agency.registration',
            'view_mode': 'tree,form',
            'res_id': agency.id,
            'target': 'current',
        }