from email.policy import default
from itertools import product

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import timedelta
import logging
_logger = logging.getLogger(__name__)


class AssetsAssigned(models.Model):
    _name = 'assets.assigned'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'seq'
    _order = 'create_date desc'

    name = fields.Many2one('res.partner', 'Assigned to', required=True, tracking=True)
    assignment_line_ids = fields.One2many('asset.assignment.line', 'assigned_id', string='Asset Assignment Lines', tracking=True)
    assigned_date = fields.Date('Assigned Date', default=fields.Date.context_today, required=True, tracking=True)
    # location = fields.Many2one('asset.location', 'Location', required=True)
    delivery_location = fields.Char('Location', required=True, tracking=True)
    check_out = fields.Boolean('Check Out', default=False, tracking=True)
    check_in = fields.Boolean('Check In', default=False, tracking=True)
    asset_manager = fields.Many2one('res.users', 'Asset Manager', tracking=True)
    comments = fields.Text('Comments', tracking=True)
    status = fields.Selection([('pending', 'Pending'),('request', 'Request'),('checked_out', 'Checked Out'), ('checked_in', 'Checked In')], string='Status', default = 'pending', tracking=True)
    expected_return_date = fields.Date('Expected Return Date',required=True, tracking=True)
    deposit_amount = fields.Float(string="Deposit Amount", tracking=True)
    return_color = fields.Selection([('past', 'Past Date'),('today', 'Today'),('upcoming', 'Upcoming')],compute="_compute_return_color",store=True, tracking=True)
    return_date = fields.Date(string="Return Date")

    delivery_location_normalized = fields.Char(
        string="Normalized Delivery Location",
        compute="_compute_delivery_location_normalized",
        store=True,
        index=True
    )
    seq = fields.Char(string='Sequence')
    invoice_id = fields.Many2one('account.move', string='Invoice', readonly=True)
    due_payment_reminder = fields.Boolean(
        string="Due Payment Reminder",
        default=False,
    )
    request_boolian = fields.Boolean(string="Is Readonly", default=False)
    user_id = fields.Many2one(
        'res.users',
        string='Salesperson',
        default=lambda self: self.env.user
    )
    location_dest_id = fields.Many2one(
        'stock.location', "Warehouse Location", store=True, readonly=False,required=True)
    # def _compute_user_groups_assets(self):
    #     print("hiii")
    #     current_user = self.env.user
    #     is_user_only = current_user.has_group("assets_management.assets_management_access_user") and \
    #                    not current_user.has_group("assets_management.assets_management_access_admin")
    #     for rec in self:
    #         # If user is asset manager → True (show button)
    #         # If user is asset user only → False (hide button)
    #         rec.request_boolian = not is_user_only
    def request(self):
        for record in self:
            record.status = 'request'
            record.request_boolian = True

    @api.constrains('assignment_line_ids')
    def _check_assignment_line_ids(self):
        for record in self:
            if not record.assignment_line_ids:
                raise ValidationError(_("You must add at least one product to the asset assignment lines."))


    @api.model_create_multi
    def create(self, vals_list):
        # Iterate over each vals dictionary in vals_list
        for vals in vals_list:
            # Assign sequence if seq is not provided or is 'New'
            if not vals.get('seq') or vals['seq'] == 'New':
                vals['seq'] = self.env['ir.sequence'].next_by_code('asset_name') or 'New'

        # Call the parent create method
        records = super(AssetsAssigned, self).create(vals_list)

        # # Update product assignments
        # for record in records:
        #     products_to_assign = record.mapped('assignment_line_ids.product_id') | record.mapped(
        #         'assignment_line_ids.optional_product_ids')
            # self._update_product_assignments(record, products_to_assign)

        return records

    @api.depends('delivery_location')
    def _compute_delivery_location_normalized(self):
        for record in self:
            record.delivery_location_normalized = (record.delivery_location or '').strip().lower()

    @api.depends('expected_return_date')
    def _compute_return_color(self):
        today = fields.Date.today()
        for rec in self:
            if rec.expected_return_date:
                if rec.expected_return_date < today:
                    rec.return_color = 'past'
                elif rec.expected_return_date == today:
                    rec.return_color = 'today'
                else:
                    rec.return_color = 'upcoming'
            else:
                rec.return_color = False

    def write(self, vals):
        # Track the old products before the update
        old_products = self.mapped('assignment_line_ids.product_id')
        res = super(AssetsAssigned, self).write(vals)

        # Track the new products after the update
        new_products = self.mapped('assignment_line_ids.product_id')
        unassigned_products = old_products - new_products
        if unassigned_products:
            unassigned_products.write({'assigned_to': False})

        # self._update_product_assignments(self, new_products)

        return res

    # def _update_product_assignments(self, record, products):
    #     for product in products:
    #         if product.assigned_to and product.assigned_to.id != record.name.id or product.current_status == 'retired':
    #             if product.default_code and product.assigned_to.name:
    #                 raise ValidationError(_('[%s] %s is already assigned to %s.') % (product.default_code, product.name, product.assigned_to.name))
    #             elif product.current_status == 'retired':
    #                 raise ValidationError(_('[%s] %s is already set to Retired.') % (product.default_code, product.name))
    #             else:
    #                 raise ValidationError(_('%s is already assigned to %s.') % (product.name, product.assigned_to.name))
    #
    #         product.sudo().write({'assigned_to': record.name.id})

    def unlink(self):
        for record in self:
            # Collect all products, including main and optional
            products = record.mapped('assignment_line_ids.product_id')
            if products:
                products.write({'assigned_to': False})

        return super(AssetsAssigned, self).unlink()


    def check_out_mail(self):
        for record in self:
            mail_template = self.env.ref('assets_management.check_out_email_template')
            mail_template.send_mail(self.id, force_send=True)

            record.check_out = False
            record.check_in = True
            record.status = 'checked_out'
            stock_picking_model = self.env['stock.picking']
            stock_move_model = self.env['stock.move']
            picking_type = self.env.ref('stock.picking_type_out')  # Delivery Orders
            location_src = self.location_dest_id  # Company Internal
            location_dest = self.env.ref('stock.stock_location_customers')  # Customers
            for order in self:
                picking = stock_picking_model.create({
                    'partner_id': order.name.id,
                    'picking_type_id': picking_type.id,
                    'origin': order.seq,
                    'location_id': location_src.id,
                    'location_dest_id': location_dest.id,
                    'from_sale_order': True,
                })
                # Step 2: Create Moves
                for line in order.assignment_line_ids:
                    product_variant = line.product_id.product_variant_id
                    stock_move_model.create({
                        'picking_id': picking.id,
                        'name': product_variant.display_name,
                        'product_id': product_variant.id,
                        'product_uom_qty': line.quantity,
                        # 'product_uom': line.product_uom.id,
                        'location_id': location_src.id,
                        'location_dest_id': location_dest.id,
                        'quantity_done': line.quantity,
                    })
                # Step 3: Confirm → Assign → Validate the Picking (This reduces stock)
                picking.action_confirm()
                picking.action_assign()
                picking.action_set_quantities_to_reservation()
                picking.button_validate()

            # # Decrease stock quantity
            # for line in record.assignment_line_ids:
            #     if line.product_id:
            #         product = line.product_id.product_variant_id  # Get actual stockable product
            #         location = self.env.ref('stock.stock_location_stock')  # Main stock location
            #         quant = self.env['stock.quant'].sudo().search([
            #             ('product_id', '=', product.id),
            #             ('location_id', '=', location.id)
            #         ], limit=1)
            #
            #         if quant:
            #             quant.sudo().write({'quantity': quant.quantity - line.quantity})  # Reduce stock

    def check_in_mail(self):
        for record in self:
            today = fields.Date.today()
            mail_template = self.env.ref('assets_management.check_in_email_template')
            mail_template.send_mail(self.id, force_send=True)

            record.check_out = True
            record.check_in = True
            record.return_date = fields.Date.today()
            record.status = 'checked_in'
            stock_picking_model = self.env['stock.picking']
            stock_move_model = self.env['stock.move']
            picking_type_in = self.env.ref('stock.picking_type_in')  # Receipts
            location_src = self.env.ref('stock.stock_location_customers')  # Customers
            location_dest = self.location_dest_id  # Company Internal

            for order in self:
                # Create incoming picking
                picking = stock_picking_model.create({
                    'partner_id': order.name.id,
                    'picking_type_id': picking_type_in.id,
                    'origin': f"Return-{order.seq}",
                    'location_id': location_src.id,
                    'location_dest_id': location_dest.id,
                    'from_sale_order': True,
                })

                # Create incoming moves
                for line in order.assignment_line_ids:
                    product_variant = line.product_id.product_variant_id
                    stock_move_model.create({
                        'picking_id': picking.id,
                        'name': product_variant.display_name,
                        'product_id': product_variant.id,
                        'product_uom_qty': line.quantity,
                        'location_id': location_src.id,
                        'location_dest_id': location_dest.id,
                        'quantity_done': line.quantity,
                    })

                # Confirm and validate the return picking
                picking.action_confirm()
                picking.action_assign()
                picking.action_set_quantities_to_reservation()
                picking.button_validate()

            # # Increase stock quantity
            # for line in record.assignment_line_ids:
            #     if line.product_id:
            #         product = line.product_id.product_variant_id  # Get actual stockable product
            #         location = self.env.ref('stock.stock_location_stock')  # Main stock location
            #         quant = self.env['stock.quant'].search([
            #             ('product_id', '=', product.id),
            #             ('location_id', '=', location.id)
            #         ], limit=1)
            #
            #         if quant:
            #             quant.sudo().write({'quantity': quant.quantity + line.quantity})  # Add stock
            #             line.write({'return_date': fields.Date.today()})
            #         else:
            #             self.env['stock.quant'].sudo().create({
            #                 'product_id': product.id,
            #                 'location_id': location.id,
            #                 'quantity': 1
            #             })  # Create new stock entry if not exists

            # Unassign products from user
            products = record.mapped('assignment_line_ids.product_id')
            if products:
                products.write({'assigned_to': False})
            record.assignment_line_ids.write({'return_date': today})

    def pending(self):
        for record in self:
            record.status = 'pending'
            record.check_in = False
            record.request_boolian = False

            products = record.mapped('assignment_line_ids.product_id')
            if products:
                products.write({'assigned_to': record.name})

    def cron_check_asset_assignments(self, _logger=None):
        """Method called by a scheduled action to send email notifications:
           - If a checked-out asset is overdue (i.e. expected_return_date is today or passed),
             send an overdue notification.
           - If the asset is not yet overdue but the expected_return_date is in 2 days,
             send a reminder.
        """
        today = fields.Date.today()

        # -------------------------
        # 1. Send Overdue Notification
        # -------------------------
        # Find assignments that are still checked out and whose expected return date is today or in the past.
        overdue_records = self.search([
            ('status','=','checked_out'),
            ('status', '!=', 'checked_in'),
            ('expected_return_date', '<=', today)
        ])
        print(overdue_records, "overdue_records records")
        for record in overdue_records:
            # Check if an asset manager is set and if that manager has an email.
            if record.asset_manager and record.asset_manager.login:
                print(record.asset_manager.login,"record.asset_manager.login")
                template = self.env.ref('assets_management.asset_overdue_email_templats', raise_if_not_found=False)
                if template:
                    k=template.send_mail(record.id, force_send=True)
                    print(k,"k")
                else:
                    _logger.warning("Overdue email template not found for record ID %s", record.id)

        # -------------------------
        # 2. Send Reminder Notification
        # -------------------------
        # For example, send a reminder 2 days before the expected return date.
        reminder_date = (fields.Date.from_string(today) + timedelta(days=2)).isoformat()
        reminder_records = self.search([
            ('status', '=', 'checked_out'),
            ('status', '!=', 'checked_in'),
            ('expected_return_date', '=', reminder_date)
        ])
        print(reminder_records,"reminder records")
        for record in reminder_records:
            if record.asset_manager and record.asset_manager.partner_id.email:
                template = self.env.ref('assets_management.asset_reminder_email_template', raise_if_not_found=False)
                if template:
                    template.send_mail(record.id, force_send=True)
                else:
                    _logger.warning("Reminder email template not found for record ID %s", record.id)



    def find_overdue_check_out_records(self):
        """Find records that are checked out and not checked in by the expected return date."""
        today = fields.Date.today()
        overdue_records = self.search([
                     ('status', '=', 'checked_out'),
                     ('status', '!=', 'checked_in'),
                     ('expected_return_date', '<=', today),
                     ('invoice_id', '=', False)  # Only include records without an invoice
        ])
        overdue_records.write({'due_payment_reminder': True})
        return overdue_records

    def create_overdue_invoices(self):
        """Create and confirm invoices for overdue check-out records, then access the final invoice number."""
        journal = self.env['account.journal'].search([('type', '=', 'sale')], limit=1)
        overdue_records = self.find_overdue_check_out_records()
        created_invoices = []


        for record in overdue_records:
            if record.due_payment_reminder != True:
                invoice_rec = self.env['account.move'].create({
                    'move_type': 'out_invoice',
                    'partner_id': record.name.id,
                    'journal_id': journal.id,
                    'name': '/',  # Temporary name; real one is assigned on posting
                    'state': 'draft',
                    'parnter_name': record.name.name,
                    'return_date':record.expected_return_date,
                    'origin':record.seq,
                })

                for line in record.assignment_line_ids:
                    product_template = line.product_id
                    product_variant = self.env['product.product'].search([
                        ('product_tmpl_id', '=', product_template.id)
                    ], limit=1)
                    self.env['account.move.line'].create({
                        'move_id': invoice_rec.id,
                        'product_id': product_variant.id,
                        'quantity': line.quantity or 1.0,
                    })

                # ✅ Confirm the invoice — this assigns the official `name` (e.g., INV/2025/0001)
                invoice_rec.action_post()
                payment_link = invoice_rec.get_portal_url()
                base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
                full_payment_link = f"{base_url}{payment_link}"
                print(full_payment_link,"full_payment_link")
                if hasattr(invoice_rec, 'url'):
                    invoice_rec.write({'url': full_payment_link,})



                # 🔄 Access the official name after confirmation
                invoice_number = invoice_rec.name
                print("Generated Invoice Number:", invoice_number)

                created_invoices.append(invoice_rec)

        return created_invoices

    def cron_notify_overdue_assignments(self):
        """Cron job to notify customers and asset managers about overdue check-out records and create invoices."""
        created_invoices = self.create_overdue_invoices()

        # Get records eligible for email (those whose reminder was just sent)
        overdue_records = self.search([
            ('due_payment_reminder', '=', True),
            ('status', '=', 'checked_out'),
            ('status', '!=', 'checked_in'),
            ('expected_return_date', '<=', fields.Date.today()),
            ('invoice_id', '=', False),
        ])

        template = self.env.ref('assets_management.asset_overdue_email_template', raise_if_not_found=False)
        if template:
            for rec in overdue_records:
                template.with_context(created_invoices=created_invoices).send_mail(rec.id, force_send=True)

        # print(template,'template')
        # for record in overdue_records:
        #     if record.name and record.name.email:
        #         print("hello")
        #         template.send_mail(record.id, force_send=True, email_values={
        #             'email_to': 'vismayadas2000@gmail.com',
        #             'subject': f"Overdue Asset Return and Penalty Invoice for "
        #         })

    assignment_line_ids = fields.One2many('asset.assignment.line','assigned_id', string="Assets", tracking=True)
    total_amount = fields.Float(string="Total Amount", compute="_compute_total_amount", store=True, tracking=True)

    @api.depends('assignment_line_ids.total')
    def _compute_total_amount(self):
        for rec in self:
            rec.total_amount = sum(rec.assignment_line_ids.mapped('total'))


