from odoo import models, fields,api,_
from odoo.exceptions import AccessError

class CollectionDetails(models.Model):
    _name = 'collection.details'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Collection Details'

    name = fields.Char(string="Name", required=True)
    description = fields.Text(string="Description")
    partner_id=fields.Many2one('res.partner',"Customer")
    collection_agent=fields.Many2one('res.users',"Collection Agent")
    scheduled_date=fields.Datetime("Schedule Date")
    date_deadline=fields.Datetime(" Deadline")
    active = fields.Boolean(string="Active", default=True)
    sale_ref=fields.Char(string="Source Document")
    delivery_location=fields.Char("Delivery Location")
    delivery_location_normalized = fields.Char(
        string="Normalized Delivery Location",
        compute="_compute_delivery_location_normalized",
        store=True,
        index=True
    )
    product_image=fields.Image(string="Product image")
    origin=fields.Char(string="origin")


    @api.depends('delivery_location')
    def _compute_delivery_location_normalized(self):
        for record in self:
            record.delivery_location_normalized = (record.delivery_location or '').strip().lower()
    state = fields.Selection(
        selection=[
            ('pending', 'Pending'),
            ('done', 'Done'),
            ('hand_over', 'QC Handover '),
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

    def done_delivery(self):
        self.write({'state': 'done'})
    def cancel_delivery(self):
        self.write({'state': 'cancel'})
    def hand_over(self):
        self.write({'state': 'hand_over'})

    def delivery_success(self):
        delivery_records = self.env['stock.picking'].search([('name', '=', self.name)])
        if delivery_records:
            return {
                'name': 'Delivery Records',
                'type': 'ir.actions.act_window',
                'res_model': 'stock.picking',
                'view_mode': 'form',
                'res_id': delivery_records.id,
            }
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
    # @api.model_create_multi
    # def create(self, record):
    #     for rec in record:
    #         rec['name'] = self.env['ir.sequence'].next_by_code('product.reservation') or "Draft"
    #     result = super(CollectionDetails, self).create(record)
    #     return result

    def write(self, vals):
        user = self.env.user
        if not user.has_group('dgz_nazme.group_operation_manager'):
            if 'collection_agent' in vals:
                raise AccessError(_("You are not allowed to modify the Collection Agent. Only an Operations Manager is allowed."))
        return super(CollectionDetails, self).write(vals)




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
        string="Demand",
        help="Quantity of the  demand product."
    )



