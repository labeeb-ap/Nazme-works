import re

from odoo import fields, api, models, _
from odoo.tools.float_utils import float_compare, float_is_zero, float_round

class CustomerInherit(models.Model):
    _inherit = "purchase.order"

    supplier_copy=fields.Many2many('ir.attachment',string="Vendor Bill")
    delivery_date=fields.Datetime(string="Order Delivery Date")
    collection_agent_id = fields.Many2one('res.users', "Collection Agent")
    check_collection_done = fields.Boolean('Check Collection done', compute='_compute_collection_done')
    collection_location=fields.Char(string="Collection Location")
    collection_date = fields.Date(string="Collection Date")
    collection_schedule_date = fields.Date(string="Collection Schedule Date")
    collection_deadline = fields.Date(string="Collection Deadline")
    production_need_or_not = fields.Selection([('needed', 'Production Need'),
                                               ('not_needed', 'Not Need')], string="Production Need?")
    total_cart=fields.Integer('Tortal')
    weight=fields.Integer('Tortal')
    dimension=fields.Integer('Tortal')
    total_weight=fields.Integer('Tortal')
    client_id=fields.Many2one('res.partner',string="Client")


    production_need_or_not = fields.Selection([('needed', 'Collection Need'),('before_qc', 'Before Qc'),
                                               ('not_needed', 'Production Need'), ('delivery', 'Direct Delivery'),
                                               ('after_qc', 'After Qc')],
                                              string="Production Need?")
    production_schedule_date = fields.Date(string="Production Schedule Date")
    production_deadline = fields.Date(string="Production Deadline")

    production_vendor_id=fields.Many2one(
        'res.partner',
        string='Production Vendor',
        domain="[('supplier_rank', '>', 0)]"
    )

    delivery_schedule_date = fields.Date(string="Delivery Schedule Date")
    delivery_deadline = fields.Date(string="Delivery Deadline")
    delivery_location = fields.Char(string="Delivery Location")
    delivery_agent_id= fields.Many2one('res.users', "Delivery Agent")
    location_direct_dest_id = fields.Many2one(
        'stock.location', "picking warehouse location", store=True, readonly=False,)

    state = fields.Selection(selection_add=[
        ('production', 'In Production'),
        ('delivery', 'In Delivery'),
        ('qc', 'In After Qc'),
        ('collection', 'In Collection'),
        ('before_qc', 'In BeforeQc')
    ], tracking=True)

    location_qc_dest_id = fields.Many2one(
        'stock.location', "QC warehouse location", store=True, readonly=False, )

    art_attachment_ids= fields.Many2many(
        'ir.attachment',
        'art_attachment_ids_rel',
        'art_attachment_id',
        'attachment_id',
        string='Art Attachment'
    )
    art_link=fields.Char(string="Art Link")
    order_customer_id=fields.Many2one('res.partner',string="Customer")
    vendor_phone = fields.Char(related='partner_id.phone', string="Phone",readonly=False)

    warning_note = fields.Char(
        string="Warning Note",
        compute="_compute_warning_note",
        store=False
    )
    collection_location_id = fields.Many2one(
        "vendor.collection.location",
        string="Collection Location",)

    location_dest_id = fields.Many2one(
        'stock.location', "Dropped warehouse Location", store=True, readonly=False)

    DEFAULT_NOTES_HTML = """
                <h3>Terms & Conditions</h3>
                <ul>
                    <li>100%</li>
                    <li>DELAY OR FAILURE OF DELIVERY IS UNACCEPTABLE, OTHERWISE NEED TO NOTIFY THE EARLIER OF TIME PERIOD.</li>
                    <li>QUALITY SHOULD BE MATCH WITH THE ACCEPTED SAMPLE, OTHERWISE NEED TO REFUND THE PAYMENT.</li>
                </ul>
            """

    # Override the 'notes' field to set the default value
    notes = fields.Html(
        default=DEFAULT_NOTES_HTML,
        # Keep other original attributes of the field if needed, like string, help, etc.
    )
    notes_cleaned_for_report = fields.Html(
        string='Cleaned Note',
        compute='_compute_notes_cleaned_for_report',
        store=True
    )
    is_admin_purchase=fields.Boolean('is admin',defualt=False,compute='_compute_user_groups_purchase')

    def _compute_user_groups_purchase(self):
        """Compute user group-related fields based on user groups and state."""
        user = self.env.user
        for record in self:
            # Check if the user is an administrator
            is_admin = user.has_group("base.group_system")
            if is_admin:
                record.is_admin_purchase=True
            else:
                record.is_admin_purchase = False





    #
    #
    # @api.model
    # def fields_view_get(self, view_id=None, view_type='form', toolbar=False, submenu=False):
    #     res = super().fields_view_get(view_id, view_type, toolbar, submenu)
    #     if self.env.user.has_group('base.group_erp_manager'):
    #         return res  # Admins can edit everything
    #     # Otherwise, make order_line readonly
    #     from lxml import etree
    #     doc = etree.XML(res['arch'])
    #     for node in doc.xpath("//field[@name='order_line']"):
    #         node.set('readonly', '1')
    #     res['arch'] = etree.tostring(doc, encoding='unicode')
    #     return res

    @api.depends('notes')
    def _compute_notes_cleaned_for_report(self):
        for order in self:
            if order.notes:
                # Use regex to replace one or more occurrences of '&nbsp;' with a single space
                clean_html = re.sub(r'(&nbsp;)+', ' ', order.notes)
                order.notes_cleaned_for_report = clean_html
            else:
                order.notes_cleaned_for_report = False

    @api.depends('state', 'production_need_or_not')
    def _compute_warning_note(self):
        for order in self:
            if order.state == 'draft':
                order.warning_note = _("⚠ Please confirm the order")
            elif order.state == 'purchase':
                if not order.production_need_or_not:
                    order.warning_note = _("⚠ Please select a value for Production Need")
                elif order.production_need_or_not == 'needed':
                    order.warning_note = _("⚠ Please fill collection details and proceed into collection")
                elif order.production_need_or_not == 'not_needed':
                    order.warning_note = _("⚠ Please fill production details and proceed into production")
                elif order.production_need_or_not == 'delivery':
                    order.warning_note = _("⚠ Please fill delivery details and proceed into delivery")
                elif order.production_need_or_not == 'after_qc':
                    order.warning_note = _("⚠ Proceed after QC process")
                else:
                    order.warning_note = False
            else:
                order.warning_note = False


    @api.depends('state', 'order_line.qty_to_invoice')
    def _get_invoiced(self):
        precision = self.env['decimal.precision'].precision_get('Product Unit of Measure')
        for order in self:
            if order.state not in ('purchase', 'done','production','delivery','qc','collection'):
                order.invoice_status = 'no'
                continue

            if any(
                not float_is_zero(line.qty_to_invoice, precision_digits=precision)
                for line in order.order_line.filtered(lambda l: not l.display_type)
            ):
                order.invoice_status = 'to invoice'
            elif (
                all(
                    float_is_zero(line.qty_to_invoice, precision_digits=precision)
                    for line in order.order_line.filtered(lambda l: not l.display_type)
                )
                and order.invoice_ids
            ):
                order.invoice_status = 'invoiced'
            else:
                order.invoice_status = 'no'

    def action_into_before_qc(self):
        for order in self:
            # Step 1: Find related pickings
            pickings = self.env['stock.picking'].search([
                ('origin', '=', order.name)
            ])

            for picking in pickings:
                # Step 2: Update picking fields
                picking.write({
                    'location_dest_id': order.location_qc_dest_id.id,
                    'del_ref': order.origin,
                    'is_purchase_hand_over': True,
                    'client_id': order.client_id.id,
                    'attachment_picking_ids': [(6, 0, order.art_attachment_ids.ids)],
                    'attachment_url': order.art_link
                })

                # Step 3: Update related stock moves with ordered_quantity
                for move in picking.move_ids_without_package:
                    # find matching PO line for this move (based on product)
                    po_line = order.order_line.filtered(lambda l: l.product_id == move.product_id)
                    if po_line:
                        move.write({
                            'ordered_qty': po_line.ordered_quantity,
                        })

            # Step 4: Update PO state
            order.write({'state': 'before_qc'})

    def action_into_production(self):

        for order in self:
            rfq_product_ids = order.order_line.mapped('product_id').ids
            # Find Sale Order delivery pickings (stock.picking with origin = sale order name)
            sale_pickings = self.env['stock.picking'].search([
                ('origin', '=', self.origin),
                ('state', 'not in', ['done', 'cancel']),
                ('picking_type_id.code', '=', 'outgoing'),  # delivery pickings
            ])
            for picking in sale_pickings:
                # Only unreserve moves for the products from the RFQ
                moves_to_unreserve = picking.move_ids.filtered(
                    lambda move: move.product_id.id in rfq_product_ids and move.state not in ['done', 'cancel'])
                for move in moves_to_unreserve:
                    if move.state not in ['done', 'cancel']:
                        move._action_cancel()
        purchase_stock=self.env['stock.picking'].search([('origin','=',self.name),('state','!=','cancel')])
        # Automatically validate the related stock pickings
        if purchase_stock:
            purchase_stock.action_set_quantities_to_reservation()
            purchase_stock.action_confirm()
            purchase_stock.button_validate()  # Validate move & increase stock
        for order in self:
            production_vals = {
                'partner_id': order.production_vendor_id.id,
                'client_id': order.client_id.id,
                'schedule_date': order.production_schedule_date,
                'date_deadline': order.production_deadline,
                'new_attachment' : [(6, 0, order.art_attachment_ids.ids)],
                'del_ref': order.origin,
                'delivery_date': order.delivery_date,
                'origin': order.name,
                'ref': order.name,
                'state': 'draft',
                'direct_production': True,
            }
            production_record = self.env['art.print'].create(production_vals)
            for rec in order.order_line:
                product_lines = {
                    'art_id': production_record.id,
                    'product_id': rec.product_id.id,
                    'qty_done': rec.product_qty,
                    'ordered_uom_qty': rec.ordered_quantity,
                    'image_128': rec.image_128,
                }
                self.env['art.move'].create(product_lines)

                order.write({'state': 'production'})
                # order.write({'invoice_status': 'to invoice'})

    def action_into_delivery(self):
        purchase_stock = self.env['stock.picking'].search([('origin', '=', self.name), ('state', '!=', 'cancel')])
        print(purchase_stock, "purchase stock")
        # Automatically validate the related stock pickings
        if purchase_stock:
            purchase_stock.action_set_quantities_to_reservation()
            purchase_stock.action_confirm()
            purchase_stock.button_validate()  # Validate move & increase stock
        move_type = self._context.get('default_move_type', 'in_invoice')
        for record in self:
            sale_stock = self.env['sale.order'].search([('name', '=', record.origin)], limit=1)
            delivery_vals = {
                'partner_id': record.client_id.id,
                'scheduled_date': record.delivery_schedule_date,
                'date_deadline': record.delivery_deadline,
                'delivery_location': record.delivery_location,
                "collection_agent": record.delivery_agent_id.id,
                'origin': record.origin,
                'name': record.origin,
                'is_final_delivery': True,
                'delivery_date': record.delivery_date,
                'location_dest_id': record.location_direct_dest_id.id,
                'picking_payment_term_id': sale_stock.payment_term_id.id if sale_stock else False,
            }
            delivery_record = self.env['collection.details'].create(delivery_vals)
            for rec in record.order_line:
                delivery_lines = {
                    'collection_id': delivery_record.id,
                    'product_id': rec.product_id.id,
                    'demand_quantity': rec.ordered_quantity,
                    'ordered_quantity': rec.ordered_quantity,
                    'image_128': rec.image_128,
                }
                self.env['collection.product.line'].create(delivery_lines)
            sale_records = self.env['sale.order'].search([('name', '=', record.origin)])
            for rec in sale_records.checklist_ids:
                checklist_lines = {
                    'collection_id': delivery_record.id,
                    'name': rec.name,
                }
                self.env['collection.check'].create(checklist_lines)
            record.write({'state': 'delivery'})
            record.write({'invoice_status': 'to invoice'})
            # stock_picking_model = self.env['stock.picking']
            # stock_move_model = self.env['stock.move']
            # picking_type = self.env.ref('stock.picking_type_out')  # Delivery Orders
            # location_src = self.env.ref('stock.stock_location_stock')  # Company Internal
            # location_dest = self.env.ref('stock.stock_location_customers')  # Customers
            #
            # for order in self:
            #     rfq_product_ids = order.order_line.mapped('product_id').ids
            #     # Find Sale Order delivery pickings (stock.picking with origin = sale order name)
            #     sale_pickings = self.env['stock.picking'].search([
            #         ('origin', '=', self.origin),
            #         ('state', 'not in', ['done', 'cancel']),
            #         ('picking_type_id.code', '=', 'outgoing'),  # delivery pickings
            #     ])
            #     for picking in sale_pickings:
            #         # Only unreserve moves for the products from the RFQ
            #         moves_to_unreserve = picking.move_ids.filtered(
            #             lambda move: move.product_id.id in rfq_product_ids and move.state not in ['done', 'cancel'])
            #         for move in moves_to_unreserve:
            #             if move.state not in ['done', 'cancel']:
            #                 move._action_cancel()
            #             # Step 1: Create Picking
            #     picking = stock_picking_model.create({
            #         'partner_id': order.partner_id.id,
            #         'picking_type_id': picking_type.id,
            #         'origin': order.origin,
            #         'Art_print_origin': 'AP',
            #         'is_purchase_hand_over': True,
            #         'art_attachment_ids': [(6, 0, order.art_attachment_ids.ids)],
            #         'attachment_url': order.art_link,
            #         'location_id': location_src.id,
            #         'location_dest_id': location_dest.id,
            #     })
            #
            #     # Step 2: Create Moves
            #     for line in order.order_line:
            #         stock_move_model.create({
            #             'picking_id': picking.id,
            #             'name': line.name or line.product_id.display_name,
            #             'product_id': line.product_id.id,
            #             'product_uom_qty': line.ordered_quantity,
            #             'ordered_qty': line.ordered_quantity,
            #             'product_uom': line.product_uom.id,
            #             'location_id': location_src.id,
            #             'location_dest_id': location_dest.id,
            #             'quantity_done':line.ordered_quantity,
            #         })
            #
            #     # Step 3: Confirm → Assign → Validate the Picking (This reduces stock)
            #     picking.action_confirm()
            #     picking.action_assign()
            #     picking.qc_approved()
            #     picking.action_set_quantities_to_reservation()
            #     picking.button_validate()
                # if picking.state == 'assigned':
                #     picking.button_validate()

    # def action_into_delivery(self):
    #     purchase_stock = self.env['stock.picking'].search([('origin', '=', self.name), ('state', '!=', 'cancel')])
    #     print(purchase_stock, "purchase stock")
    #     # Automatically validate the related stock pickings
    #     if purchase_stock:
    #         purchase_stock.action_set_quantities_to_reservation()
    #         purchase_stock.action_confirm()
    #         purchase_stock.button_validate()  # Validate move & increase stock
    #     move_type = self._context.get('default_move_type', 'in_invoice')
    #     for record in self:
    #         sale_stock = self.env['sale.order'].search([('name', '=', record.origin)], limit=1)
    #         delivery_vals = {
    #             'partner_id': record.partner_id.id,
    #             'scheduled_date': record.delivery_schedule_date,
    #             'date_deadline': record.delivery_deadline,
    #             'delivery_location': record.delivery_location,
    #             'collection_agent': record.delivery_agent_id.id,
    #             'origin': record.origin,
    #             'name': record.origin,
    #             'is_final_delivery': True,
    #             'delivery_date': record.delivery_date,
    #             'picking_payment_term_id': sale_stock.payment_term_id.id if sale_stock else False,
    #         }
    #         delivery_record = self.env['collection.details'].create(delivery_vals)
    #         for rec in record.order_line:
    #             delivery_lines = {
    #                 'collection_id': delivery_record.id,
    #                 'product_id': rec.product_id.id,
    #                 'demand_quantity': rec.ordered_quantity,
    #             }
    #             self.env['collection.product.line'].create(delivery_lines)
    #         sale_records = self.env['sale.order'].search([('name', '=', record.origin)])
    #         for rec in sale_records.checklist_ids:
    #             checklist_lines = {
    #                 'collection_id': delivery_record.id,
    #                 'name': rec.name,
    #             }
    #             self.env['collection.check'].create(checklist_lines)
    #         record.write({'state': 'delivery'})
    #         record.write({'invoice_status': 'to invoice'})
    #         stock_picking_model = self.env['stock.picking']
    #         stock_move_model = self.env['stock.move']
    #         picking_type = self.env.ref('stock.picking_type_out')  # Delivery Orders
    #         location_src = self.env.ref('stock.stock_location_stock')  # Company Internal
    #         location_dest = self.env.ref('stock.stock_location_customers')  # Customers
    #
    #         for order in self:
    #             rfq_product_ids = order.order_line.mapped('product_id').ids
    #             # Find Sale Order delivery pickings (stock.picking with origin = sale order name)
    #             sale_pickings = self.env['stock.picking'].search([
    #                 ('origin', '=', self.origin),
    #                 ('state', 'not in', ['done', 'cancel']),
    #                 ('picking_type_id.code', '=', 'outgoing'),  # delivery pickings
    #             ])
    #             for picking in sale_pickings:
    #                 # Only unreserve moves for the products from the RFQ
    #                 moves_to_unreserve = picking.move_ids.filtered(
    #                     lambda move: move.product_id.id in rfq_product_ids and move.state not in ['done', 'cancel'])
    #                 for move in moves_to_unreserve:
    #                     if move.state not in ['done', 'cancel']:
    #                         move._action_cancel()
    #                 # Step 1: Create Picking
    #             picking = stock_picking_model.create({
    #                 'partner_id': order.partner_id.id,
    #                 'picking_type_id': picking_type.id,
    #                 'origin': order.origin,
    #                 'Art_print_origin': 'AP',
    #                 'is_purchase_hand_over': True,
    #                 'art_attachment_ids': [(6, 0, order.art_attachment_ids.ids)],
    #                 'attachment_url': order.art_link,
    #                 'location_id': location_src.id,
    #                 'location_dest_id': location_dest.id,
    #             })
    #
    #             # Step 2: Create Moves
    #             for line in order.order_line:
    #                 stock_move_model.create({
    #                     'picking_id': picking.id,
    #                     'name': line.name or line.product_id.display_name,
    #                     'product_id': line.product_id.id,
    #                     'product_uom_qty': line.ordered_quantity,
    #                     'ordered_qty': line.ordered_quantity,
    #                     'product_uom': line.product_uom.id,
    #                     'location_id': location_src.id,
    #                     'location_dest_id': location_dest.id,
    #                     'quantity_done': line.ordered_quantity,
    #                 })
    #
    #             # Step 3: Confirm and Assign the Picking
    #             picking.action_confirm()
    #             picking.action_assign()
    #             # Step 4: Ensure quantities are set for validation
    #             for move in picking.move_ids:
    #                 move.quantity_done = move.product_uom_qty
    #             # Step 5: Validate the Picking with force validation if needed
    #             picking.button_validate()

    def action_into_qc(self):
        """Move PO to Ready for Delivery & Create Stock Picking"""
        stock_picking_model = self.env['stock.picking']
        stock_move_model = self.env['stock.move']
        company_warehouse_location = self.env.ref('stock.stock_location_stock')  # Company Internal Stock
        for order in self:
            picking = stock_picking_model.create({
                'partner_id': order.partner_id.id,
                'picking_type_id': self.env.ref('stock.picking_type_out').id,  # Delivery Order Type
                'origin': order.origin,
                'Art_print_origin': 'AP',
                'is_purchase_hand_over': True,
                'art_attachment_ids':[(6, 0, order.art_attachment_ids.ids)],
                'attachment_url':self.art_link,
            })

            # Create stock move for each product
            for line in order.order_line:
                stock_move_model.create({
                    'picking_id': picking.id,
                    'name': line.name,
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.product_qty,
                    'ordered_qty': line.ordered_quantity,
                    'product_uom': line.product_uom.id,
                    'location_id': company_warehouse_location.id,  # Set company warehouse as source
                    'location_dest_id': self.env.ref('stock.stock_location_customers').id,  # Customer Location
                })
            sale_records = self.env['sale.order'].search([('name', '=', order.origin)])
            for rec in sale_records.checklist_ids:
                checklist_lines = {
                    'qc_id': picking.id,
                    'name': rec.name,

                }
                self.env['qc.check.stock'].create(checklist_lines)

            order.write({'state': 'qc'})
            # order.write({'invoice_status': 'to invoice'})
        # for order in self:
        #     stock_rec = self.env['stock.picking'].search([('origin', '=', self.origin)])
        #     print(stock_rec, "stock")
        #     for rec in stock_rec:
        #         rec.is_purchase_hand_over = True
        #         rec.Art_print_origin = 'AP'
        #     order.write({'state': 'qc'})

    def _compute_collection_done(self):
        for order in self:
            collection_rec = self.env['collection.details'].search([
                ('name', '=', order.name),
                ('state', '=', 'hand_over')
            ])
            order.check_collection_done = bool(collection_rec)

    def write(self, vals):
        # Capture the state of the records before the write
        previous_states = {record.id: record.state for record in self}

        # Perform the write operation
        result = super(CustomerInherit, self).write(vals)

        # Check if state has changed to 'purchase' or needs an update
        # for record in self:
        #     if record.state == 'purchase':  # Ensure we're only processing the correct state transition
        #         print(previous_states, "previous")
        #
        #         # Find the existing collection.details record (if any)
        #         collection_rec = self.env['collection.details'].search([
        #             ('name', '=', record.name),  # Ensure we're looking for the same order name
        #         ])
        #
        #         if collection_rec:
        #             # Update the existing collection details record
        #             self._update_collection_details(collection_rec, record)
        #         else:
        #             # Create a new collection details record if not found
        #             self._create_collection_details(record)

        return result

    def _update_collection_details(self, collection_rec, order):
        if order.production_need_or_not=='needed':

            # Update existing collection details
            collection_rec.description = f"Updated Collection for picking {order.name}"
            collection_rec.date_deadline = order.date_planned
            collection_rec.sale_ref = order.origin
            # Optionally, update other fields as needed
            collection_rec.write({
                'description': f"Updated Collection for picking {order.name}",
                'date_deadline': order.date_planned,
                'collection_agent': order.collection_agent_id.id,
                'name': order.name,
                'origin': order.origin,
                'ref': order.name,
                'delivery_location': order.collection_location,
                'delivery_date': order.delivery_date,
                'scheduled_date': order.collection_schedule_date,
                'is_purchase': True,

            })
            # Remove existing product lines before adding new ones (optional)
            collection_rec.product_line_ids.unlink()
            # Create the updated product lines for the collection
            for rec in order.order_line:
                product_lines = {
                    'collection_id': collection_rec.id,
                    'product_id': rec.product_id.id,
                    'description': rec.name,
                    'demand_quantity': rec.product_qty,
                    'ordered_quantity': rec.ordered_quantity,
                    'image_128': rec.image_128,
                }
                self.env['collection.product.line'].create(product_lines)

    def action_into_collection(self):
        if self.production_need_or_not=='needed':
            self.write({'invoice_status': 'to invoice'})
            self.write({'state': 'collection'})
        # Create a new collection details record
            collection_vals = {
                'name': self.name,
                'description': f"Collection for picking {self.name}",
                'partner_id': self.partner_id.id,
                'client_id': self.client_id.id,
                'collection_agent': self.collection_agent_id.id,
                'date_deadline': self.date_planned,
                'origin': self.origin,
                'collection_location_id': self.collection_location_id.id,
                'delivery_date': self.delivery_date,
                'scheduled_date': self.collection_schedule_date,
                'location_dropped_id': self.location_dest_id.id,
                'art_attachment_ids': [(6, 0, self.art_attachment_ids.ids)],
                'is_purchase': True,
            }
            collection_record = self.env['collection.details'].create(collection_vals)

            # Create the product lines for the collection
            for rec in self.order_line:
                product_lines = {
                    'collection_id': collection_record.id,
                    'product_id': rec.product_id.id,
                    'description': rec.name,
                    'demand_quantity': rec.product_qty,
                    'ordered_quantity': rec.ordered_quantity,
                    'image_128': rec.image_128,
                    # 'done_quantity': 12,  # Adjust as necessary
                }
                self.env['collection.product.line'].create(product_lines)
            sale_records=self.env['sale.order'].search([('name','=',self.origin)])
            for rec in sale_records.checklist_ids:
                checklist_lines = {
                    'collection_id': collection_record.id,
                    'name': rec.name,
                    # 'done_quantity': 12,  # Adjust as necessary
                }
                self.env['collection.check'].create(checklist_lines)

    def action_view_collection_details(self):
        collection_records = self.env['collection.details'].search([('name', '=', self.name)])
        if collection_records:
            return {
                'name': 'Collection Details',
                'type': 'ir.actions.act_window',
                'res_model': 'collection.details',
                'view_mode': 'form',
                'res_id': collection_records.id,
            }

    def redirect_to_collection_map(self):
        if self.collection_location:
            # Construct the Google Maps URL with the delivery location coordinates
            map_url = f"https://www.google.com/maps/search/?api=1&query={self.collection_location}"
            return {
                'type': 'ir.actions.act_url',
                'url': map_url,
                'target': 'new',
            }
        else:
            print("Delivery location not specified.")