class AssetAssignmentLine(models.Model):
    _name = 'asset.assignment.line'
    _description = 'Asset Assignment Line'
    assigned_id = fields.Many2one('assets.assigned', string='Asset Assignment', ondelete='cascade')
    product_id = fields.Many2one('product.template', string='Product', required=True, tracking=True)
    optional_product_ids = fields.Many2many('product.template', string='Optional Products',store=True, tracking=True)
    quantity=fields.Float(string="Quantity", tracking=True)
    price = fields.Float(string="Unit Price", tracking=True)
    total = fields.Float(string="Total", compute='_compute_total', store=True, tracking=True)
    condition = fields.Selection([('new', 'New'), ('good', 'Good'), ('repair', 'Need Repair'), ('damaged', 'Damaged')], default='new',string='Condition at Check-Out', tracking=True)
    comments = fields.Text('Comments', tracking=True)
    assigned_date = fields.Date('Assigned Date', default=fields.Date.context_today, tracking=True)
    return_date = fields.Date('Return Date',tracking=True)

    @api.onchange('product_id')
    def _onchange_product_id(self):
        for rec in self:
            if rec.product_id:
                rec.price = rec.product_id.list_price or 0.0
                rec.optional_product_ids = [(6, 0, rec.product_id.optional_product_ids.ids)]

    @api.depends('price', 'quantity')
    def _compute_total(self):
        for rec in self:
            rec.total = (rec.quantity or 0.0) * (rec.price or 0.0)

    @api.constrains('product_id', 'assigned_id')
    def _check_duplicate_product(self):
        for line in self:
            duplicate_lines = self.search([
                ('id', '!=', line.id),
                ('assigned_id', '=', line.assigned_id.id),
                ('product_id', '=', line.product_id.id)
            ])
            if duplicate_lines:
                raise ValidationError(_('The product %s has already been added to this assignment.') % (line.product_id.name,))


    def unlink(self):
        for line in self:
            if line.optional_product_ids:
                line.optional_product_ids.write({'assigned_to': False})
        return super(AssetAssignmentLine, self).unlink()

    def _update_optional_products_assignment(self):
        for line in self:
            assigned_employee = line.assigned_id.name
            if assigned_employee:
                line.optional_product_ids.write({'assigned_to': assigned_employee.id})
            else:
                line.optional_product_ids.write({'assigned_to': False})

class AssetLocation(models.Model):
    _name='asset.location'

    name=fields.Char('Assets location')



class AccountMove(models.Model):
    _inherit = 'account.move'


    parnter_name=fields.Char()
    return_date=fields.Date()
    origin=fields.Char()





