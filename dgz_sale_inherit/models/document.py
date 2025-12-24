from odoo import models, fields


class SaleOrderCustom(models.Model):
    _name = 'sale.order.custom'
    _description = 'Custom Sale Order Document Information'
    _order = 'create_date desc'


    sale_order_number = fields.Char(string='Sale Order Number', required=True,tracking=True)
    customer_name = fields.Char(string='Customer Name', required=True,tracking=True)
    collection_attachment = fields.Binary(string='Collection Attachment',tracking=True)
    dropped_warehouse_attachment = fields.Binary(string='Dropped warehouse Attachment',tracking=True)
    production_collection_attachment = fields.Binary(string='Production Collection Attachment',tracking=True)
    production_dropped_warehouse_attachment = fields.Binary(string='Production Dropped warehouse Attachment',tracking=True)
    before_qc_image = fields.Binary(string='Before Qc image',tracking=True)
    after_qc_image = fields.Image(string='After Qc image',tracking=True)
    delivery_picking_warehouse = fields.Binary(string='Delivery warehouse picking image',tracking=True)
    deliver_image = fields.Binary(string='Final delivery',tracking=True)
    production_delivery_picking_warehouse = fields.Binary(string='Production Delivery warehouse picking image',tracking=True)
    production_deliver_image = fields.Binary(string='Production Final delivery',tracking=True)
    final_art_attachment = fields.Char("Final Art Work",tracking=True)
    pre_production_video = fields.Char(string="Pre Production Video",tracking=True)
