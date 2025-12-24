
from odoo import models, fields, api

class CustomTaskWizard(models.TransientModel):
    _name = 'custom.task.wizard'
    _description = 'Custom Task Wizard'

    lead_id = fields.Many2one('crm.lead', string="Opportunity", readonly=True)
    activity_type_id = fields.Many2one('mail.activity.type', string='Activity Type', required=True)
    assigned_to = fields.Many2one('res.users', string='Assigned To', required=True)
    assigned_by = fields.Many2one('res.users', string='Assigned By', readonly=True, default=lambda self: self.env.user)
    due_date = fields.Date(string='Due Date', required=True)
    # state = fields.Selection([
    #     ('new', 'New'),
    #     ('progress', 'On Progress'),
    #     ('done', 'Done'),
    #     ('cancel', 'Cancel')
    # ], string='Status', default='none', required=True)
    attachment_ids = fields.Many2many('ir.attachment', string='Attachments')
    note = fields.Html()

    def action_create_task(self):
        self.ensure_one()
        self.env['custom.task'].create({
            'lead_id': self.lead_id.id,
            'activity_type_id': self.activity_type_id.id,
            'assigned_to': self.assigned_to.id,
            'assigned_by': self.assigned_by.id,
            'due_date': self.due_date,
            'state': 'todo',
            'attachment_ids': [(6, 0, self.attachment_ids.ids)],
            'note': self.note,
        })

        return {'type': 'ir.actions.act_window_close'}



    # def action_create_task(self):
    #     self.ensure_one()
    #     new_task = self.env['custom.task'].create({
    #         'lead_id': self.lead_id.id,
    #         'activity_type_id': self.activity_type_id.id,
    #         'assigned_to': self.assigned_to.id,
    #         'assigned_by': self.assigned_by.id,
    #         'due_date': self.due_date,
    #         'state': self.state,
    #         'attachment_ids': [(6, 0, self.attachment_ids.ids)],
    #         'note': self.note,
    #     })
    #
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Tasks by Status',
    #         'res_model': 'custom.task',
    #         'view_mode': 'kanban,tree,form',
    #         'target': 'current',
    #         'domain': [('state', '=', self.state)],
    #     }
