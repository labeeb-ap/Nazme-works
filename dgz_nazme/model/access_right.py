from odoo import models, fields, api


class Employee(models.Model):
    _inherit = 'hr.employee'

    @api.model
    def create(self, vals):
        """Assigns Sales group as Administrator and removes all other groups if job position is 'Sales Executive'."""
        employee = super(Employee, self).create(vals)
        if 'job_id' in vals:
            employee._update_user_groups()
        return employee

    def write(self, vals):
        """Ensures that Sales Executives have the correct groups when job position is updated."""
        res = super(Employee, self).write(vals)
        if 'job_id' in vals:
            self._update_user_groups()
        return res

    def _update_user_groups(self):
        """Updates user access rights based on job position."""
        sales_exec_position = self.env['hr.job'].search([('name', '=', 'Sales Executive')], limit=1)
        operation_manger = self.env['hr.job'].search([('name', '=', 'Operation Manager')], limit=1)
        delivery_manager = self.env['hr.job'].search([('name', '=', 'Delivery Manager')], limit=1)
        accountant = self.env['hr.job'].search([('name', '=', 'Accountant')], limit=1)
        admin_access = self.env['hr.job'].search([('name', '=', 'Administrator')], limit=1)
        delivery_boy = self.env['hr.job'].search([('name', '=', 'Delivery Boy')], limit=1)
        production_manager = self.env['hr.job'].search([('name', '=', 'Production Manager')], limit=1)
        qc_manager = self.env['hr.job'].search([('name', '=', 'QC Manager')], limit=1)
        qc_employee =self.env['hr.job'].search([('name', '=', 'QC Technician')], limit=1)

        for emp in self:
            if emp.job_id == sales_exec_position and emp.user_id:
                sales_executive_group = self.env.ref('sales_team.group_sale_salesman')
                assets_management_access_admin = self.env.ref('assets_management.assets_management_access_admin')
                mrp_readonly_group = self.env.ref('mrp.group_mrp_user')
                crm_target_user = self.env.ref('crm_target.crm_target_user')
                group_show_special_menu = self.env.ref('dgz_nazme.group_show_special_menu_quotation')
                group_show_special_menu_crm = self.env.ref('naazme_access.group_crm_show')
                # group_show_special_menu_sale = self.env.ref('naazme_access.group_sales_show')
                group_show_special_menu_calender = self.env.ref('naazme_access.group_calendar_show')
                group_show_special_menu_timeoff = self.env.ref('naazme_access.group_timeoff_show')
                group_show_special_menu_expense = self.env.ref('naazme_access.group_expense_show')
                emp.user_id.write({'groups_id': [(5, 0, 0)]})
                emp.user_id.write({
                    'groups_id': [
                    (4, sales_executive_group.id),
                    (4, assets_management_access_admin.id),
                    (4, crm_target_user.id),
                    (4, group_show_special_menu.id),
                    (4, group_show_special_menu_crm.id),
                    # (4, group_show_special_menu_sale.id),
                    (4, group_show_special_menu_timeoff.id),
                    (4, group_show_special_menu_expense.id),
                    (4, group_show_special_menu_calender.id),
                    ]
                })
            elif emp.job_id == delivery_boy:
                group_delivery_boy = self.env.ref('dgz_collection_management.nazme_delivery_user_administrator')
                purchase_user = self.env.ref('purchase.group_purchase_user')
                group_show_special_menu_timeoff = self.env.ref('naazme_access.group_timeoff_show')
                group_show_special_menu_expense = self.env.ref('naazme_access.group_expense_show')
                emp.user_id.write({'groups_id': [(5, 0, 0)]})
                emp.user_id.write({
                    'groups_id': [
                        (4, group_delivery_boy.id),
                        (4, purchase_user.id),
                        (4, group_show_special_menu_timeoff.id),
                        (4, group_show_special_menu_expense.id),
                    ]
                })
            elif emp.job_id == qc_employee:
                group_qc_employee =self.env.ref('sales_team.group_sale_salesman_all_leads')
                qc_manager = self.env.ref('dgz_collection_management.quality_checking_user_access')
                group_show_special_menu_timeoff = self.env.ref('naazme_access.group_timeoff_show')
                group_show_special_menu_expense = self.env.ref('naazme_access.group_expense_show')
                emp.user_id.write({'groups_id': [(5, 0, 0)]})
                emp.user_id.write({
                    'groups_id': [
                        (4, group_qc_employee.id),
                        (4, qc_manager.id),
                        (4, group_show_special_menu_timeoff.id),
                        (4, group_show_special_menu_expense.id),
                    ]
                })


            elif  emp.job_id == operation_manger:
                group_sale_admin = self.env.ref('sales_team.group_sale_salesman_all_leads')
                group_purchase_admin = self.env.ref('purchase.group_purchase_user')
                group_inventory_admin = self.env.ref('stock.group_stock_manager')
                group_mrp_admin = self.env.ref('mrp.group_mrp_manager')
                group_operaion_manager = self.env.ref('dgz_nazme.group_operation_manager')
                group_delivery_manager = self.env.ref('dgz_collection_management.nazme_delivery_user_administrator')
                qc_manager = self.env.ref('dgz_collection_management.quality_checking_administrator')
                art_printing_administrator = self.env.ref('dgz_collection_management.art_printing_administrator')
                assets_management_access_admin = self.env.ref('assets_management.assets_management_access_admin')
                group_show_special_menu_sale = self.env.ref('naazme_access.group_sales_show')
                group_show_special_menu_timeoff = self.env.ref('naazme_access.group_timeoff_show')
                group_show_special_menu_expense = self.env.ref('naazme_access.group_expense_show')
                group_show_special_menu_dashboard = self.env.ref('naazme_access.group_dashboard_show')
                group_show_special_menu_purchase = self.env.ref('naazme_access.group_purchase_show')

                emp.user_id.write({'groups_id': [(5, 0, 0)]})
                emp.user_id.write({
                    'groups_id': [
                        (4, group_sale_admin.id),
                        (4, group_purchase_admin.id),
                        (4, group_inventory_admin.id),
                        (4, group_mrp_admin.id),
                        (4, group_operaion_manager.id),
                        (4, group_delivery_manager.id),
                        (4, qc_manager.id),
                        (4, art_printing_administrator.id),
                        # (4, assets_management_access_admin.id),
                        (4, group_show_special_menu_timeoff.id),
                        (4, group_show_special_menu_expense.id),
                        (4, group_show_special_menu_dashboard.id),
                        (4, group_show_special_menu_sale.id),
                        (4, group_show_special_menu_purchase.id),

                    ]
                })
            elif  emp.job_id == delivery_manager:
                group_delivery_manager = self.env.ref('dgz_collection_management.nazme_delivery_user_administrator')
                group_sale_admin = self.env.ref('sales_team.group_sale_manager')  # Sales
                group_purchase_admin = self.env.ref('purchase.group_purchase_manager')  # Purchase
                group_inventory_admin = self.env.ref('stock.group_stock_manager')  # Inventory
                group_mrp_admin = self.env.ref('mrp.group_mrp_manager')  # Manufacturing
                art_printing_administrator = self.env.ref('dgz_collection_management.art_printing_administrator')
                qc_manager = self.env.ref('dgz_collection_management.quality_checking_administrator')
                assets_management_access_admin = self.env.ref('assets_management.assets_management_access_admin')
                group_show_special_menu_timeoff = self.env.ref('naazme_access.group_timeoff_show')
                group_show_special_menu_expense = self.env.ref('naazme_access.group_expense_show')
                emp.user_id.write({'groups_id': [(5, 0, 0)]})
                emp.user_id.write({
                    'groups_id': [
                        (4, group_delivery_manager.id),
                        (4, group_sale_admin.id),
                        (4, group_purchase_admin.id),
                        (4, group_inventory_admin.id),
                        (4, group_mrp_admin.id),
                        (4, art_printing_administrator.id),
                        (4, qc_manager.id),
                        (4, assets_management_access_admin.id),
                        (4, group_show_special_menu_timeoff.id),
                        (4, group_show_special_menu_expense.id),
                    ]
                })
            elif emp.job_id == qc_manager:
                group_sale_admin = self.env.ref('sales_team.group_sale_salesman_all_leads')
                group_purchase_admin = self.env.ref('purchase.group_purchase_user')
                group_inventory_admin = self.env.ref('stock.group_stock_manager')  # Inventory
                group_mrp_user = self.env.ref('mrp.group_mrp_user')
                art_printing_administrator = self.env.ref('dgz_collection_management.art_printing_administrator')
                qc_manager = self.env.ref('dgz_collection_management.quality_checking_administrator')
                group_show_special_menu_timeoff = self.env.ref('naazme_access.group_timeoff_show')
                group_show_special_menu_expense = self.env.ref('naazme_access.group_expense_show')

                emp.user_id.write({'groups_id': [(5, 0, 0)]})
                emp.user_id.write({
                    'groups_id': [
                        (4, group_sale_admin.id),
                        # (4, group_purchase_admin.id),
                        # (4, group_inventory_admin.id),
                        # (4, group_mrp_user.id),
                        # (4, art_printing_administrator.id),
                        (4, qc_manager.id),
                        (4, group_show_special_menu_timeoff.id),
                        (4, group_show_special_menu_expense.id),
                    ]
                })
            elif emp.job_id == production_manager:
                group_sale_admin = self.env.ref('sales_team.group_sale_salesman_all_leads')
                group_purchase_admin = self.env.ref('purchase.group_purchase_user')
                group_inventory_admin = self.env.ref('stock.group_stock_manager')  # Inventory
                group_mrp_user = self.env.ref('mrp.group_mrp_user')
                art_printing_administrator = self.env.ref('dgz_collection_management.art_printing_administrator')
                emp.user_id.write({'groups_id': [(5, 0, 0)]})
                emp.user_id.write({
                    'groups_id': [
                        (4, group_sale_admin.id),
                        (4, group_purchase_admin.id),
                        (4, group_inventory_admin.id),
                        (4, group_mrp_user.id),
                        (4, art_printing_administrator.id),
                    ]
                })


            elif emp.job_id == accountant:
                group_sale_admin = self.env.ref('sales_team.group_sale_manager')  # Sales
                group_purchase_admin = self.env.ref('purchase.group_purchase_manager')  # Purchase
                group_inventory_admin = self.env.ref('stock.group_stock_manager')  # Inventory
                group_mrp_admin = self.env.ref('mrp.group_mrp_manager')  # Manufacturing
                group_accounting_admin = self.env.ref('account.group_account_manager')  # Accounting
                group_expense_admin = self.env.ref('hr_expense.group_hr_expense_manager')  # Expenses
                assets_management_access_admin = self.env.ref('assets_management.assets_management_access_admin')

                art_printing_administrator = self.env.ref('dgz_collection_management.art_printing_administrator')
                group_show_special_menu = self.env.ref('dgz_nazme.group_show_special_menu_quotation')
                group_show_special_menu_sale = self.env.ref('naazme_access.group_sales_show')
                group_show_special_menu_calender = self.env.ref('naazme_access.group_calendar_show')
                group_show_special_menu_timeoff = self.env.ref('naazme_access.group_timeoff_show')
                group_show_special_menu_expense = self.env.ref('naazme_access.group_expense_show')
                group_show_special_menu_dashboard = self.env.ref('naazme_access.group_dashboard_show')
                group_show_special_menu_inventory = self.env.ref('naazme_access.group_inventory_show')
                group_show_special_menu_purchase = self.env.ref('naazme_access.group_purchase_show')
                group_show_special_menu_accounting = self.env.ref('naazme_access.group_accounting_show')




                emp.user_id.write({'groups_id': [(5, 0, 0)]})
                emp.user_id.write({
                    'groups_id': [
                        (4, group_sale_admin.id),
                        (4, group_purchase_admin.id),
                        (4, group_inventory_admin.id),
                        (4, group_mrp_admin.id),
                        (4, group_accounting_admin.id),
                        (4, group_expense_admin.id),
                        (4, art_printing_administrator.id),
                        (4, group_show_special_menu.id),
                        (4, group_show_special_menu_sale.id),
                        (4, group_show_special_menu_timeoff.id),
                        (4, group_show_special_menu_expense.id),
                        (4, group_show_special_menu_calender.id),
                        (4, group_show_special_menu_dashboard.id),
                        (4, group_show_special_menu_inventory.id),
                        (4, group_show_special_menu_purchase.id),
                        (4, assets_management_access_admin.id),
                        (4, group_show_special_menu_accounting.id),



                    ]
                })
            elif emp.job_id == admin_access:
                # Get the required groups
                group_sale_admin = self.env.ref('sales_team.group_sale_manager')  # Sales
                group_purchase_admin = self.env.ref('purchase.group_purchase_manager')  # Purchase
                group_inventory_admin = self.env.ref('stock.group_stock_manager')  # Inventory
                group_mrp_admin = self.env.ref('mrp.group_mrp_manager')  # Manufacturing
                group_accounting_admin = self.env.ref('account.group_account_manager')  # Accounting
                group_expense_admin = self.env.ref('hr_expense.group_hr_expense_manager')  # Expenses
                group_hr_admin = self.env.ref('hr.group_hr_manager')  # HR
                group_contract_admin = self.env.ref('hr_contract.group_hr_contract_manager')  # Contracts
                group_settings_admin = self.env.ref('base.group_system')  # Settings
                group_operaion_manager = self.env.ref('dgz_nazme.group_operation_manager')
                group_delivery_manager = self.env.ref('dgz_collection_management.nazme_delivery_user_administrator')
                group_crm_target_manager = self.env.ref('crm_target.crm_target_admin')
                quality_checkin_admin = self.env.ref('dgz_collection_management.quality_checking_administrator')
                group_admin_access = self.env.ref('base.group_erp_manager')
                art_printing_administrator = self.env.ref('dgz_collection_management.art_printing_administrator')
                assets_management_access_admin = self.env.ref('assets_management.assets_management_access_admin')
                group_show_special_menu = self.env.ref('dgz_nazme.group_show_special_menu_quotation')
                group_show_special_menu_sale = self.env.ref('naazme_access.group_sales_show')
                group_show_special_menu_calender = self.env.ref('naazme_access.group_calendar_show')
                group_show_special_menu_timeoff = self.env.ref('naazme_access.group_timeoff_show')
                group_show_special_menu_expense = self.env.ref('naazme_access.group_expense_show')
                group_show_special_menu_dashboard = self.env.ref('naazme_access.group_dashboard_show')
                group_show_special_menu_inventory = self.env.ref('naazme_access.group_inventory_show')
                group_show_special_menu_purchase = self.env.ref('naazme_access.group_purchase_show')
                group_show_special_menu_accounting = self.env.ref('naazme_access.group_accounting_show')
                group_show_special_menu_crm = self.env.ref('naazme_access.group_crm_show')
                group_show_special_menu_manufacturing = self.env.ref('naazme_access.group_manufacturing_show')
                group_show_special_menu_employee = self.env.ref('naazme_access.group_employees_show')
                group_show_special_menu_website = self.env.ref('naazme_access.group_website_show')
                group_show_special_menu_contacts = self.env.ref('naazme_access.group_contacts_show')

                emp.user_id.write({'groups_id': [(5, 0, 0)]})

                # Assign all required groups
                emp.user_id.write({
                    'groups_id': [
                        (4, group_sale_admin.id),
                        (4, group_purchase_admin.id),
                        (4, group_inventory_admin.id),
                        (4, group_mrp_admin.id),
                        (4, group_accounting_admin.id),
                        (4, group_expense_admin.id),
                        (4, group_hr_admin.id),
                        (4, group_contract_admin.id),
                        (4, group_settings_admin.id),
                        (4, group_operaion_manager.id),
                        (4, group_delivery_manager.id),
                        (4, group_crm_target_manager.id),
                        (4, quality_checkin_admin.id),
                        (4, group_admin_access.id),
                        (4, art_printing_administrator.id),
                        (4, assets_management_access_admin.id),
                        (4, group_show_special_menu.id),
                        (4, group_show_special_menu_sale.id),
                        (4, group_show_special_menu_timeoff.id),
                        (4, group_show_special_menu_expense.id),
                        (4, group_show_special_menu_calender.id),
                        (4, group_show_special_menu_dashboard.id),
                        (4, group_show_special_menu_inventory.id),
                        (4, group_show_special_menu_purchase.id),
                        (4, group_show_special_menu_accounting.id),
                        (4, group_show_special_menu_crm.id),
                        (4, group_show_special_menu_manufacturing.id),
                        (4, group_show_special_menu_employee.id),
                        (4, group_show_special_menu_website.id),
                        (4, group_show_special_menu_accounting.id),
                        (4, group_show_special_menu_contacts.id),
                    ]
                })


class ResUsers(models.Model):
    _inherit = 'res.users'

    @api.model
    def create(self, vals):
        """Override create method to assign user groups based on job position when a user is created."""
        user = super(ResUsers, self).create(vals)
        # If the user is linked to an employee, update their groups
        if user.employee_ids:
            for employee in user.employee_ids:
                employee._update_user_groups()

        return user