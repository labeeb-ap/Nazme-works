from odoo import fields,api,models,_

class StockPickingInherit(models.Model):
    _inherit = 'stock.picking'

    collection_agent_id=fields.Many2one('res.users',string="Collection Agent")
    quality_checking = fields.Selection([('pass', 'Pass'), ('fail', 'Fail')])
    quality_checking_visible = fields.Boolean(default=False)
    stock_approved = fields.Selection([('approved', 'Approved'), ('no_approved', 'No Approved')])
    state = fields.Selection([
        ('draft', 'Draft'),
        ('waiting', 'Waiting Another Operation'),
        ('confirmed', 'Waiting'),
        ('assigned', 'Ready'),
        ('art_attachment', 'Art Attachment Completed'),
        ('qc_approved', 'Qc Approved'),
        ('qc_rejected', 'Qc Rejected'),
        ('done', 'Done'),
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
        self.write({'state': 'qc_approved'})

    def qc_rejected(self):
        self.write({'state': 'qc_rejected'})

    # @api.model_create_multi
    # def create(self, values_list):
    #     res = super(StockPickingInherit, self).create(values_list)
    #     for order in res:
    #         self._create_collection_details(order)
    #
    #     return res

    def write(self, vals):
        # Capture the state of the records before the write
        previous_states = {record.id: record.state for record in self}

        # Perform the write operation
        result = super(StockPickingInherit, self).write(vals)

        # Check if state has changed to 'done'
        for record in self:
            if record.state == 'done':
                print(previous_states, "previous")
                # Create collection details when state transitions to 'done'
                self._create_collection_details(record)

        return result

    # def write(self, vals):
    #     services = super(StockPickingInherit, self).write(vals)
    #     # Check for existing record in collection.details
    #     record = self.env['collection.details'].search([('name', '=', self.name)])
    #     # # If record exists, skip the rest of the function
    #     if record:
    #         return services
    #     # Call the _create_collection_details method for each updated order
    #     for order in self:
    #         if order.state=='done':
    #             self._create_collection_details(order)
    #
    #     return services

    def _create_collection_details(self, order):
        delivery_vals = {
            'origin': order.name,
            'description': f"Collection for picking {order.name}",
            'partner_id': order.partner_id.id,
            'collection_agent': order.collection_agent_id.id,
            'scheduled_date': order.scheduled_date,
            'date_deadline': order.date_done,
            'sale_ref': order.origin,
            'delivery_location': order.delivery_location,
        }
        delivery_record = self.env['collection.details'].create(delivery_vals)

        # Create the product lines for the collection
        for move_line in order.move_ids_without_package:
            product_lines = {
                'collection_id': delivery_record.id,
                'product_id': move_line.product_id.id,
                'description': move_line.product_id.name,
                'demand_quantity': move_line.product_uom_qty,
            }
            self.env['collection.product.line'].create(product_lines)

    # @api.model_create_multi
    # def create(self, values_list):
    #     """
    #     Overridden create method to handle new record creation.
    #     The function is called for both creating new records and initializing collection details.
    #     """
    #     # Call super to create the records
    #     res = super(StockPickingInherit, self).create(values_list)
    #
    #     # Call the _create_collection_details method for each created order
    #     for order in res:
    #         # No need to call _load(), move_ids_without_package is already available
    #         print("hiiiiifhr")
    #         self._create_collection_details(order)
    #
    #     return res
    #
    # def write(self, vals):
    #     """
    #     Overridden write method to handle updates to existing records.
    #     The function is called when an existing record is modified.
    #     """
    #     services = super(StockPickingInherit, self).write(vals)
    #
    #     # Update corresponding records in sale.order.oem
    #     for order in self:
    #         if order.state == "assigned":  # Check if state is 'assigned'
    #             self._create_collection_details(order)
    #     return services
    #
    # def _create_collection_details(self, order):
    #     """
    #     Create the collection.details record and related product lines.
    #     This function is responsible for creating the collection details
    #     for both new and updated stock picking records.
    #     """
    #     # Create the collection.details record
    #     delivery_vals = {
    #         'name': order.name,
    #         'description': f"Collection for picking {order.name}",
    #         'partner_id': order.partner_id.id,
    #         'collection_agent': order.user_id.id,
    #         'scheduled_date': order.scheduled_date,
    #         'date_deadline': order.date_done,
    #     }
    #     delivery_record = self.env['collection.details'].create(delivery_vals)
    #     print(delivery_record, "delivery records")
    #
    #     # Use the correct ID for search
    #     picking = self.env['stock.picking'].search([('id', '=', order.id)])
    #     print(picking.move_ids_without_package, "order records picking")
    #     print(picking, "picking")
    #
    #     # Create the product lines for the collection
    #     for move_line in picking.move_ids_without_package:
    #         print('loop working')
    #         product_lines = {
    #             'collection_id': delivery_record.id,
    #             'product_id': move_line.product_id.id,
    #             'description': move_line.product_id.name,
    #             'demand_quantity': move_line.product_uom_qty,
    #             'done_quantity': move_line.quantity_done,
    #         }
    #         print(product_lines, "products line")
    #         self.env['collection.product.line'].create(product_lines)


    # def _create_collection_details(self, order):
    #     delivery_vals = {
    #                  'name': order.name,
    #                 'description': f"Collection for picking {order.name}",
    #                 'partner_id': order.partner_id.id,
    #                 'collection_agent': order.user_id.id,
    #                 'scheduled_date': order.scheduled_date,
    #                 'date_deadline': order.date_done,
    #     }
    #     delivery_record = self.env['collection.details'].create(delivery_vals)
    #     for move_line in order.move_ids_without_package:
    #         product_lines= {
    #             'collection_id':delivery_record.id,
    #             'product_id': move_line.product_id.id,
    #             'description': move_line.product_id.name,
    #             'demand_quantity': move_line.product_uom_qty,
    #             'done_quantity': move_line.quantity_done,
    #         }
    #         self.env['collection.product.line'].create(product_lines)
