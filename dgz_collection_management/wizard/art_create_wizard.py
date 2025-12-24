from odoo import models, fields, api,_
from odoo.exceptions import UserError


class ArtCreateWizard(models.TransientModel):
    _name = "art.create.wizard"
    _description = "Wizard for Creating Art Print"

    partner_id = fields.Many2one('res.partner', string="Vendor")
    schedule_date = fields.Datetime("Schedule Date")
    date_deadline = fields.Datetime("Deadline")
    client_id = fields.Many2one('res.partner', string="Client")
    origin = fields.Char("Origin")
    stock_origin = fields.Char("Stock Picking Ref")
    del_ref = fields.Char("Delivery Ref")
    delivery_date = fields.Datetime("Delivery Date")
    new_attachment = fields.Many2many('ir.attachment', string="Attachments")
    stock_picking_id=fields.Many2one('stock.picking',string="stock picking")

    line_ids = fields.One2many('art.create.wizard.line', 'wizard_id', string="Operation Lines")

    def action_confirm(self):
        """Create Art Print record from wizard"""
        self.ensure_one()
        operation_lines = []
        for line in self.line_ids:
            operation_lines.append((0, 0, {
                'product_id': line.product_id.id,
                'qc_qty': line.original_qty,
                # 'qty_done': line.original_qty,
                'original_qty': line.original_qty,
                'ordered_uom_qty': line.ordered_uom_qty,
                'box_count': line.box_count,
                'return_qty': line.return_qty,
                'image_128':  line.product_id.image_1920,
            }))

        vals = {
            'partner_id': self.partner_id.id,
            'schedule_date': self.schedule_date,
            'date_deadline': self.date_deadline,
            'client_id': self.client_id.id,
            'origin': self.origin,
            'operation_ids': operation_lines,
            'state': 'draft',
            'stock_origin': self.stock_origin,
            'del_ref': self.del_ref,
            'delivery_date': self.delivery_date,
            'ref': self.origin,
            'new_attachment': [(6, 0, self.new_attachment.ids)],
            'is_return_record': any(l.return_qty > 0 for l in self.line_ids),
        }

        self.env['art.print'].create(vals)
        if self.stock_picking_id:
            # Use write to update the state
            self.stock_picking_id.write({'state': 'in_to_production'})
        return {'type': 'ir.actions.act_window_close'}




class ArtCreateWizardLine(models.TransientModel):
    _name = "art.create.wizard.line"
    _description = "Wizard Lines for Art Print"

    wizard_id = fields.Many2one('art.create.wizard', string="Wizard")
    product_id = fields.Many2one('product.product', string="Product")
    original_qty = fields.Float("Original Qty")
    ordered_uom_qty = fields.Float("Ordered Qty")
    box_count = fields.Integer("Box Count")
    return_qty = fields.Float("Return Qty")
    production_quantity = fields.Float("Production Quantity")  # NEW FIELD
