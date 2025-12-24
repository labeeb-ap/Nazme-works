from odoo import models, api, fields, _
class ProjectTask(models.Model):
    _inherit = 'project.project'

    is_new = fields.Boolean(default=False)

    @api.model
    def action_open_task(self, task_id):
        task = self.browse(task_id)
        if self._context.get('force_set_is_new'):
            task.is_new = True