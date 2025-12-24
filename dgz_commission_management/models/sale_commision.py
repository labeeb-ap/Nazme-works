from odoo import models, fields, api
from datetime import date
import calendar


def get_month_start(self):
    today = fields.Date.today()
    return today.replace(day=1)


def get_month_end(self):
    today = fields.Date.today()
    last_day = calendar.monthrange(today.year, today.month)[1]
    return today.replace(day=last_day)


class SalesCommission(models.Model):
    _name = 'sales.commission'
    _description = 'Sales Commission'
    _order = 'end_date asc'

    salesperson_id = fields.Many2one('res.users', string='Salesperson', required=True)
    target_amount = fields.Float(string='Target Amount', required=True, default=100000.0)
    commission_percentage = fields.Float(string='Commission Percentage', default=0.0, help="Enter as a percentage (e.g., 5 for 5%). If 0, no commission is applied.")
    start_date = fields.Date(string='Start Date', required=True, default=get_month_start)
    end_date = fields.Date(string='End Date', required=True, default=get_month_end)
    remaining_days = fields.Integer(string='Remaining Days', compute='_compute_remaining_days')
    achieved_amount = fields.Float(string='Achieved Amount', compute='_compute_achieved_amount')
    achieved_percentage = fields.Float(string='Achieved Percentage', compute='_compute_achieved_percentage')
    commission_amount = fields.Float(string='Commission Amount', compute='_compute_commission_amount', store=True)
    balance_amount = fields.Float(string='Balance Amount', compute='_compute_balance_amount')
    target_commission = fields.Float(string='Target Commission', compute='_compute_target_commission', store=True)
    is_commission_earned = fields.Boolean(
        string='Commission Earned',
        compute='_compute_is_commission_earned',
        store=False
    )

    @api.depends('target_amount', 'commission_percentage')
    def _compute_target_commission(self):
        for record in self:
            commission_rate = record.commission_percentage / 100 if record.commission_percentage > 0 else 0.0
            record.target_commission = record.target_amount * commission_rate

    @api.depends('target_amount', 'achieved_amount')
    def _compute_balance_amount(self):
        for record in self:
            balance = record.target_amount - record.achieved_amount
            record.balance_amount = balance if balance > 0 else 0.0

    @api.depends('achieved_amount', 'target_amount')
    def _compute_is_commission_earned(self):
        for record in self:
            record.is_commission_earned = record.achieved_amount >= record.target_amount

    @api.depends('end_date')
    def _compute_remaining_days(self):
        for record in self:
            record.remaining_days = (record.end_date - fields.Date.today()).days if record.end_date else 0

    @api.depends('start_date', 'end_date', 'salesperson_id')
    def _compute_achieved_amount(self):
        for record in self:
            invoices = self.env['sale.order'].search([
                ('date_order', '>=', record.start_date),
                ('date_order', '<=', record.end_date),
                ('state', 'in',
                 ['done', 'complete', 'delivery_completed', 'after_qc_completed', 'operation_approved', 'sale']),
                ('user_id', '=', record.salesperson_id.id)
            ])
            total = sum((order.amount_untaxed - (order.commission_amount or 0.0)) for order in invoices)
            record.achieved_amount = total

    @api.depends('achieved_amount', 'end_date', 'commission_percentage')
    def _compute_commission_amount(self):
        for record in self:
            commission_rate = record.commission_percentage / 100 if record.commission_percentage > 0 else 0.0
            record.commission_amount = 0.0
            if record.achieved_amount > 65000 and fields.Date.today() <= record.end_date:
                surplus = record.achieved_amount - 65000
                record.commission_amount = surplus * commission_rate

    @api.depends('achieved_amount', 'target_amount')
    def _compute_achieved_percentage(self):
        for record in self:
            if record.target_amount:
                percentage = (record.achieved_amount / record.target_amount) * 100
                record.achieved_percentage = min(percentage, 100.0)
            else:
                record.achieved_percentage = 0.0

    def action_view_invoices(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Sales Orders',
            'res_model': 'sale.order',
            'view_mode': 'tree,form',
            'domain': [
                ('date_order', '>=', self.start_date),
                ('date_order', '<=', self.end_date),
                ('state', 'in', ['done', 'complete', 'delivery_completed', 'after_qc_completed', 'operation_approved', 'sale']),
                ('user_id', '=', self.salesperson_id.id)
            ],
        }

    @api.model
    def create_monthly_sales_targets(self):
        print("hello")
        today = fields.Date.today()
        start_date = today.replace(day=1)
        last_day = calendar.monthrange(today.year, today.month)[1]
        end_date = today.replace(day=last_day)

        # Calculate the start and end of the previous month
        prev_month = today.replace(day=1)
        if prev_month.month == 1:
            prev_month = prev_month.replace(year=prev_month.year - 1, month=12)
        else:
            prev_month = prev_month.replace(month=prev_month.month - 1)
        prev_last_day = calendar.monthrange(prev_month.year, prev_month.month)[1]
        prev_start_date = prev_month.replace(day=1)
        prev_end_date = prev_month.replace(day=prev_last_day)
        print(prev_start_date,"previous,",prev_end_date)

        salespersons = self.env['res.users'].search([('share', '=', False), ('active', '=', True)])
        for user in salespersons:
            # Check for previous month's balance
            prev_commission = self.search([
                ('salesperson_id', '=', user.id),
                ('start_date', '=', prev_start_date),
                ('end_date', '=', prev_end_date)
            ], limit=1)
            print(prev_commission,"prev_commission")
            balance_to_carry = prev_commission.balance_amount if prev_commission and prev_commission.balance_amount > 0 else 0.0
            print(balance_to_carry,'hhhehhehee')

            # Avoid duplicates
            existing = self.search([
                ('salesperson_id', '=', user.id),
                ('start_date', '=', start_date),
                ('end_date', '=', end_date)
            ])
            if not existing:
                record=self.create({
                    'salesperson_id': user.id,
                    'start_date': start_date,
                    'end_date': end_date,
                    'target_amount': 100000.0 + balance_to_carry,
                })
                print(record,"record")