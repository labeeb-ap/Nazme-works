from odoo import models,fields, api
from datetime import datetime,timedelta
from odoo.tools import format_date


class CrmLead(models.Model):
    _inherit = 'crm.lead'

    task_ids = fields.One2many('custom.task', 'lead_id', string="Tasks")
    task_count = fields.Integer(string="Task Count", compute='_compute_task_count')

    def create_task(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Create Task',
            'res_model': 'custom.task.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_lead_id': self.id,
                'default_state':'new',
                'default_assigned_by': self.env.user.id,
            },
        }

    def _compute_task_count(self):
        for rec in self:
            rec.task_count = len(rec.task_ids)

    def open_task_form(self):
        self.ensure_one()
        tasks = self.env['custom.task'].search([('lead_id', '=', self.id)])
        if len(tasks) == 1:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Task',
                'res_model': 'custom.task',
                'view_mode': 'form',
                'res_id': tasks.id,
                'target': 'current',  # <-- modal
            }
        elif tasks:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Tasks',
                'res_model': 'custom.task',
                'view_mode': 'tree,form',
                'domain': [('lead_id', '=', self.id)],
                'target': 'current',  # full screen
            }


class CustomTask(models.Model):
    _name = 'custom.task'
    _description = 'Custom Task'

    lead_id = fields.Many2one('crm.lead', string="Opportunity")
    activity_type_id = fields.Many2one('mail.activity.type', string='Activity Type', required=True)
    name=fields.Char(string="Task")
    assigned_to = fields.Many2one('res.users', string='Assigned To', required=True)
    reassigned_to = fields.Many2one('res.users', string='Re Assigned To')
    assigned_by = fields.Many2one(
        'res.users',
        string='Assigned By',
        readonly=True,
        default=lambda self: self.env.user
    )
    due_date = fields.Date(string='Due Date', required=True)
    is_assigned_user = fields.Boolean(compute='_compute_is_assigned_user', store=False)

    @api.depends('assigned_to')
    def _compute_is_assigned_user(self):
        current_user = self.env.user
        for record in self:
            record.is_assigned_user = (record.assigned_to == current_user)

    state = fields.Selection([
        ('todo', 'To Do'),
        ('doing', 'Doing'),
        ('handover', 'Hand over Concern Person'),
        ('cancel', 'Cancel')
    ], string='Status', default='todo', required=True,group_expand='_group_expand_deadline_group')
    attachment_ids = fields.Many2many('ir.attachment', string='Attachments')
    note = fields.Html(sanitize_attributes=False)

    def _group_expand_deadline_group(self, groups, domain, order):
        order = ['todo', 'doing','handover', 'cancel']
        return order

    # @api.model
    # def send_daily_task_report(self):
    #     """Send daily task report to the administrator with task statistics."""
    #     today = fields.Date.today()
    #     print(today,'kkkk')
    #     # Fetch tasks created today
    #     tasks = self.search([('create_date', '>=', today), ('create_date', '<', today + timedelta(days=1))])
    #     print(tasks,'dgz_crm_task')
    #
    #     # Initialize counters
    #     todo_count = len(tasks.filtered(lambda t: t.state == 'todo'))
    #     print(todo_count,'todoo')
    #     doing_count = len(tasks.filtered(lambda t: t.state == 'doing'))
    #     handover_count = len(tasks.filtered(lambda t: t.state == 'handover'))
    #     total_count = len(tasks)
    #
    #
    #     # Calculate handover percentage
    #     handover_percentage = (handover_count / total_count * 100) if total_count > 0 else 0.0
    #     print(handover_percentage,'hand_over')
    #
    #     # Get administrator user (assuming admin is user with ID 2 or has admin rights)
    #     admin_user = self.env['res.users'].search([('groups_id', 'in', self.env.ref('base.group_system').id)], limit=1)
    #
    #     # Prepare email values with hardcoded recipient and subject
    #     email_values = {
    #         'email_to': 'vismayadas2000@gmail.com',  # Hardcoded email address
    #         'subject': 'Task Report Today',  # Hardcoded subject
    #     }
    #
    #     # Render email template
    #     template = self.env.ref('dgz_crm_task.daily_task_report_email_template')
    #     print(template,'tempp')
    #     template.with_context(
    #         todo_count=todo_count,
    #         doing_count=doing_count,
    #         handover_count=handover_count,
    #         total_count=total_count,
    #         handover_percentage=round(handover_percentage, 2),
    #         report_date=format_date(self.env, today)
    #     ).send_mail(self.id, email_values=email_values, force_send=True)

    @api.model
    def send_daily_task_report(self):
        """Send daily task report to the administrator with task statistics per salesperson."""
        today = fields.Date.today()
        # Fetch all users (salespersons)
        salespersons = self.env['res.users'].search([])

        # Prepare data for each salesperson with assigned tasks
        task_data = []
        for salesperson in salespersons:
            # Fetch tasks created today for this salesperson
            tasks = self.search([
                ('assigned_to', '=', salesperson.id),
                ('create_date', '>=', today),
                ('create_date', '<', today + timedelta(days=1))
            ])
            # Initialize counters
            todo_count = len(tasks.filtered(lambda t: t.state == 'todo'))
            doing_count = len(tasks.filtered(lambda t: t.state == 'doing'))
            handover_count = len(tasks.filtered(lambda t: t.state == 'handover'))
            total_count = len(tasks)
            handover_percentage = (handover_count / total_count * 100) if total_count > 0 else 0.0

            # Only include salesperson if they have tasks
            if total_count > 0:
                task_data.append({
                    'name': salesperson.name,
                    'tasks': {
                        'todo': todo_count,
                        'doing': doing_count,
                        'handover': handover_count,
                        'total': total_count,
                        'handover_percentage': round(handover_percentage, 2)
                    }
                })
        # Prepare email values
        email_values = {
            'email_from':'hello@naazme.com',
            'email_to': 'hareesh@naazme.com',
            'subject': 'Task Report Today',
        }
        # Render email template
        template = self.env.ref('dgz_crm_task.daily_task_report_email_template')
        template.with_context(
            task_data=task_data,
            report_date=format_date(self.env, today)
        ).send_mail(self.id, email_values=email_values, force_send=True)