class Purchaseorderlineinherit(models.Model):
    _inherit = "purchase.order.line"

    ordered_quantity = fields.Float(string="Ordered Quantity")
    image_128 = fields.Image(string="Image")
    selling_price=fields.Float("Selling Price")


    @api.depends('invoice_lines.move_id.state', 'invoice_lines.quantity', 'qty_received', 'product_uom_qty',
                 'order_id.state')
    def _compute_qty_invoiced(self):
        for line in self:
            # compute qty_invoiced
            qty = 0.0
            for inv_line in line._get_invoice_lines():
                if inv_line.move_id.state not in ['cancel'] or inv_line.move_id.payment_state == 'invoicing_legacy':
                    if inv_line.move_id.move_type == 'in_invoice':
                        qty += inv_line.product_uom_id._compute_quantity(inv_line.quantity, line.product_uom)
                    elif inv_line.move_id.move_type == 'in_refund':
                        qty -= inv_line.product_uom_id._compute_quantity(inv_line.quantity, line.product_uom)
            line.qty_invoiced = qty

            # compute qty_to_invoice
            if line.order_id.state in ['purchase', 'done', 'production', 'delivery', 'qc','collection']:
                if line.product_id.purchase_method == 'purchase':
                    line.qty_to_invoice = line.product_qty - line.qty_invoiced
                else:
                    line.qty_to_invoice = line.qty_received - line.qty_invoiced
            else:
                line.qty_to_invoice = 0

    @api.onchange('product_id')
    def onchange_sake_product_image(self):
        for line in self:
            # Set image from product
            line.image_128 = line.product_id.image_1920

            # Always override with 5% purchase tax
            tax_5_percent = self.env['account.tax'].search([
                ('amount', '=', 5),
                ('type_tax_use', '=', 'purchase')
            ], limit=1)
            if tax_5_percent:
                line.taxes_id = [(6, 0, tax_5_percent.ids)]

    @api.model
    def create(self, vals):
        # Always override with 5% purchase tax
        tax_5_percent = self.env['account.tax'].search([
            ('amount', '=', 5),
            ('type_tax_use', '=', 'purchase')
        ], limit=1)
        if tax_5_percent:
            vals['taxes_id'] = [(6, 0, tax_5_percent.ids)]
        return super(Purchaseorderlineinherit, self).create(vals)

    def write(self, vals):
        # Always override with 5% purchase tax even on update
        tax_5_percent = self.env['account.tax'].search([
            ('amount', '=', 5),
            ('type_tax_use', '=', 'purchase')
        ], limit=1)
        if tax_5_percent:
            vals['taxes_id'] = [(6, 0, tax_5_percent.ids)]
        return super(Purchaseorderlineinherit, self).write(vals)

    @api.depends('invoice_lines.move_id.state', 'invoice_lines.quantity', 'qty_received', 'product_uom_qty',
                 'order_id.state')
    def _compute_qty_invoiced(self):
        for line in self:
            # compute qty_invoiced
            qty = 0.0
            for inv_line in line._get_invoice_lines():
                if inv_line.move_id.state not in ['cancel'] or inv_line.move_id.payment_state == 'invoicing_legacy':
                    if inv_line.move_id.move_type == 'in_invoice':
                        qty += inv_line.product_uom_id._compute_quantity(inv_line.quantity, line.product_uom)
                    elif inv_line.move_id.move_type == 'in_refund':
                        qty -= inv_line.product_uom_id._compute_quantity(inv_line.quantity, line.product_uom)
            line.qty_invoiced = qty

            # compute qty_to_invoice
            if line.order_id.state in ['purchase', 'done', 'delivery', 'production', 'qc','collection']:
                print(line.order_id.state, "order state")
                if line.product_id.purchase_method == 'purchase':
                    line.qty_to_invoice = line.product_qty - line.qty_invoiced
                else:
                    line.qty_to_invoice = line.qty_received - line.qty_invoiced
            else:
                line.qty_to_invoice = 0


