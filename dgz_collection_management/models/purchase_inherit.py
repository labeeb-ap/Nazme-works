from odoo import fields, api, models, _

class CustomerInherit(models.Model):
    _inherit = "purchase.order"

    collection_agent_id=fields.Many2one('res.users',"Collection Agent")
    check_collection_done=fields.Boolean('Check Collection done',compute='_compute_collection_done')
    collection_location=fields.Char(string="Collection Location")
    collection_date=fields.Date(string="Collection Date")
    total_cart = fields.Integer(string="Total Cart")
    weight = fields.Float(string="Weight (kg)")
    dimension = fields.Char(string="Dimension")
    total_weight = fields.Float(string="Total Weight (kg)",compute="_compute_total_weight", store=True)
    collection_schedule_date=fields.Date(string="Collection Schedule Date")
    collection_deadline=fields.Date(string="Collection Deadline")


    @api.depends('total_cart', 'weight')
    def _compute_total_weight(self):
        for record in self:
            record.total_weight = record.total_cart * record.weight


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
        for record in self:
            if record.state == 'purchase':  # Ensure we're only processing the correct state transition
                print(previous_states, "previous")

                # Find the existing collection.details record (if any)
                collection_rec = self.env['collection.details'].search([
                    ('name', '=', record.name),  # Ensure we're looking for the same order name
                ])

                if collection_rec:
                    # Update the existing collection details record
                    self._update_collection_details(collection_rec, record)
                else:
                    # Create a new collection details record if not found
                    self._create_collection_details(record)

        return result

    def _update_collection_details(self, collection_rec, order):
        # Update existing collection details
        collection_rec.description = f"Updated Collection for picking {order.name}"
        collection_rec.date_deadline = order.date_planned
        collection_rec.sale_ref = order.origin

        # Optionally, update other fields as needed
        collection_rec.write({
            'description': f"Updated Collection for picking {order.name}",
            'date_deadline': order.date_planned,
            'collection_agent': order.collection_agent_id.id,
            'sale_ref': order.name,
            'origin': order.origin,
            'ref': order.name,
            'delivery_location': order.collection_location,
            'delivery_date': order.delivery_date,
            'scheduled_date': order.collection_schedule_date,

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

    def _create_collection_details(self, order):
        # Create a new collection details record
        collection_vals = {
            'name': order.name,
            'description': f"Collection for picking {order.name}",
            'partner_id': order.partner_id.id,
            'collection_agent': order.collection_agent_id.id,
            'date_deadline': order.date_planned,
            'sale_ref': order.name,
            'origin': order.origin,
            'ref': order.name,
            'delivery_location': order.collection_location,
            'delivery_date': order.delivery_date,
            'collection_total_cart':order.total_cart,
            'collection_weight':order.weight,
            'collection_dimension':order.dimension,
            # 'delivery_date': order.delivery_date,

        }
        collection_record = self.env['collection.details'].create(collection_vals)

        # Create the product lines for the collection
        for rec in order.order_line:
            product_lines = {
                'collection_id': collection_record.id,
                'product_id': rec.product_id.id,
                'description': rec.name,
                'demand_quantity': rec.product_qty,
                'ordered_quantity':rec.ordered_quantity,
                'image_128': rec.image_128,
                # 'done_quantity': 12,  # Adjust as necessary
            }
            self.env['collection.product.line'].create(product_lines)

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
