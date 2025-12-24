from odoo import fields,api,models,_

class Hrexpensesinherit(models.Model):
    _inherit = 'hr.expense'
    origin=fields.Char('Origin')
    employee_department_id=fields.Many2one('hr.department',string="Department")
    provider_id=fields.Many2one('expense.provider',string="Provider")


class Expensesproviders(models.Model):
    _name = "expense.provider"

    name=fields.Char("Provider Name")
    provider_address=fields.Text(string="Provider Address")