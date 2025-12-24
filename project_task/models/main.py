from odoo import models, api, fields, _
class Project(models.Model):
    _name = 'task.monitor'
    @api.model
    def load_project_tasks(self):
        # Fetch tasks assigned to the current user
        tasks = self.env['project.task'].search([('user_ids', '=', self.env.user.id), ('kanban_state', '!=', 'done'),('kanban_state', '!=', 'blocked')])

        user_tasks = []
        for task in tasks:
            formatted_deadline = task.date_deadline.strftime('%d/%m/%Y') if task.date_deadline else ''
            # user_name = task.user_ids.name
            user_tasks.append({
                'id': task.id,
                'name': task.name or '',
                'project_id': task.project_id.name or '',
                'deadline': formatted_deadline,
                'assigned_by': task.project_id.user_id.name,
            })
        count = len(user_tasks)

        return {
            'user_tasks': user_tasks,
            'count':count
        }


    @api.model
    def load_project(self):
        # Fetch tasks assigned to the current user
        projects = self.env['project.project'].search([('user_id', '=', self.env.user.id),('is_new','=',False)])


        project = []
        for proj in projects:
            project.append({
                'id': proj.id,
                'name': proj.name or '',
                'date_start': proj.date_start or '',
                'date_end': proj.date or '',
            })

        project_count = len(project)

        return {
            'projects': project,
            'count':project_count
        }


    @api.model
    def load_sub_tasks(self):
        current_user = self.env.user
        employee_ids = self.env['hr.employee'].search([('parent_id.user_id', '=', current_user.id)])
        user_ids = employee_ids.mapped('user_id').ids

        # Fetch tasks assigned to these users
        sub_tasks = self.env['project.task'].search([('user_ids', 'in', user_ids),('is_new','=',False)], order='current_time asc')
        user_sub_tasks = []
        for sub_task in sub_tasks:
            assigned_by = self.env['res.users'].browse(sub_task.write_uid.id).name if sub_task.write_uid else ''
            assigned_to = ', '.join(
                user.name for user in sub_task.user_ids if user.id in user_ids)  # Filter assigned users

            user_sub_tasks.append({
                'id': sub_task.id,
                'name': sub_task.name or '',
                'parent_task': sub_task.parent_id.name or '',
                'project_id': sub_task.project_id.name or '',
                'assigned_by': assigned_by,
                'assigned_to': assigned_to,
            })
        count =  len(user_sub_tasks)
        return {'user_sub_tasks': user_sub_tasks,
                'count':count
            }