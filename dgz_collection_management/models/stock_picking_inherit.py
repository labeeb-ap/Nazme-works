import base64
import binascii
from collections import defaultdict
from odoo import fields, api, models, _
from odoo.exceptions import UserError, ValidationError
import re

from odoo.tools.populate import compute


class StockPickingInherit(models.Model):
    _inherit = 'stock.picking'
    _order = 'create_date desc'

    collection_agent_id = fields.Many2one('res.users', string="Collection Agent")
    client_id = fields.Many2one('res.partner', string="Client")

    quality_checking = fields.Selection([('pass', 'Pass'), ('fail', 'Fail')])
    quality_checking_visible = fields.Boolean(default=False)
    stock_approved = fields.Selection([('approved', 'Approved'), ('no_approved', 'No Approved')])
    state = fields.Selection([
        ('draft', 'Draft'),
        ('waiting', 'Waiting Another Operation'),
        ('confirmed', 'Waiting'),
        ('assigned', 'Ready'),
        ('acknowledgement', 'Acknowledgement'),
        ('qc_approved', 'Qc Approved'),
        ('qc_rejected', 'Qc Rejected'),
        ('done', 'Done'),
        ('in_to_production', 'In to Production'),
        ('send_to_operation', 'Send TO Operation'),
        ('cancel', 'Cancelled'),
    ], string='Status', compute='_compute_state',
        copy=False, index=True, readonly=True, store=True, tracking=True,
        help=" * Draft: The transfer is not confirmed yet. Reservation doesn't apply.\n"
             " * Waiting another operation: This transfer is waiting for another operation before being ready.\n"
             " * Waiting: The transfer is waiting for the availability of some products.\n(a) The shipping policy is \"As soon as possible\": no product could be reserved.\n(b) The shipping policy is \"When all products are ready\": not all the products could be reserved.\n"
             " * Ready: The transfer is ready to be processed.\n(a) The shipping policy is \"As soon as possible\": at least one product has been reserved.\n(b) The shipping policy is \"When all products are ready\": all product have been reserved.\n"
             " * Done: The transfer has been processed.\n"
             " * Cancelled: The transfer has been cancelled.")
    delivery_location = fields.Char("Delivery Location")
    attachment_picking_ids = fields.Many2many('ir.attachment', string="Art Attachments")

    is_purchase_hand_over = fields.Boolean(
        string="Purchase Order Handover",
        store=True
    )

    before_production_delivery = fields.Selection(
        [('delivery_wont', 'Dont need Delivery'), ('delivery_want', 'Need Delivery')],
        default='delivery_wont', string="Before Production Delivery"
    )
    production_vendor_id = fields.Many2one(
        'res.partner',
        string="Vendor",
        domain="[('supplier_rank', '>', 0)]"
    )
    production_location = fields.Char(string="Production Location")

    Art_print_origin = fields.Char(string='Art Print Document')
    del_ref = fields.Char(string="Del ref")
    is_art_done = fields.Boolean(string="Art is Done", compute='_compute_art_is_done')
    delivery_date = fields.Datetime(string="Delivery date", compute='_compute_attachments')
    picking_payment_term = fields.Many2one('account.payment.term', string='Payment Terms')
    signature = fields.Boolean(string="Signature")
    image_168 = fields.Binary(string="Image")

    has_packed_items = fields.Boolean(
        string="Has Packed Items",
        compute="_compute_has_packed_items",
        store=True
    )

    art_attachment_ids = fields.Many2many(
        'ir.attachment',
        'registration_art_attachment_ids_rel',
        'art_attachment_id',
        'attachment_id',
        string='Art Attachment', compute='_compute_attachments'
    )
    attachment_url = fields.Char(string="Attachment URL")
    is_true = fields.Boolean(string="has packed")
    is_acknowledgement = fields.Boolean('is acknowledgement')
    box_count_empty = fields.Boolean(string="Is Box Count Empty", compute="_compute_box_count_empty", store=True)
    qc_checklist_ids = fields.One2many('qc.check.stock', 'qc_id')

    from_sale_order = fields.Boolean(string="From Sale Order", default=False)
    is_scrap = fields.Boolean(string="Is Scrapped", default=False)
    is_return = fields.Boolean(string="Is Return", default=False)
    is_direct_delivery = fields.Selection(
        [
            ('production', 'Send to Production'),
            ('operation', 'Send to Operation'),
        ],
        string="Direct Delivery",
        default='production'
    )

    invoice_id = fields.Many2one('account.move', string='Invoice', compute='_compute_invoice_id', store=False)

    warning_note = fields.Char(string="Warning Note", compute="_compute_warning_note", store=False)

    # def into_operation_action(self):
    #     self.write({'state':'send_to_operation'})

    def into_operation_action(self):
        self.write({'state': 'send_to_operation'})

    @api.depends('state')
    def _compute_warning_note(self):
        for rec in self:
            if rec.state == 'draft':
                rec.warning_note = _("⚠ Acknowledge this Quality Checking order.")
            elif rec.state == 'assigned':
                rec.warning_note = _("⚠ Acknowledge this Quality Checking order.")
                if rec.name and '/IN' in rec.name and rec.origin and 'P0' in rec.origin:
                    rec.warning_note = _("⚠ Acknowledge this Quality Checking order.")
                elif rec.name and '/OUT' in rec.name and rec.origin and 'S0' in rec.origin:
                    rec.warning_note = _("⚠  Now proceed to QC approval.")
                else:
                    rec.warning_note = _("")

            elif rec.state == 'acknowledgement':
                rec.warning_note = _(
                    "⚠ Set the box count and packed items, then proceed to QC approval.")
            # elif rec.state == 'qc_approved':
            #     rec.warning_note = _("✅ Quality Checking completed, review next steps")

            elif rec.state == 'qc_approved':
                # check workflow without extra field
                if rec.name and '/IN' in rec.name and rec.origin and 'P0' in rec.origin:
                    rec.warning_note = _("✅ Quality Checking completed, Now validate and move items into production.")
                elif rec.name and '/OUT' in rec.name and rec.origin and 'S0' in rec.origin:
                    rec.warning_note = _("✅ Quality Checking completed, Now send items to operations.")
                else:
                    rec.warning_note = _("✅ Quality Checking completed, review next steps.")

            elif rec.state == 'qc_rejected':
                rec.warning_note = _("❌ QC rejected, Review and take corrective action.")
            elif rec.state == 'done':
                rec.warning_note = _("⚠ This order is Done and proceed into production.")
            elif rec.state == 'in_to_production':
                rec.warning_note = _("✅ Order handed over to production.")
            elif rec.state == 'send_to_operation':
                rec.warning_note = _("✅ Items have been sent to operations.")
            elif rec.state == 'waiting':
                rec.warning_note = _("⚠ Waiting for another operation before QC can proceed.")
            elif rec.state == 'confirmed':
                rec.warning_note = _("⚠ QC is pending allocation.")
            elif rec.state == 'cancel':
                rec.warning_note = _("❌ Quality Checking has been cancelled.")
            else:
                rec.warning_note = False

    @api.depends('origin')
    def _compute_invoice_id(self):
        for picking in self:
            invoice = self.env['account.move'].search([('invoice_origin', '=', picking.origin)], limit=1)
            picking.invoice_id = invoice if invoice else False

    # def button_validate(self):
    #     res = super().button_validate()
    #
    #     for picking in self:
    #         if not picking.origin:
    #             continue  # Skip if not related to a Sale Order
    #
    #         # Get all pickings from same origin and group
    #         all_pickings = self.env['stock.picking'].search([
    #             ('origin', '=', picking.origin),
    #             ('group_id', '=', picking.group_id.id),
    #             ('state', 'not in', ['cancel','done']),
    #         ])
    #         print(all_pickings,"all pickings")
    #
    #         # Main picking = picking with most move lines
    #         main_picking = max(all_pickings, key=lambda p: len(p.move_ids_without_package), default=False)
    #         print(main_picking.name,"main picking")
    #
    #         # Skip if this picking is already the main one
    #         if not main_picking or main_picking.id == picking.id:
    #             continue
    #
    #         # Update main picking's move lines with done quantities from current picking
    #         for move in picking.move_ids_without_package:
    #             main_move = main_picking.move_ids_without_package.filtered(
    #                 lambda m: m.product_id.id == move.product_id.id
    #             )
    #             for m in main_move:
    #                 if m.state in ['assigned', 'confirmed', 'waiting']:  # not done
    #                     m.quantity_done += move.quantity_done
    #
    #     return res

    @api.depends('move_ids_without_package.box_count')
    def _compute_box_count_empty(self):
        for record in self:
            record.box_count_empty = any(line.box_count for line in record.move_ids_without_package)

    # @api.depends('origin')
    # def _compute_attachments(self):
    #     for record in self:
    #         sale_order = self.env['sale.order'].search([('name', '=', record.origin)], limit=1)
    #         if sale_order:
    #             record.art_attachment_ids = [(6, 0, sale_order.attachment_ids.ids)]
    #             # record.oversized_attachment_url=sale_order.oversized_attachment_url
    #         else:
    #             record.art_attachment_ids = [(6, 0, [])]  # Clear field if no match

    @api.depends('move_ids_without_package.packed')
    def _compute_has_packed_items(self):
        for picking in self:
            picking.has_packed_items = any(line.packed for line in picking.move_ids_without_package)

    @api.onchange('has_packed_items')
    def _onchange_has_packed_items(self):
        for picking in self:
            if picking.has_packed_items:
                picking.is_acknowledgement = True
                picking.state = 'acknowledgement'

    def write(self, vals):
        res = super(StockPickingInherit, self).write(vals)

        for record in self:
            if 'is_acknowledgement' in vals and record.is_acknowledgement:
                record.state = 'acknowledgement'
            image_data = record.image_168
            valid_image = False

            # Validate image only if it exists and is a correct base64 string
            if image_data:
                try:
                    base64.b64decode(image_data)
                    valid_image = image_data
                except binascii.Error:
                    valid_image = False

            # Update/create record based on del_ref → before_qc_image
            if record.del_ref:
                custom_rec_del_ref = self.env['sale.order.custom'].search([
                    ('sale_order_number', '=', record.del_ref)
                ], limit=1)

                custom_data_del_ref = {'sale_order_number': record.del_ref}
                if valid_image:
                    custom_data_del_ref['before_qc_image'] = valid_image

                if custom_rec_del_ref:
                    custom_rec_del_ref.write(custom_data_del_ref)
                else:
                    custom_data_del_ref['customer_name'] = record.partner_id.name
                    self.env['sale.order.custom'].create(custom_data_del_ref)

            # Update only (no create) based on origin → after_qc_image
            if record.origin:
                custom_rec_origin = self.env['sale.order.custom'].search([
                    ('sale_order_number', '=', record.origin)
                ], limit=1)

                if custom_rec_origin and valid_image:
                    custom_rec_origin.write({
                        'after_qc_image': valid_image
                    })

        return res

    # def action_open_sale_order(self):  #labeeb
    #     self.ensure_one()
    #     if not self.origin:
    #         return False
    #
    #     sale_order = self.env['sale.order'].search([
    #         ('name', '=', self.origin)
    #     ], limit=1)
    #
    #     if not sale_order:
    #         return False
    #
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Sale Order',
    #         'res_model': 'sale.order',
    #         'res_id': sale_order.id,
    #         'view_mode': 'form',
    #         'target': 'current',
    #     }

    def action_print_sale_order_origin(self):
        self.ensure_one()

        sale_order = self.env['sale.order'].search(
            [('name', '=', self.origin)],
            limit=1
        )

        if not sale_order:
            return False

        return self.env.ref(
            'sale.action_report_saleorder'
        ).report_action(sale_order)

    def action_print_sale_order_ref(self):
        self.ensure_one()

        sale_order = self.env['sale.order'].search(
            [('name', '=', self.del_ref)],
            limit=1
        )

        if not sale_order:
            return False

        return self.env.ref(
            'sale.action_report_saleorder'
        ).report_action(sale_order)

    def acknowledment_qc(self):
        self.write({'state': 'acknowledgement', 'is_true': True})
        # return {
        #     'name': 'QC Acknowledgment',
        #     'type': 'ir.actions.act_window',
        #     'res_model': 'stock.picking.qc.wizard',
        #     'view_mode': 'form',
        #     'target': 'new',
        #     'context': {
        #         'default_picking_id': self.id,
        #         'default_note': self.note,  # Assuming 'note' field exists
        #     }
        # }

    @api.depends('origin')
    def _compute_attachments(self):
        for record in self:
            sale_order = self.env['sale.order'].search([('name', '=', record.origin)], limit=1)
            purchase_order = self.env['purchase.order'].search([('name', '=', record.origin)], limit=1)
            sale_order_note = self.env['sale.order'].search([('name', '=', record.del_ref)], limit=1)

            if sale_order:
                record.delivery_date = sale_order.delivery_date
                # record.attachment_url = sale_order.oversized_attachment_url
                record.note = sale_order.note
                record.art_attachment_ids = [(6, 0, sale_order.attachment_ids.ids)]
            elif purchase_order:
                if sale_order_note:
                    record.note = sale_order_note.note
                record.delivery_date = purchase_order.delivery_date
                record.art_attachment_ids = [(6, 0, [])]
                # record.attachment_url = ''
                record.note = sale_order_note.note
            else:
                record.art_attachment_ids = [(6, 0, [])]  # Clear field if no match
                # record.attachment_url = ''
                record.note = ''
                record.delivery_date = ''

    def action_confirm(self):
        record = self.env['sale.order'].search([('name', '=', self.origin)], limit=1)
        if record:
            self.delivery_date = record.delivery_date
            self.collection_agent_id = record.collection_agent.id
            self.delivery_location = record.delivery_location
        return super(StockPickingInherit, self).action_confirm()

    @api.depends('qc_carton_count', 'qc_carton_weight')
    def _compute_qc_total_weight(self):
        for record in self:
            record.total_qc_carton_weight = record.qc_carton_count * record.qc_carton_weight

    @api.depends('name')  # Ensure recomputation when 'name' changes
    def _compute_art_is_done(self):
        for record in self:
            art_rec = self.env['art.print'].sudo().search([
                ('stock_origin', '=', record.name)
            ])
            # Ensure the field is always assigned a value
            record.is_art_done = bool(art_rec)

    def new_purchase(self):
        for picking in self:
            if not picking.group_id:
                raise UserError("No procurement group is set for this picking.")

            if not picking.move_ids_without_package:
                raise UserError("No move lines found to create a purchase order.")

            # Find the last purchase order with the same group_id
            existing_orders = self.env['purchase.order'].search([
                ('name', '=like', f"{picking.group_id.name}/S%")
            ], order="id desc", limit=1)

            # Extract last R number and increment
            last_number = 1  # Default to R1 if no previous orders
            if existing_orders:
                match = re.search(r'/R(\d+)$', existing_orders.name)
                if match:
                    last_number = int(match.group(1)) + 1  # Increment last S number

            # Set new origin with incremented R number
            new_name = f"{picking.group_id.name}/R{last_number}"

            for move in picking.move_ids_without_package:
                purchase_order = self.env['purchase.order'].create({
                    'partner_id': picking.partner_id.id,
                    'name': new_name,
                })
                self.env['purchase.order.line'].create({
                    'order_id': purchase_order.id,
                    'product_id': move.product_id.id,
                    'name': move.product_id.display_name,  # Ensuring product name is included
                    'product_qty': move.product_uom_qty,
                    'product_uom': move.product_uom.id,
                    'price_unit': move.product_id.standard_price,  # Default price
                    'date_planned': fields.Datetime.now(),  # Ensuring planned da
                })
                # # Updated origin with incrementing S number
                # #     'order_line': [(0, 0, {
                # #         'product_id': move.product_id.id,
                # #         'name': move.product_id.display_name,  # Ensuring product name is included
                # #         'product_qty': move.product_uom_qty,
                # #         'product_uom': move.product_uom.id,
                # #         'price_unit': move.product_id.standard_price,  # Default price
                # #         'date_planned': fields.Datetime.now(),  # Ensuring planned date
                # #     }) for move in picking.move_ids_without_package if move.product_id.purchase_ok]
                # # })
                # for vendor_id, lines in vendor_lines.items():
                #     purchase_order = self.env['purchase.order'].create({
                #         'partner_id': vendor_id,
                #         'origin': lines[0].source_document,
                #         'delivery_date': self.delivery_date,
                #     })
                #     for line in lines:
                #         self.env['purchase.order.line'].create({
                #             'order_id': purchase_order.id,
                #             'product_id': line.product_id.id,
                #             'product_qty': line.purchase_qty,
                #             'ordered_quantity': line.needed_quantity,
                #             'image_128': line.image_128,
                #             'price_unit': line.unit_price or line.product_id.standard_price,
                #         })

            # purchase_order = self.env['purchase.order'].create({
            #     'partner_id': picking.partner_id.id,
            #     'name': new_name,  # Updated origin with incrementing S number
            #     'order_line': [(0, 0, {
            #         'product_id': move.product_id.id,
            #         'name': move.product_id.display_name,  # Ensuring product name is included
            #         'product_qty': move.product_uom_qty,
            #         'product_uom': move.product_uom.id,
            #         'price_unit': move.product_id.standard_price,  # Default price
            #         'date_planned': fields.Datetime.now(),  # Ensuring planned date
            #     }) for move in picking.move_ids_without_package if move.product_id.purchase_ok]
            # })

            # return {
            #     'name': 'Purchase Order',
            #     'type': 'ir.actions.act_window',
            #     'res_model': 'purchase.order',
            #     'view_mode': 'form',
            #     'res_id': purchase_order.id,
            #     'target': 'current',
            # }

    # def _compute_is_purchase_hand_over(self):
    #     print("stockkckckckkcckkckkckk")
    #     """Compute method to update the Boolean field based on collection state."""
    #     for picking in self:
    #         collection = self.env['collection.details'].search([
    #             ('sale_ref', '=', picking.origin),
    #             ('state', '=', 'hand_over')
    #         ], limit=1)
    #         picking.is_purchase_hand_over = bool(collection)

    def quality_checking_products(self):
        # Set `quality_checking_visible` to True when button is clicked
        self.write({'quality_checking_visible': True})

    def art_attachment(self):
        # Set `quality_checking_visible` to True when button is clicked
        self.write({'state': 'art_attachment'})

    #
    # def in_possession(self):
    #     self.write({'state': 'pending_stock_entry'})
    def qc_approved(self):
        for picking in self:
            if all(line.quantity_done == 0 for line in picking.move_ids_without_package):
                raise ValidationError("Cannot approve QC. All done quantities are zero.")
            picking.write({
                'state': 'qc_approved',
                'is_acknowledgement': False
            })

    def qc_rejected(self):
        self.write({'state': 'qc_rejected'})

    def send_to_operation(self):
        scrap_records = self.env['stock.scrap'].search([('picking_id', '=', self.id)])
        print(scrap_records, 'hiiii')
        scrapp = False
        for move in self.move_ids_without_package:
            scrap_qty = 0

            # Iterate through scrap records to find matching products
            for scrap in scrap_records:
                if move.product_id.id == scrap.product_id.id:
                    # Subtract scrap_qty from product_uom_qty for the matching product
                    scrap_qty += scrap.scrap_qty  # Optional: Track total scrapped quantity
                    print(f"Updated product_uom_qty for product {move.product_id.name}: {move.product_uom_qty}",
                          "return")

            print(scrap_qty, "total scrapped quantity")
            #
            # Adjust the product quantity
            move.scrapped_quantity = scrap_qty
            if scrap_qty > 0:
                scrapp = True

        self.is_scrap = True if scrapp else False
        self.write({'state': 'send_to_operation'})

        sale_rec = self.env['sale.order'].search([('name', '=', self.origin)])
        if sale_rec:
            # sale_rec.state = 'after_qc_completed'
            for move in self.move_ids_without_package:
                # Find the sale order line corresponding to the product in the move
                order_line = sale_rec.order_line.filtered(lambda line: line.product_id == move.product_id)
                # If the corresponding order line exists, assign the box_count from the move to the order line
                if order_line:
                    order_line.box_count = move.box_count
                    # order_line.scrap_count=move.product_uom_qty
                    # Assi
            # sale_rec.order_line.box_count = self.move_ids_without_package.box_count
        self.write({'state': 'send_to_operation'})

    # def button_validate(self):
    #     """Override button_validate to add custom logic while keeping the original behavior."""
    #     # Call the super method to execute the original validation logic
    #     result = super(StockPickingInherit, self).button_validate()
    #     for order in self:
    #         if order.state == 'done' and  order.picking_type_id.code == 'outgoing' and order.origin and order.origin.startswith("S0") :  # Ensure picking is validated
    #             sale_rec=self.env['sale.order'].search([('name','=','')])
    #             # self._create_collection_details(order)
    #     return result

    # def _create_collection_details(self, order):
    #     delivery_vals = {
    #         'name': order.name,
    #         'description': f"Collection for picking {order.name}",
    #         'partner_id':order.partner_id.id,
    #         'production_vendor_id': order.production_vendor_id.id,
    #         'collection_agent': order.collection_agent_id.id,
    #         'scheduled_date': order.scheduled_date,
    #         'date_deadline': order.date_done,
    #         'sale_ref': order.origin,
    #         'delivery_location': order.delivery_location,
    #         'origin': order.del_ref,
    #         'picking_payment_term_id': order.picking_payment_term.id,
    #         'is_payment_term': True,
    #         'delivery_date':order.delivery_date,
    #         'is_final_delivery':True,
    #
    #     }
    #     delivery_record = self.env['collection.details'].create(delivery_vals)
    #     # Create the product lines for the collection
    #     for move_line in order.move_ids_without_package:
    #         product_lines = {
    #             'collection_id': delivery_record.id,
    #             'product_id': move_line.product_id.id,
    #             'description': move_line.product_id.name,
    #             'demand_quantity': move_line.product_uom_qty,
    #             'ordered_quantity': move_line.ordered_qty,
    #             'box_count':move_line.box_count,
    #         }
    #         self.env['collection.product.line'].create(product_lines)

    def action_view_art_print(self):
        self.ensure_one()
        art_print_record = self.env['art.print'].search([('stock_origin', '=', self.name)], limit=1)

        if art_print_record:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'art.print',
                'view_mode': 'form',
                'view_type': 'form',
                'res_id': art_print_record.id,
            }
        else:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'art.print',
                'view_mode': 'form',
                'view_type': 'form',
                'target': 'current',
            }

    def art_create_action(self):
        self.ensure_one()

        # build wizard line values
        line_vals = []
        return_records = self.env['stock.picking'].search([
            ('origin', 'ilike', self.name)
        ])

        for move in self.move_ids_without_package:
            return_qnty = sum(
                r.product_uom_qty
                for r in return_records.move_ids_without_package
                if r.product_id.id == move.product_id.id
            )
            move.returned_quantity = return_qnty

            line_vals.append((0, 0, {
                'product_id': move.product_id.id,
                'original_qty': move.product_uom_qty,
                'ordered_uom_qty': move.ordered_qty,
                'box_count': move.box_count,
                'return_qty': move.returned_quantity,
            }))

        wizard = self.env['art.create.wizard'].create({
            'partner_id': self.production_vendor_id.id,
            'schedule_date': self.scheduled_date,
            'date_deadline': self.date_deadline,
            'client_id': self.client_id.id,
            'origin': self.origin,
            'stock_origin': self.name,
            'del_ref': self.del_ref,
            'delivery_date': self.delivery_date,
            'new_attachment': [(6, 0, self.attachment_picking_ids.ids)],
            'stock_picking_id': self.id,
            'line_ids': line_vals,
        })

        return {
            'name': "Before QC Confirmation",
            'type': 'ir.actions.act_window',
            'res_model': 'art.create.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',  # opens in popup
        }

    # def art_create_action(self):
    #     for receipt in self:
    #         self.write({'state': 'in_to_production'})
    #
    #         operation_lines = []
    #         for move in receipt.move_ids_without_package:
    #             operation_lines.append((0, 0, {
    #                 'product_id': move.product_id.id,
    #                 'qty_done': move.product_uom_qty,
    #                 'ordered_uom_qty': move.ordered_qty,
    #                 'box_count': move.box_count,
    #             }))
    #         vals = {
    #             'partner_id': receipt.production_vendor_id.id,
    #             'schedule_date': receipt.scheduled_date,
    #             'date_deadline': receipt.date_deadline,
    #             'origin': receipt.origin,
    #             'operation_ids': operation_lines,
    #             'state': 'draft',
    #             'stock_origin': receipt.name,
    #             'del_ref': receipt.del_ref,
    #             'delivery_date': receipt.delivery_date,
    #             'ref':receipt.origin,
    #             'new_attachment': [(6, 0, receipt.art_attachment_ids.ids)],
    #             # 'qc_carton':receipt.qc_carton_count,
    #
    #         }
    #         art_print_record = self.env['art.print'].create(vals)
    #         # if receipt.before_production_delivery == 'delivery_want':
    #         #     self.write({'state': 'deliver_to_production'})
    #         #     delivery_vals = {
    #         #         'name': receipt.name,
    #         #         'description': f"Collection for picking {receipt.name}",
    #         #         'production_vendor_id': receipt.production_vendor_id.id,
    #         #         'collection_agent': receipt.collection_agent_id.id,
    #         #         'scheduled_date': receipt.scheduled_date,
    #         #         'date_deadline': receipt.date_done,
    #         #         'sale_ref': receipt.del_ref,
    #         #         'delivery_location': receipt.production_location,
    #         #         'is_production_delivery': True,
    #         #         'origin':receipt.del_ref,
    #         #         'ref': receipt.origin,
    #         #     }
    #         #     delivery_record = self.env['collection.details'].create(delivery_vals)
    #         #     # Create the product lines for the collection
    #         #     for move_line in receipt.move_ids_without_package:
    #         #         product_lines = {
    #         #             'collection_id': delivery_record.id,
    #         #             'product_id': move_line.product_id.id,
    #         #             'description': move_line.product_id.name,
    #         #             'demand_quantity': move_line.product_uom_qty,
    #         #             'ordered_quantity': move_line.ordered_qty,
    #         #         }
    #         #         self.env['collection.product.line'].create(product_lines)
    #         # else:
    #         #     self.write({'state': 'in_to_production'})
    #         #     operation_lines = []
    #         #     for move in receipt.move_ids_without_package:
    #         #         operation_lines.append((0, 0, {
    #         #             'product_id': move.product_id.id,
    #         #             'qty_done': move.product_uom_qty,
    #         #             'ordered_uom_qty': move.ordered_qty,
    #         #         }))
    #         #     vals = {
    #         #         'partner_id': receipt.production_vendor_id.id,
    #         #         'schedule_date': receipt.scheduled_date,
    #         #         'date_deadline': receipt.date_deadline,
    #         #         'origin': receipt.origin,
    #         #         'ref': receipt.origin,
    #         #         'operation_ids': operation_lines,
    #         #         'state': 'draft',
    #         #         'stock_origin': receipt.name,
    #         #         'del_ref': receipt.del_ref,
    #         #     }
    #         #     art_print_record = self.env['art.print'].create(vals)
    #
    #     # return {
    #     #     'type': 'ir.actions.act_window',
    #     #     'res_model': 'art.print',
    #     #     'view_mode': 'form',
    #     #     'view_type': 'form',
    #     #     'res_id': art_print_record.id,  # Open the created record
    #     # }

    # stock updation in different location

    def _action_done(self):
        for picking in self:
            for move_line in picking.move_line_ids_without_package:
                # Set destination location (used for first picking - before QC)
                move_line.location_dest_id = picking.location_dest_id
                # Set source location (used for second picking - after QC)
                move_line.location_id = picking.location_id
        return super(StockPickingInherit, self)._action_done()

    def button_scrap(self):
        self.ensure_one()
        view = self.env.ref('stock.stock_scrap_form_view2')
        products = self.env['product.product']
        for move in self.move_ids:
            if move.product_id.type in ('product', 'consu'):
                products |= move.product_id
            # if move.state not in ('draft', 'cancel') and move.product_id.type in ('product', 'consu'):
            #     products |= move.product_id
        return {
            'name': _('Scrap'),
            'view_mode': 'form',
            'res_model': 'stock.scrap',
            'view_id': view.id,
            'views': [(view.id, 'form')],
            'type': 'ir.actions.act_window',
            'context': {'default_picking_id': self.id, 'product_ids': products.ids,
                        'default_company_id': self.company_id.id},
            'target': 'new',
        }

    @api.depends('move_type', 'immediate_transfer', 'move_ids.state', 'move_ids.picking_id')
    def _compute_state(self):
        ''' State of a picking depends on the state of its related stock.move
        - Draft: only used for "planned pickings"
        - Waiting: if the picking is not ready to be sent so if
          - (a) no quantity could be reserved at all or if
          - (b) some quantities could be reserved and the shipping policy is "deliver all at once"
        - Waiting another move: if the picking is waiting for another move
        - Ready: if the picking is ready to be sent so if:
          - (a) all quantities are reserved or if
          - (b) some quantities could be reserved and the shipping policy is "as soon as possible"
        - Done: if the picking is done.
        - Cancelled: if the picking is cancelled
        '''
        picking_moves_state_map = defaultdict(dict)
        picking_move_lines = defaultdict(set)
        for move in self.env['stock.move'].search([('picking_id', 'in', self.ids)]):
            picking_id = move.picking_id
            move_state = move.state
            picking_moves_state_map[picking_id.id].update({
                'any_draft': picking_moves_state_map[picking_id.id].get('any_draft', False) or move_state == 'draft',
                'all_cancel': picking_moves_state_map[picking_id.id].get('all_cancel', True) and move_state == 'cancel',
                'all_cancel_done': picking_moves_state_map[picking_id.id].get('all_cancel_done',
                                                                              True) and move_state in ('cancel',
                                                                                                       'done'),
                'all_done_are_scrapped': picking_moves_state_map[picking_id.id].get('all_done_are_scrapped', True) and (
                    move.scrapped if move_state == 'done' else True),
                'any_cancel_and_not_scrapped': picking_moves_state_map[picking_id.id].get('any_cancel_and_not_scrapped',
                                                                                          False) or (
                                                       move_state == 'cancel' and not move.scrapped),
            })
            picking_move_lines[picking_id.id].add(move.id)
        for picking in self:
            picking_id = picking.id
            if not picking_moves_state_map[picking_id]:
                new_state = 'draft'
            elif picking_moves_state_map[picking_id]['any_draft']:
                new_state = 'draft'
            elif picking_moves_state_map[picking_id]['all_cancel']:
                new_state = 'cancel'
            elif picking_moves_state_map[picking_id]['all_cancel_done']:
                if picking_moves_state_map[picking_id]['all_done_are_scrapped'] and picking_moves_state_map[picking_id][
                    'any_cancel_and_not_scrapped']:
                    new_state = 'cancel'
                else:
                    new_state = 'done'
            else:
                relevant_move_state = self.env['stock.move'].browse(
                    picking_move_lines[picking_id])._get_relevant_state_among_moves()
                if picking.immediate_transfer and relevant_move_state not in ('draft', 'cancel', 'done'):
                    new_state = 'assigned'
                elif relevant_move_state == 'partially_available':
                    new_state = 'assigned'
                else:
                    new_state = relevant_move_state

            # Now decide whether to override the state
            # If it's currently in a custom state, only update if new_state is 'done' or 'cancel'
            if picking.state in ['acknowledgement', 'qc_approved'] and new_state not in ('done', 'cancel'):
                continue  # Keep current custom state
            else:
                picking.state = new_state


