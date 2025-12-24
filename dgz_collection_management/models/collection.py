from email.policy import default
from xml import etree
from datetime import datetime


from odoo import models, fields,api,_
from odoo.exceptions import AccessError, UserError


class CollectionDetails(models.Model):
    _name = 'collection.details'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Collection Details'
    _rec_name = 'seq'
    _order = 'create_date desc'

    seq=fields.Char(string="Sequience")
    name = fields.Char(string="Name", required=True)
    description = fields.Text(string="Description")
    partner_id=fields.Many2one('res.partner',"Customer")
    client_id=fields.Many2one('res.partner',string="Client")

    production_vendor_id = fields.Many2one(
        'res.partner',
        string='Production Vendor',
        domain="[('supplier_rank', '>', 0)]"
    )
    collection_agent=fields.Many2one('res.users',"Collection Agent")
    scheduled_date=fields.Datetime("Schedule Date")
    date_deadline=fields.Datetime(" Deadline")
    active = fields.Boolean(string="Active", default=True)
    sale_ref=fields.Char(string="Source Document")
    delivery_location=fields.Char("Delivery Location")
    delivery_date=fields.Datetime(string="Delivery Date")
    delivery_location_normalized = fields.Char(
        string="Normalized Delivery Location",
        compute="_compute_delivery_location_normalized",
        store=True,
        index=True
    )
    vendor_phone = fields.Char(related='production_vendor_id.phone', string="Phone")
    customer_phone = fields.Char(related='partner_id.phone', string="Phone")
    product_image=fields.Binary(string="Product image",required=True)
    origin=fields.Char(string="origin")
    ref=fields.Char(string="Ref")
    is_production_delivery=fields.Boolean(string="production",default=False)
    is_purchase=fields.Boolean(string="purchase",default=False)
    is_production_collection = fields.Boolean(string="collection production", default=False)

    state = fields.Selection(
        selection=[
            ('pending', 'Draft'),
            ('acknowledgement', 'Acknowledgement'),
            ('done', 'Collection Done'),
            ('delivery_done', 'Delivery Done'),
            ('into_production', 'In To Production'),
            ('dropped_ware_house', 'Dropped to Warehouse'),
            ('operation', 'Send TO Operation'),
            ('hand_over', 'QC Handover '),
            ('picking', 'Picking From warehouse'),
            ('cancel', 'Cancelled'),
        ],
        string="State",
        default='pending',
        tracking=True,
        help="State of the delivery operation."
    )

    # One2many field for product details
    product_line_ids = fields.One2many(
        comodel_name='collection.product.line',
        inverse_name='collection_id',
        string="Product Details",
        help="Details of products related to this collection."
    )

    picking_payment_term_id = fields.Many2one('account.payment.term', string='Payment Terms')
    is_payment_term=fields.Boolean(string='Is Payment Term',defualt=False)
    signed_by = fields.Char(string='Signed_by')
    sign = fields.Binary(string='Sign')
    is_final_delivery=fields.Boolean(string="Final Delivery",defualt=False)
    art_attachment_ids = fields.Many2many(
        'ir.attachment',
        'collection_art_attachment_ids_rel',
        'art_attachment_id',
        'attachment_id',
        string='Art Attachment'
    )
    attachment_url = fields.Char(string="Attachment URL")
    is_true = fields.Boolean(default=False)
    collection_image = fields.Binary(
        string="Collection Image",
    )
    delivery_image = fields.Binary(
        string="Delivery Image",
        required=True,
    )
    picking_image=fields.Binary(string="Warehouse Picking")
    dropped_warehouse_image=fields.Binary(string="Dropped Warehouse")
    box_count_empty = fields.Boolean(string="Is Box Count Empty", compute="_compute_box_count_empty", store=True)
    has_packed_items = fields.Boolean(
        string="Has Packed Items",
        compute="_compute_has_packed_items",
        store=True
    )
    is_direct_production=fields.Boolean(string="Direct production",defualt=False)
    customer_contact_name=fields.Char(string="Contact Name")
    customer_email=fields.Char(string="Email")
    customer_contact_phone=fields.Char(string="Phone")
    collection_checklist_ids=fields.One2many('collection.check','collection_id')
    location_dest_id = fields.Many2one(
        'stock.location', "Warehouse Location", store=True, readonly=False,
         states={'done': [('readonly', True)]})
    location_dropped_id = fields.Many2one(
        'stock.location',
        string="Dropped Warehouse Location",
        store=True)

    warning_note = fields.Char(
        string="Warning Note",
        compute="_compute_warning_note",
        store=False
    )
    collection_location_id = fields.Many2one(
        "vendor.collection.location",
        string="Collection Location",
    )
    delivery_location_id = fields.Many2one(
        "vendor.collection.location",
        string="Collection Location",
    )
    courier = fields.Char("Courier")

    is_direct_delivery = fields.Selection(
        [
            ('qc', 'Send to QC'),
            ('operation', 'Send to Operation'),
        ],
        string="Direct Delivery",
        default='qc'
    )

    def in_to_operation(self):
        self.write({'state': 'operation'})

    def print_delivery_note(self):
        return self.env.ref(
            'dgz_collection_management.action_report_delivery_note_collection'
        ).report_action(self)

    @api.depends('state')
    def _compute_warning_note(self):
        for rec in self:
            if rec.state == 'pending' and not rec.has_packed_items:
                if rec.name and rec.name.startswith('P0'):  # Inbound
                    rec.warning_note = _("⚠ Acknowledge this collection order.")
                elif rec.name and rec.name.startswith('S0'):  # Outbound
                    rec.warning_note = _("⚠ Acknowledge this delivery order.")
                else:
                    rec.warning_note = _("⚠ Acknowledge this order.")
            elif rec.state == 'acknowledgement':
                if rec.name and rec.name.startswith('P0'):  # Inbound
                    rec.warning_note = _(
                        "⚠ Collection is acknowledged, specify box count and set the packed items, proceed to collection.")
                elif rec.name and rec.name.startswith('S0'):  # Outbound
                    rec.warning_note = _(
                        "⚠ Delivery is acknowledged,add warehouse location, specify box count and set the packed items and upload picking image,proceed to picking from ware house.")
                else:
                    rec.warning_note = _("⚠ set the packed items, and specify the box count,proceed to collection")
            elif rec.state == 'done':
                rec.warning_note = _("✅ Collection completed successfully,proceed dropped to ware house")
            elif rec.state == 'delivery_done' and rec.is_final_delivery == True:
                rec.warning_note = _("✅ Delivery completed")
            elif rec.state == 'delivery_done':
                rec.warning_note = _("✅ Items successfully handed over to production.")
            elif rec.state == 'into_production':
                rec.warning_note = _("⚠ Items moved into production")
            elif rec.state == 'dropped_ware_house':
                rec.warning_note = _("⚠ Items dropped to warehouse, proceed to qc hand over")
            elif rec.state == 'hand_over':
                rec.warning_note = _("⚠ Items handed over to QC")
            elif rec.state == 'picking':
                rec.warning_note = _("⚠ Items are being picked from warehouse,upload delivery image proceed to delivery done")
            elif rec.state == 'cancel':
                rec.warning_note = _("❌ Collection has been cancelled")
            else:
                rec.warning_note = False

    @api.depends('product_line_ids.box_count')
    def _compute_box_count_empty(self):
        for record in self:
            record.box_count_empty = any(line.box_count for line in record.product_line_ids)

    def picking_stock(self):
        self.write({'state': 'picking'})
        stock_picking_model = self.env['stock.picking']
        stock_move_model = self.env['stock.move']
        picking_type = self.env.ref('stock.picking_type_out')  # Delivery Orders
        location_src = self.location_dest_id
        location_dest = self.env.ref('stock.stock_location_customers')  # Customers
        for order in self:
            picking = stock_picking_model.create({
                'partner_id': order.partner_id.id,
                'picking_type_id': picking_type.id,
                'origin': order.seq,
                'location_id': location_src.id,
                'location_dest_id': location_dest.id,
                # 'from_sale_order': True,
            })
            # Step 2: Create Moves
            for line in order.product_line_ids:
                # product_variant = line.product_id.product_variant_id
                stock_move_model.create({
                    'picking_id': picking.id,
                    'name': line.product_id.display_name,
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.demand_quantity,
                    'ordered_qty': line.ordered_quantity,
                    # 'product_uom': line.product_uom.id,
                    'location_id': location_src.id,
                    'location_dest_id': location_dest.id,
                    'quantity_done': line.demand_quantity,
                })
            # Step 3: Confirm → Assign → Validate the Picking (This reduces stock)
            picking.action_confirm()
            picking.action_assign()
            picking.action_set_quantities_to_reservation()
            picking.button_validate()

    @api.depends('product_line_ids.packed')
    def _compute_has_packed_items(self):
        for picking in self:
            picking.has_packed_items = any(line.packed for line in picking.product_line_ids)

    def dropped_warehouse(self):
        self.write({'state': 'dropped_ware_house'})
        if self.is_production_collection == True:
            stock_picking_model = self.env['stock.picking']
            stock_move_model = self.env['stock.move']
            picking_type_in = self.env.ref('stock.picking_type_in')  # Receipts
            location_src = self.env.ref('stock.stock_location_customers')  # Customers# Customers
            location_dest = self.location_dest_id  # Company Internal

            for order in self:
                # Create incoming picking
                picking = stock_picking_model.create({
                    'partner_id': order.partner_id.id,
                    'picking_type_id': picking_type_in.id,
                    'origin': order.seq,
                    'location_id': self.location_dest_id.id,
                    'location_dest_id': location_dest.id,
                    # 'from_sale_order': True,
                })

                # Create incoming moves
                for line in order.product_line_ids:
                    # product_variant = line.product_id.product_variant_id
                    stock_move_model.create({
                        'picking_id': picking.id,
                        'name': line.product_id.display_name,
                        'product_id': line.product_id.id,
                        'product_uom_qty': line.demand_quantity,
                        'ordered_qty': line.ordered_quantity,
                        # 'product_uom': line.product_uom.id,
                        'location_id': location_src.id,
                        'location_dest_id': location_dest.id,
                        'quantity_done': line.demand_quantity,
                    })

                # Confirm and validate the return picking
                picking.action_confirm()
                picking.action_assign()
                picking.action_set_quantities_to_reservation()
                picking.button_validate()



    @api.depends('sale_ref')
    def _compute_fields(self):
        for record in self:
            sale_order = self.env['sale.order'].search([('name', '=', record.sale_ref)], limit=1)
            if sale_order:
                record.partner_id = sale_order.partner_id
                record.delivery_date = sale_order.delivery_date
                record.delivery_location = sale_order.delivery_location
                record.collection_agent = sale_order.collection_agent

            else:
                record.partner_id = False  # Clear field if no match
                record.delivery_date = False
                record.delivery_location = False
                record.collection_agent = False

                # Clear field if no match


    def action_print_purchase_order(self):
        """Print the corresponding purchase order report based on purchase_ref."""
        self.ensure_one()

        # Find the purchase order based on sale_ref
        purchase_order = self.env['purchase.order'].search([('name', '=', self.name)], limit=1)

        if purchase_order:
            # Trigger the print action for the purchase order
            return self.env.ref('purchase.action_report_purchase_order').report_action(purchase_order)
        else:
            raise UserError("No purchase order found for the given reference.")


    #
    # @api.depends('collection_carton_count', 'collection_carton_weight')
    # def _compute_collection_total_weight(self):
    #     for record in self:
    #         record.total_collection_carton_weight = record.collection_carton_count * record.collection_carton_weight
    #
    # @api.model
    # def create(self, vals):
    #     vals['seq'] = self.env['ir.sequence'].next_by_code('my_collection_details')
    #     return super(CollectionDetails, self).create(vals)

    @api.model
    def create(self, vals):
        # Set sequence number based on name field
        if vals.get('name', '').startswith('S0'):
            vals['seq'] = self.env['ir.sequence'].next_by_code('my_outbound_collection_details')
        elif vals.get('name', '').startswith('P0'):
            vals['seq'] = self.env['ir.sequence'].next_by_code('my_inbound_collection_details')
        else:
            vals['seq'] = self.env['ir.sequence'].next_by_code(
                'my_inbound_collection_details')  # Default to CL if name is not specified

        return super(CollectionDetails, self).create(vals)


    @api.depends('delivery_location')
    def _compute_delivery_location_normalized(self):
        for record in self:
            record.delivery_location_normalized = (record.delivery_location or '').strip().lower()


    # @api.onchange('name')
    # def _onchange_name(self):
    #     """ Restrict state options when name contains 'WH/OUT' """
    #     if self.name and 'WH/OUT' in self.name:
    #         self.state = 'pending'  # Default to pending if it matches
    #         return {'domain': {'state': [('state', 'in', ['pending', 'done', 'cancel'])]}}
    #     else:
    #         return {'domain': {'state': []}}  # Reset domain to allow all options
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

    # def action_preview_sale_order(self):
    #     self.ensure_one()
    #
    #     if not self.origin:
    #         return False
    #
    #     sale_order = self.env['sale.order'].search(
    #         [('name', '=', self.origin)],
    #         limit=1
    #     )
    #
    #     if not sale_order:
    #         return False
    #     sale.action_report_saleorder
    #
    #     return sale_order.action_preview_sale_order()
    def action_print_sale_order(self):
        self.ensure_one()
        if self.origin[0]== 'S':
            sale_order = self.env['sale.order'].search(
                [('name', '=', self.origin)],
                limit=1
            )

            if not sale_order:
                return False

            return self.env.ref(
                'sale.action_report_saleorder'
            ).report_action(sale_order)
        elif self.name[0]=='S':
            sale_order = self.env['sale.order'].search(
                [('name', '=', self.name)],
                limit=1
            )

            if not sale_order:
                return False

            return self.env.ref(
                'sale.action_report_saleorder'
            ).report_action(sale_order)


    def action_acknowledgement(self):
        self.write({'state': 'acknowledgement', 'is_true': True})

    def done_delivery(self):
        for rec in self:
            # === Existing logic ===
            if rec.is_production_delivery:
                production_rec = self.env['art.print'].search([('name', '=', rec.origin)])
                production_rec.state = 'progress'
                rec.write({'state': 'delivery_done'})
            elif rec.is_final_delivery:
                rec.write({'state': 'delivery_done'})
            else:
                rec.write({'state': 'done'})

            # === New logic: update sale.order.line.delivered_qty ===
            if rec.name and rec.is_final_delivery == True:  # assuming rec.name == sale.order.name
                sale_order = self.env['sale.order'].search([('name', '=', rec.name)], limit=1)
                if sale_order:
                    for line in rec.product_line_ids:
                        sale_lines = sale_order.order_line.filtered(
                            lambda l: l.product_id == line.product_id
                        )
                        if sale_lines:
                            for sl in sale_lines:
                                sl.delivered_qty += line.demand_quantity

    def in_to_production(self):
        self.write({'state': 'into_production'})
        for rec in self:
            delivery_vals = {
                'partner_id': rec.production_vendor_id.id,
                # 'collection_agent': rec.collection_agent_id.id,
                # 'scheduled_date': rec.scheduled_date,
                # 'date_deadline': rec.date_done,
                'origin': rec.name,
                'collection_location': rec.delivery_location,
                'del_ref':rec.origin,
                'state':'draft',
                'ref':rec.ref,
            }
            delivery_record = self.env['art.print'].create(delivery_vals)
            # Create the product lines for the collection
            for recline in rec.product_line_ids:
                product_lines = {
                    'art_id': delivery_record.id,
                    'product_id': recline.product_id.id,
                    'product_uom_qty': recline.demand_quantity,
                    # 'image_128': recline.image_128,
                }
                self.env['art.move'].create(product_lines)
    def cancel_delivery(self):
        self.write({'state': 'cancel'})

    def hand_over(self):
        self.write({'state': 'hand_over'})
        stock_rec = self.env['stock.picking'].search([('origin', '=', self.name)])
        location_dest_id=self.location_dest_id
        # prod_rec = self.env['art.print'].search([('name', '=', self.origin)])
        # if prod_rec:
        #     stock_rec.Art_print_origin = self.name
        if self.origin.startswith('AP'):
            stock_picking_model = self.env['stock.picking']
            stock_move_model = self.env['stock.move']
            company_warehouse_location = self.env.ref('stock.stock_location_stock')  # Company Internal Stock
            for order in self:
                picking = stock_picking_model.create({
                    'partner_id': order.partner_id.id,
                    'picking_type_id': self.env.ref('stock.picking_type_out').id,  # Delivery Order Type
                    'origin': order.sale_ref,
                    'Art_print_origin': order.origin,
                    'is_purchase_hand_over': True,
                    'delivery_date': order.delivery_date,
                    'location_id':location_dest_id.id,
                })
                # Create stock move for each product
                for line in order.product_line_ids:
                    stock_move_model.create({
                        'picking_id': picking.id,
                        'name': "production",
                        'product_id': line.product_id.id,
                        'product_uom_qty': line.demand_quantity,
                        'box_count': line.box_count,
                        'ordered_qty':line.ordered_quantity,
                        # 'product_uom': line.product_uom.id,
                        'location_id': location_dest_id.id,  # Set company warehouse as source
                        'location_dest_id': self.env.ref('stock.stock_location_customers').id,  # Customer Location
                    })

                for rec in order.collection_checklist_ids:
                    checklist_lines = {
                        'qc_id': picking.id,
                        'name': rec.name,

                    }
                    self.env['qc.check.stock'].create(checklist_lines)

        else:
            for rec in stock_rec:
                rec.is_purchase_hand_over = True
                rec.del_ref = self.origin
                rec.client_id=self.client_id.id
                rec.delivery_date = self.delivery_date
                rec.location_dest_id = self.location_dropped_id.id
                rec.attachment_picking_ids = self.art_attachment_ids.ids
                for move in rec.move_ids_without_package:
                    # Find the corresponding product in product_line_ids
                    product_line = self.product_line_ids.filtered(lambda p: p.product_id == move.product_id)
                    if product_line:
                        move.box_count = product_line.box_count  # Assign corresponding box_count
                        move.ordered_qty = product_line.ordered_quantity  # Assign corresponding ordered_qty
                for record in self.collection_checklist_ids:
                    checklist_lines = {
                        'qc_id': rec.id,
                        'name': record.name,
                    }
                    self.env['qc.check.stock'].create(checklist_lines)





    def delivery_success(self):
        delivery_records = self.env['stock.picking'].search([('origin', '=', self.name)])
        if delivery_records:
            return {
                'name': 'Delivery Records',
                'type': 'ir.actions.act_window',
                'res_model': 'stock.picking',
                'view_mode': 'form',
                'res_id': delivery_records.id,
            }

    # def redirect_to_map(self):
    #     if self.delivery_location:
    #         # Construct the Google Maps URL with the delivery location coordinates
    #         map_url = f"https://www.google.com/maps/search/?api=1&query={self.delivery_location}"
    #         return {
    #             'type': 'ir.actions.act_url',
    #             'url': map_url,
    #             'target': 'new',
    #         }
    #     else:
    #         print("Delivery location not specified.")

    def _has_salesman_access(self):
        return self.env.user.has_group('dgz_collection_management.nazme_delivery_user_administrator')

    def receipt_details(self):
        receipt_records = self.env['purchase.order'].search([('name', '=', self.name)])
        if receipt_records:
            return {
                'name': 'Purchase order',
                'type': 'ir.actions.act_window',
                'res_model': 'purchase.order',
                'view_mode': 'form',
                'res_id': receipt_records.id,
            }
    def qc_details(self):
        stock_rec=self.env['stock.picking'].search([('origin','=',self.sale_ref)])
        if stock_rec:
            return {
                'name': 'Quality Checking',
                'type': 'ir.actions.act_window',
                'res_model': 'stock.picking',
                'view_mode': 'form',
                'res_id': stock_rec.id,
            }

    def write(self, vals):

        res = super(CollectionDetails, self).write(vals)

        for order in self:
            # --- Logic based on order.origin ---
            custom_rec = self.env['sale.order.custom'].search([
                ('sale_order_number', '=', order.origin)
            ], limit=1)

            update_vals = {}

            # Prepare update_vals for fields that were modified
            if 'collection_image' in vals:
                update_vals['collection_attachment'] = order.collection_image
            if 'dropped_warehouse_image' in vals:
                update_vals['dropped_warehouse_attachment'] = order.dropped_warehouse_image
            if 'picking_image' in vals:
                update_vals['delivery_picking_warehouse'] = order.picking_image
            if 'delivery_image' in vals:
                update_vals['deliver_image'] = order.delivery_image

            if custom_rec:
                if update_vals:
                    custom_rec.write(update_vals)
                continue  # Skip further logic if custom_rec found

            # --- Logic based on order.name ---
            custom_rec_name = self.env['sale.order.custom'].search([
                ('sale_order_number', '=', order.name)
            ], limit=1)

            update_vals_name = {}

            if 'collection_image' in vals:
                update_vals_name['production_collection_attachment'] = order.collection_image
            if 'dropped_warehouse_image' in vals:
                update_vals_name['production_dropped_warehouse_attachment'] = order.dropped_warehouse_image
            if 'picking_image' in vals:
                update_vals_name['production_delivery_picking_warehouse'] = order.picking_image
            if 'delivery_image' in vals:
                update_vals_name['production_deliver_image'] = order.delivery_image

            if custom_rec_name:
                if update_vals_name:
                    custom_rec_name.write(update_vals_name)
                continue

            # --- Logic based on order.sale_ref ---
            custom_rec_del = self.env['sale.order.custom'].search([
                ('sale_order_number', '=', order.sale_ref)
            ], limit=1)

            vals_name = {}

            if 'collection_image' in vals:
                vals_name['production_collection_attachment'] = order.collection_image
            if 'dropped_warehouse_image' in vals:
                vals_name['production_dropped_warehouse_attachment'] = order.dropped_warehouse_image

            if custom_rec_del and vals_name:
                custom_rec_del.write(vals_name)

        return res

    # def write(self, vals):
    #     """When state changes to 'hand_over', update stock.picking boolean."""
    #     result = super(CollectionDetails, self).write(vals)
    #     if 'state' in vals and vals['state'] == 'hand_over':
    #         for record in self:
    #             if record.sale_ref and record.sale_ref.startswith("P0"):
    #                 # Find the corresponding receipt (incoming shipment)
    #                 stock_picking = self.env['stock.picking'].search([
    #                     ('origin', '=', record.sale_ref),  # Match with PO reference
    #                     ('picking_type_id.code', '=', 'incoming')  # Ensure it's a receipt
    #                 ], limit=1)
    #
    #                 if stock_picking:
    #                     stock_picking.is_purchase_hand_over = True
    #
    #     return result

    # def write(self, vals):
    #     if 'state' in vals:
    #
    #     # Perform the write operation with the updated values.
    #     return super(CollectionDetails, self).write(vals)
    #


    # @api.model_create_multi
    # def create(self, record):
    #     for rec in record:
    #         rec['name'] = self.env['ir.sequence'].next_by_code('product.reservation') or "Draft"
    #     result = super(CollectionDetails, self).create(record)
    #     return result

    # def write(self, vals):
    #     user = self.env.user
    #     if not user.has_group('dgz_nazme.group_operation_manager'):
    #         if 'collection_agent' in vals:
    #             raise AccessError(_("You are not allowed to modify the Collection Agent. Only an Operations Manager is allowed."))
    #     return super(CollectionDetails, self).write(vals)
    #



class CollectionProductLine(models.Model):
    _name = 'collection.product.line'
    _description = 'Collection Product Line'

    collection_id = fields.Many2one(
        comodel_name='collection.details',
        string="Collection",
        ondelete='cascade',
        help="The collection this product line belongs to."
    )
    product_id = fields.Many2one(
        comodel_name='product.product',
        string="Product",
        help="The product related to this collection line."
    )
    description=fields.Text(string="Description")
    demand_quantity = fields.Float(
        string="Purchase Quantity",
        help="Quantity of the  demand product."
    )
    ordered_quantity = fields.Float(
        string="Ordered Quantity",
        help="Quantity of the  demand product."
    )
    box_count=fields.Integer(string="Box count")
    packed=fields.Boolean(string="Packed")
    image_128 = fields.Image(string="Image")

    @api.onchange('product_id')
    def onchange_sake_product_image(self):
    	for product in self:
    		product.image_128 = product.product_id.image_1920


class CollectionChecklist(models.Model):
    _name = 'collection.check'

    name = fields.Char(string="Checklist Item", required=True)
    is_done = fields.Boolean(string="Done")
    collection_id = fields.Many2one('collection.details', string='collection deetails', ondelete='cascade')
