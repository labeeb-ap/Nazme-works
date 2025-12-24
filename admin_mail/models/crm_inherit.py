from odoo import models, fields, api
from datetime import datetime, timedelta, date
from collections import defaultdict



class CRMLead(models.Model):
    _inherit = 'crm.lead'

    def get_salesperson_data(self):
        print("Fetching all salesperson data...")

        today = date.today()
        start_of_week = today - timedelta(days=today.weekday())  # Monday of the current week
        start_of_month = today.replace(day=1)  # First day of the current month

        salespersons = self.env["res.users"].search([])  # Get all users
        stages = self.env["crm.stage"].search([])  # Get all CRM stages

        data = []
        for salesperson in salespersons:
            # Leads Count
            today_leads = self.env["crm.lead"].search_count([
                ("user_id", "=", salesperson.id),
                ("create_date", ">=", today),
                ("type", "=", "lead")
            ])
            weekly_leads = self.env["crm.lead"].search_count([
                ("user_id", "=", salesperson.id),
                ("create_date", ">=", start_of_week),
                ("type", "=", "lead")
            ])
            monthly_leads = self.env["crm.lead"].search_count([
                ("user_id", "=", salesperson.id),
                ("create_date", ">=", start_of_month),
                ("type", "=", "lead")
            ])

            # Meetings Count
            today_meetings = self.env["calendar.event"].search_count([
                ("user_id", "=", salesperson.id),
                ("start", ">=", today)
            ])
            weekly_meetings = self.env["calendar.event"].search_count([
                ("user_id", "=", salesperson.id),
                ("start", ">=", start_of_week)
            ])
            monthly_meetings = self.env["calendar.event"].search_count([
                ("user_id", "=", salesperson.id),
                ("start", ">=", start_of_month)
            ])

            # Opportunities Count & Expected Revenue
            today_opportunities = self.env["crm.lead"].search([
                ("user_id", "=", salesperson.id),
                ("create_date", ">=", today),
                ("type", "=", "opportunity")
            ])
            weekly_opportunities = self.env["crm.lead"].search([
                ("user_id", "=", salesperson.id),
                ("create_date", ">=", start_of_week),
                ("type", "=", "opportunity")
            ])
            monthly_opportunities = self.env["crm.lead"].search([
                ("user_id", "=", salesperson.id),
                ("create_date", ">=", start_of_month),
                ("type", "=", "opportunity")
            ])

            today_opportunity_count = len(today_opportunities)
            weekly_opportunity_count = len(weekly_opportunities)
            monthly_opportunity_count = len(monthly_opportunities)

            today_expected_revenue = sum(today_opportunities.mapped("expected_revenue"))
            weekly_expected_revenue = sum(weekly_opportunities.mapped("expected_revenue"))
            monthly_expected_revenue = sum(monthly_opportunities.mapped("expected_revenue"))

            # Sale Orders Count & Revenue
            today_sales = self.env["sale.order"].search([
                ("user_id", "=", salesperson.id),
                ("date_order", ">=", today),
                ("state", "in", ["sale", "done"])
            ])
            weekly_sales = self.env["sale.order"].search([
                ("user_id", "=", salesperson.id),
                ("date_order", ">=", start_of_week),
                ("state", "in", ["sale", "done"])
            ])
            monthly_sales = self.env["sale.order"].search([
                ("user_id", "=", salesperson.id),
                ("date_order", ">=", start_of_month),
                ("state", "in", ["sale", "done"])
            ])

            today_sales_count = len(today_sales)
            weekly_sales_count = len(weekly_sales)
            monthly_sales_count = len(monthly_sales)

            today_sales_revenue = sum(today_sales.mapped("amount_total"))
            weekly_sales_revenue = sum(weekly_sales.mapped("amount_total"))
            monthly_sales_revenue = sum(monthly_sales.mapped("amount_total"))

            # **Opportunities by Stage**
            stage_data = {}
            for stage in stages:
                stage_data[stage.name] = {
                    "today": self.env["crm.lead"].search_count([
                        ("user_id", "=", salesperson.id),
                        ("create_date", ">=", today),
                        ("stage_id", "=", stage.id),
                        ("type", "=", "opportunity"),
                    ]),
                    "weekly": self.env["crm.lead"].search_count([
                        ("user_id", "=", salesperson.id),
                        ("create_date", ">=", start_of_week),
                        ("stage_id", "=", stage.id),
                        ("type", "=", "opportunity"),
                    ]),
                    "monthly": self.env["crm.lead"].search_count([
                        ("user_id", "=", salesperson.id),
                        ("create_date", ">=", start_of_month),
                        ("stage_id", "=", stage.id),
                        ("type", "=", "opportunity"),
                    ])
                }

            data.append({
                "name": salesperson.name,
                "leads": {
                    "today": today_leads,
                    "weekly": weekly_leads,
                    "monthly": monthly_leads,
                },
                "meetings": {
                    "today": today_meetings,
                    "weekly": weekly_meetings,
                    "monthly": monthly_meetings,
                },
                "opportunities": {
                    "today": {"count": today_opportunity_count, "revenue": today_expected_revenue},
                    "weekly": {"count": weekly_opportunity_count, "revenue": weekly_expected_revenue},
                    "monthly": {"count": monthly_opportunity_count, "revenue": monthly_expected_revenue},
                },
                "sales": {
                    "today": {"count": today_sales_count, "revenue": today_sales_revenue},
                    "weekly": {"count": weekly_sales_count, "revenue": weekly_sales_revenue},
                    "monthly": {"count": monthly_sales_count, "revenue": monthly_sales_revenue},
                },
                "opportunities_by_stage": stage_data
            })

        print(data, "Final salesperson data")
        return data

    def action_mail(self):
        template = self.env.ref('admin_mail.business_updates_administrator')
        admin = self.env.ref('base.user_admin')  # Get admin user
        # Fetch salesperson data
        salesperson_data = self.get_salesperson_data()

        if template and admin:
            template.with_context(salesperson_data=salesperson_data).send_mail(admin.id, force_send=True)
