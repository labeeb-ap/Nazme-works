from odoo import models,fields,api,_
from odoo.exceptions import ValidationError
import re


class AgencyRegistration(models.Model):
    _name = 'agency.registration'
    _description = 'Agency Registration'

    name = fields.Char('Name', required=True)
    company_name = fields.Char('Company Name', required=True)
    email = fields.Char('Email', required=True)
    contact_number = fields.Char('Contact Number', required=True)
    company_address = fields.Text('Company Address', required=True)

    @api.constrains('email')
    def _check_email(self):
        """ Validate email format """
        email_regex = r'^[\w\.-]+@[\w\.-]+\.\w+$'
        for record in self:
            if record.email and not re.match(email_regex, record.email):
                raise ValidationError(_('Invalid email format: %s') % record.email)

    @api.constrains('contact_number')
    def _check_contact_number(self):
        """ Ensure contact number contains only digits and is of valid length """
        for record in self:
            if record.contact_number and not record.contact_number.isdigit():
                raise ValidationError(_('Contact Number should contain only digits.'))
            if len(record.contact_number) < 8 or len(record.contact_number) > 15:
                raise ValidationError(_('Contact Number should be between 8 and 15 digits long.'))

    def action_create_user(self):
        self.ensure_one()
        group_user = self.env.ref('customwebsite.group_user')  # Reference your defined group
        group_internal_user = self.env.ref('base.group_user')

        user = self.env['res.users'].create({
            'name': self.name,
            'login': self.email,
            'phone': self.contact_number,
            'mobile': self.contact_number,
            'agency_id': self.id,  # Link to agency.registration
            'groups_id': [(6, 0, [group_user.id, group_internal_user.id])],
        })

        return {
            'name': _('Created User'),
            'type': 'ir.actions.act_window',
            'res_model': 'res.users',
            'view_mode': 'form',
            'res_id': user.id,
            'target': 'new',
        }

