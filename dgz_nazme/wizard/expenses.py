from odoo import fields,models,api,_

class expensesinherit(models.TransientModel):
    _name = 'sale.expenses'

    name=fields.Char(string="Expense Description")
    price=fields.Float(string="Amount")
    ref=fields.Many2one('sale.order',"Customer to invoice")
    date=fields.Date('Expense date')

    def action_save_expenses(self):
        # Create the expense record and link it to the sale order
        for record in self:
            expenses_record=self.env['hr.expense'].create({
                'name': record.name,
                'unit_amount': record.price,
                'origin': record.ref.name,
                'date': record.date,
            })
        return {
            'type': 'ir.actions.act_window',
            'name': 'Sale Expenses',
            'res_model': 'hr.expense',
            'res_id': expenses_record.id,
            'view_mode': 'form',
        }