# class StockPicking(models.Model):
#     _inherit = 'stock.picking'
#
#     def button_validate(self):
#         """ Override the Validate button to decrease the done quantity in stock.quant """
#         # res = super(StockPicking, self).button_validate()  # Call the original validate function
#
#         stock_quant = self.env['stock.quant']
#
#         for picking in self:
#             for move in picking.move_ids_without_package:
#                 product = move.product_id
#                 done_qty = move.quantity_done
#                 location = move.location_id
#
#                 # Find the stock quant record for the product at the location
#                 quant = stock_quant.search([
#                     ('product_id', '=', product.id),
#                     ('location_id', '=', location.id)
#                 ], limit=1)
#                 print(quant,"quant")
#
#                 if quant:
#                     quant.inventory_quantity = done_qty
#                     # Reduce the on-hand quantity
#                     new_quantity = quant.quantity - done_qty
#                     print(new_quantity,"new qty")
#                     quant.write({'quantity': new_quantity})

        # return res
#
#     def button_validate(self):
#         print("hiiii")
#         """Super Validate the Stock Picking & Ensure Quantity is Set Based on Origin (SO or PO)"""
#         for picking in self:
#             print("1")
#             for move in picking.move_ids_without_package:
#                 print("2")
#                 if move.quantity_done == 0:  # If done quantity is not set
#                     move.quantity_done = move.product_uom_qty  # Set done quantity equal to reserved quantity
#                 print("3")
#                 # Decrease On-Hand Quantity if Origin is a Sale Order (SO)
#                 if picking.origin and picking.origin.startswith("S0"):
#                     print("4")
#                     move.product_id.qty_available -= move.quantity_done
#                     print(move.product_id.qty_available,"move.product_id.qty_available")
#
#                 # Increase On-Hand Quantity if Origin is a Purchase Order (PO)
#                 elif picking.origin and picking.origin.startswith("P0"):
#                     move.product_id.qty_available += move.quantity_done
#
#             # Perform the default validation
#             res = super(StockPicking, self).button_validate()
#             return res