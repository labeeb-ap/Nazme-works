from odoo import models, api, fields, _
from datetime import datetime
class ProjectTask(models.Model):
    _inherit = 'project.task'

    current_time=fields.Datetime()
    is_new = fields.Boolean(default=True)
    user_ids_last_modifier_id = fields.Many2one('res.users', string="User IDs Last Modifier", readonly=True, ondelete='set null')

    @api.model
    def create(self, vals):
        if 'user_ids' in vals:
            user_ids = vals.get('user_ids')[0][2]  # Assuming Many2many command list [6, 0, [ids]]
            if len(user_ids) == 1 and self.env.uid in user_ids:
                vals['is_new'] = True
            else:
                vals['is_new'] = False
                vals['current_time'] = datetime.now()
            vals['user_ids_last_modifier_id'] = self.env.uid
        return super(ProjectTask, self).create(vals)

    # @api.model
    # def create(self, vals):
    #     if 'user_ids' in vals:
    #         print('kerunundo')
    #         vals['user_ids_last_modifier_id'] = self.env.uid
    #     return super(ProjectTask, self).create(vals)

    def write(self, vals):
        if 'user_ids' in vals:
            vals['user_ids_last_modifier_id'] = self.env.uid
            # Check if user_ids already exist in the record and compare with new values
            for record in self:
                if record.user_ids and 'user_ids' in vals:
                    existing_user_ids = record.user_ids.ids
                    print(existing_user_ids)
                    new_user_ids = vals.get('user_ids')[0][2]  # Assuming Many2many command list [6, 0, [ids]]
                    print(new_user_ids)
                    if set(new_user_ids) != set(existing_user_ids):
                        vals['is_new'] = False
                        vals['current_time'] = datetime.now()
        elif 'is_new' in vals and vals['is_new'] is False:
            vals['current_time'] = datetime.now()



        return super(ProjectTask, self).write(vals)

    @api.model
    def action_open_task(self, task_id):
        task = self.browse(task_id)
        if self._context.get('force_set_is_new'):
            task.is_new = True
        # return {
        #     'type': 'ir.actions.act_window',
        #     'name': 'Project Task',
        #     'res_model': 'project.task',
        #     'view_mode': 'form',
        #     'res_id': task_id,
        #     'target': 'current',
        # }

