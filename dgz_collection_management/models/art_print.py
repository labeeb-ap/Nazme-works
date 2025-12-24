from odoo import fields,api,models,_
from odoo.exceptions import ValidationError


class ArtPrint(models.Model):
    _name = 'art.print'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'

    name = fields.Char()
    partner_id = fields.Many2one(
        'res.partner',
        string='Production Vendor',
        domain="[('supplier_rank', '>', 0)]"
    )
    client_id=fields.Many2one('res.partner',string="Client")
    sales_person = fields.Many2one(
        'res.users',
        string='Salesperson',
        compute='_compute_sales_person',
        store=True
    )

    @api.depends('del_ref')
    def _compute_sales_person(self):
        for rec in self:
            if rec.del_ref:
                sale = self.env['sale.order'].search([('name', '=', rec.del_ref)], limit=1)
                rec.sales_person = sale.user_id.id if sale else False
            else:
                rec.sales_person = False

    schedule_date = fields.Datetime('Schedule date')
    date_deadline = fields.Datetime('Deadline')
    stock_origin = fields.Char('Stock document')
    origin = fields.Char('Source document')
    operation_ids = fields.One2many('art.move', 'art_id')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('acknowledgement', 'Acknowledgement'),
        ('deliver_to_production', 'Delivery To Production'),
        ('progress', 'Under Production'),
        ('done', 'Production Completed'),
        ('production_collection', 'Production Collection'),
        ('send_to_qc', 'Send To QC'),
        ('operation', 'Send TO Operation'),
        ('cancel', 'Cancel')
    ], default='draft')
    collection_is_or_not = fields.Selection([('collection_wont', 'Dont need collection'), ('collection_want', 'Need collection')])
    del_ref=fields.Char(string="del ref")
    collection_agent=fields.Many2one('res.users',string="Collection Agent")
    collection_location=fields.Char(string="Collection Location")
    ref=fields.Char(string="ref")
    production_location = fields.Char(string="Production Location")
    before_production_delivery = fields.Selection(
        [('delivery_wont', 'Dont need Delivery'),('delivery_want', 'Need Delivery')],
        string="Before Production Delivery"
    )

    new_attachment = fields.Many2many('ir.attachment', string="Attachments", store=True)
    oversized_attachment_url = fields.Char(
        string="Attachment URL",
        help="Stores the link of an attachment if its size exceeds 5MB",
    )
    delivery_date=fields.Datetime(string="Order Delivery Date")
    pre_production_image = fields.Binary(
        string="Pre-Production Image",
        required=True,
    )
    direct_production=fields.Boolean(string="Direct production",defualt=False)
    is_return_record=fields.Boolean(string="Is Return Record",default=False)
    # production_carton_count = fields.Float(string="production Carton ")

    warning_note = fields.Char(
        string="Warning Note",
        compute="_compute_warning_note",
        store=False
    )

    collection_location_id = fields.Many2one(
        "vendor.collection.location",
        string="Collection Location",
    )
    production_location_id = fields.Many2one(
        "vendor.collection.location",
        string="Collection Location",
    )
    location_dest_id = fields.Many2one(
        'stock.location', "Picking Warehouse Location", store=True, )
    location_source_id = fields.Many2one(
        'stock.location', "Dropping Warehouse Location", store=True, )


    @api.constrains('collection_is_or_not', 'collection_agent')
    def _check_collection_agent_required(self):
        for rec in self:
            if rec.collection_is_or_not == 'collection_want' and not rec.collection_agent:
                raise ValidationError(_("Please assign a Collection Agent when collection is required."))
    @api.depends('state', 'collection_is_or_not', 'before_production_delivery')
    def _compute_warning_note(self):
        for rec in self:
            if rec.state == 'draft':
                rec.warning_note = _("⚠ Acknowledge this production order.")
            elif rec.state == 'acknowledgement' and (
                    rec.before_production_delivery == False or rec.before_production_delivery == 'delivery_wont'):
                rec.warning_note = _("⚠ Production order acknowledged, Mark as 'Under Production' when work starts.")
            elif rec.state == 'acknowledgement' and rec.before_production_delivery == 'delivery_want':
                rec.warning_note = _("⚠ Production order acknowledged, proceed to deliver to production.")
            elif rec.state == 'deliver_to_production':
                rec.warning_note = _("⚠ Delivering to production, production will begin once received")
            elif rec.state == 'progress':
                rec.warning_note = _("⚠ Production in progress, set to production completed when finished.")
            elif rec.state == 'done' and (
                    rec.collection_is_or_not == False or rec.collection_is_or_not == 'collection_wont'):
                rec.warning_note = _("✅ Production completed successfully, hand over to QC.")
            elif rec.state == 'done' and rec.collection_is_or_not == 'collection_want':
                rec.warning_note = _("✅ Production completed successfully, proceed to collection.")
            elif rec.state == 'production_collection':
                rec.warning_note = _("✅ Items are ready for collection, items en route to QC via collection.")
            elif rec.state == 'send_to_qc':
                rec.warning_note = _("✅ Items handed over to QC.")
            elif rec.state == 'cancel':
                rec.warning_note = _("❌ Production has been cancelled.")
            else:
                rec.warning_note = False

    # @api.onchange('partner_id')
    # def _onchange_partner_id(self):
    #     """Fetch the production location from the selected partner."""
    #     if self.partner_id:
    #         self.production_location = self.partner_id.street or "No location set"
    #         self.collection_location = self.partner_id.street or "No location set"
    #     else:
    #         self.production_location = False  # Clear the field if no partner is selected
    #


    # @api.depends('del_ref')
    # def _compute_attachments(self):
    #
    #     for record in self:
    #         sale_order = self.env['sale.order'].search([('name', '=', record.del_ref)], limit=1)
    #         if sale_order:
    #             record.delivery_date=sale_order.delivery_date
    #             record.new_attachment = [(6, 0, sale_order.attachment_ids.ids)]
    #             record.oversized_attachment_url=sale_order.oversized_attachment_url
    #         else:
    #             record.new_attachment = [(6, 0, [])]  # Clear field if no match

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('my_sequence_code')
        return super(ArtPrint, self).create(vals)


    def action_progress(self):
        """ Change state to 'confirm' when clicking 'Progress' """
        self.write({'state': 'progress'})
    def action_acknowledgement(self):
        """ Change state to 'confirm' when clicking 'Progress' """
        self.write({'state': 'acknowledgement'})
    def action_production_collection(self):
        self.write({'state': 'production_collection'})
        if self.collection_is_or_not == 'collection_want':
            for rec in self.operation_ids:
                if rec.qty_done <= 0:
                    raise ValidationError(
                        "Production Quantity  cannot be zero."
                    )
            collections = self.env['collection.details'].create({'production_vendor_id': self.partner_id.id,
                                                                 'partner_id': self.partner_id.id,
                                                                 'scheduled_date': self.schedule_date,
                                                                 'date_deadline': self.date_deadline,
                                                                 'name': self.ref,
                                                                 'origin': self.name,
                                                                 'sale_ref': self.del_ref,
                                                                 'collection_agent': self.collection_agent.id,
                                                                 'collection_location_id': self.collection_location_id.id,
                                                                 'art_attachment_ids': [
                                                                     (6, 0, self.new_attachment.ids)],
                                                                 'attachment_url': self.oversized_attachment_url,
                                                                 'is_production_delivery': False,
                                                                 'is_production_collection': True,
                                                                 'location_dest_id': self.location_source_id.id,
                                                                 'delivery_date':self.delivery_date,
                                                                 })

            for record in self.operation_ids:
                self.env['collection.product.line'].create({'collection_id': collections.id,
                                                        'product_id': record.product_id.id,
                                                        'demand_quantity': record.qty_done,
                                                        'box_count': record.box_count,
                                                        'ordered_quantity': record.ordered_uom_qty,
                                                        'image_128': record.image_128,
                                                        })
            sale_records = self.env['sale.order'].search([('name', '=', self.del_ref)])
            for rec in sale_records.checklist_ids:
                checklist_lines = {
                    'collection_id': collections.id,
                    'name': rec.name,

                }
                self.env['collection.check'].create(checklist_lines)

    def in_to_operation(self):
        self.write ({'state' : 'operation'})





    def in_to_qc(self):
        self.write({'state': 'send_to_qc'})
        for rec in self.operation_ids:
                if rec.qty_done <= 0:
                    raise ValidationError(
                        "Production Quantity  cannot be zero."
                    )
        stock_picking_model = self.env['stock.picking']
        stock_move_model = self.env['stock.move']
        company_warehouse_location = self.env.ref('stock.stock_location_stock')  # Company Internal Stock
        for order in self:
            picking = stock_picking_model.create({
                'partner_id': order.partner_id.id,
                'picking_type_id': self.env.ref('stock.picking_type_out').id,  # Delivery Order Type
                'origin': order.del_ref,
                'Art_print_origin': order.name,
                'is_purchase_hand_over': True,
                'delivery_date': order.delivery_date,
            })

            # Create stock move for each product
            for line in order.operation_ids:
                stock_move_model.create({
                    'picking_id': picking.id,
                    'name': "production",
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.qty_done,
                    'location_id': company_warehouse_location.id,
                    'location_dest_id': self.env.ref('stock.stock_location_customers').id,
                    'box_count': line.box_count,
                    'ordered_qty': line.ordered_uom_qty,
                    # 'quantity_done': line.ordered_uom_qty,
                })

            # Create QC checklist lines for the picking
            sale_records = self.env['sale.order'].search([('name', '=', order.del_ref)])

            for rec in sale_records.checklist_ids:
                checklist_lines_qc = {
                    'qc_id': picking.id,
                    'name': rec.name,
                }
                self.env['qc.check.stock'].create(checklist_lines_qc)

        # stock_rec = self.env['stock.picking'].search([('origin', '=', self.del_ref)])
        # if stock_rec:
        #     for rec in stock_rec:
        #         for val in  self.operation_ids:
        #             rec.Art_print_origin = self.name
        #             rec.is_purchase_hand_over = True
        #             rec.del_ref = self.del_ref
        #             rec.move_ids_without_package.box_count = val.box_count
           


    def action_confirm(self):
        """ Change state to 'done' when clicking 'Confirm' """
        self.write({'state': 'done'})



    def action_cancel(self):
        """ Change state to 'cancel' when clicking 'Cancel' """
        self.write({'state': 'draft'})
        
    def action_production_delivery(self):
        self.write({'state': 'deliver_to_production'})
        if self.before_production_delivery == 'delivery_want':
            for rec in self.operation_ids:
                if rec.qty_done <= 0:
                    raise ValidationError(
                        "Production Quantity  cannot be zero."
                    )
            if self.direct_production:
                collections = self.env['collection.details'].create({'production_vendor_id': self.partner_id.id,
                                                                     'scheduled_date': self.schedule_date,
                                                                     'date_deadline': self.date_deadline,
                                                                     'name': self.del_ref,
                                                                     'partner_id':self.client_id.id,
                                                                     'origin': self.name,
                                                                     'collection_agent': self.collection_agent.id,
                                                                     'delivery_location_id': self.production_location_id.id,
                                                                     'is_production_delivery': True,
                                                                     'delivery_date': self.delivery_date,
                                                                     'art_attachment_ids': [
                                                                         (6, 0, self.new_attachment.ids)],
                                                                     'state': 'pending',
                                                                     'is_direct_production': True,
                                                                     'location_dest_id': self.location_dest_id.id
                                                                     })
                for record in self.operation_ids:
                    self.env['collection.product.line'].create({'collection_id': collections.id,
                                                            'product_id': record.product_id.id,
                                                            'demand_quantity': record.qty_done,
                                                            'ordered_quantity':record.ordered_uom_qty,
                                                            'box_count': record.box_count,
                                                            'image_128': record.image_128,
                                                            })
                sale_records_new= self.env['sale.order'].search([('name', '=', self.del_ref)])
                for rec in sale_records_new.checklist_ids:
                    checklist_lines_new = {
                        'collection_id': collections.id,
                        'name': rec.name,

                    }
                    self.env['collection.check'].create(checklist_lines_new)
            else:
                collections = self.env['collection.details'].create({'production_vendor_id': self.partner_id.id,
                                                                     'scheduled_date': self.schedule_date,
                                                                     'date_deadline': self.date_deadline,
                                                                     'name': self.del_ref,
                                                                     'origin': self.name,
                                                                     'collection_agent': self.collection_agent.id,
                                                                     'delivery_location_id': self.production_location_id.id,
                                                                     'is_production_delivery': True,
                                                                     'delivery_date': self.delivery_date,
                                                                     'art_attachment_ids': [
                                                                         (6, 0, self.new_attachment.ids)],
                                                                     'state': 'pending',
                                                                     'is_direct_production': False,
                                                                     'location_dest_id': self.location_dest_id.id
                                                                     })
                for record in self.operation_ids:
                    self.env['collection.product.line'].create({'collection_id': collections.id,
                                                                'product_id': record.product_id.id,
                                                                'demand_quantity': record.qty_done,
                                                                'box_count': record.box_count,
                                                                'ordered_quantity':record.ordered_uom_qty,
                                                                'image_128': record.image_128,
                                                                })
                sale_records = self.env['sale.order'].search([('name', '=', self.del_ref)])
                for rec in sale_records.checklist_ids:
                    checklist_lines = {
                        'collection_id': collections.id,
                        'name': rec.name,

                    }
                    self.env['collection.check'].create(checklist_lines)


class ArtMove(models.Model):
    _name = 'art.move'

    product_id = fields.Many2one('product.product', 'Products')
    product_uom_qty = fields.Float(string='Purchased Quantity')
    ordered_uom_qty = fields.Float(string='Ordered Quantity')
    original_qty = fields.Float(string='Original Quantity')
    return_qty = fields.Float(string='Return Quantity')
    qty_done = fields.Float('Production Quantity')
    art_id = fields.Many2one('art.print', 'art.print')
    box_count = fields.Integer(string="Box count")
    packed = fields.Boolean(string="Packed")
    image_128 = fields.Image(string="Image")
    qc_qty = fields.Float(string='Qc Done Quantity')

    @api.onchange('product_id')
    def onchange_sake_product_image(self):
    	for product in self:
    		product.image_128 = product.product_id.image_1920

