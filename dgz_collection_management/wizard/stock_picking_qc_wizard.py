from odoo import models, fields, api

class StockPickingQCWizard(models.TransientModel):
    _name = 'stock.picking.qc.wizard'
    _description = 'Stock Picking QC Acknowledgment Wizard'

    picking_id = fields.Many2one('stock.picking', string="Stock Picking", required=True)
    note = fields.Html(string="Note", readonly=True)

    def confirm_qc(self):
        if self.picking_id:
            self.picking_id.write({'state': 'acknowledgement','is_true':True})
        return {'type': 'ir.actions.act_window_close'}