class StockMoveInherit(models.Model):
    _inherit = 'stock.move'

    ordered_qty = fields.Float(string="Required Quantity")
    box_count = fields.Integer(string="Box count")
    packed = fields.Boolean(string="Packed")
    returned_quantity = fields.Float(string="Returned Quantity")
    scrapped_quantity = fields.Float(string="Scrapped Quantity")


class QcChecklist(models.Model):
    _name = 'qc.check.stock'

    name = fields.Char(string="Checklist Item", required=True)
    is_done = fields.Boolean(string="Done")
    qc_id = fields.Many2one('stock.picking', string='Qc details', ondelete='cascade')


class StockReturnPicking(models.TransientModel):
    _inherit = 'stock.return.picking'

    def _create_returns(self):
        # Call the parent method to create the return picking and moves
        res = super(StockReturnPicking, self)._create_returns()
        # res contains (new_picking_id, picking_type_id)
        new_picking_id = res[0]

        # Get the new return picking
        new_picking = self.env['stock.picking'].browse(new_picking_id)

        # Process the stock moves in the return picking
        for move in new_picking.move_ids:
            # Ensure the move is marked as done
            new_picking.state = 'qc_approved'

        return res

# class StockScrapInherit(models.Model):
#     _inherit = 'stock.scrap'
#
#     @api.onchange('product_id')
#     def _onchange_product_id(self):
#         if self.product_id:
#             if self.tracking == 'serial':
#                 self.scrap_qty = 1
#             self.product_uom_id = self.product_id.uom_id.id
#             # Check if we can get a more precise location instead of
#             # the default location (a location corresponding to where the
#             # reserved product is stored)
#             if self.picking_id:
#                 for move_line in self.picking_id.move_line_ids:
#                     if move_line.product_id == self.product_id:
#                         self.location_id = move_line.location_id if move_line.state != 'done' else move_line.location_dest_id
#                         break
