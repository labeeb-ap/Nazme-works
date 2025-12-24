from odoo import models, fields, api, exceptions,_
from datetime import timedelta

from odoo.exceptions import ValidationError


class ProductReservation(models.Model):
    _name = 'product.reservation'
    _description = 'Product Reservation'

    name = fields.Char(string='Reservation Reference', copy=False, readonly=True,)
    partner_id = fields.Many2one('res.partner', string='Customer', required=True)
    reservation_date = fields.Datetime(string='Reservation Date', default=fields.Datetime.now, required=True)
    expiration_date = fields.Datetime(string='Expiration Date', required=True,default=lambda self: self._default_expiration_date())
    line_ids = fields.One2many('product.reservation.line', 'reservation_id', string='Reserved Products')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('expired', 'Expired'),
        ('quotation', 'Quotation'),
        ('cancel', 'Cancel')
    ], string='Status', default='draft')

    @api.model_create_multi
    def create(self, record):
        for rec in record:
            rec['name'] = self.env['ir.sequence'].next_by_code('product.reservation') or "Draft"
        result = super(ProductReservation, self).create(record)
        return result
    @api.model
    def _default_expiration_date(self):
        return fields.Datetime.now() + timedelta(days=3)

    def action_confirm_reservation(self):
        for record in self:
            for line in record.line_ids:
                if line.product_id.qty_available < line.quantity:
                    raise exceptions.UserError(f"Not enough stock for {line.product_id.name}.")
            record.state = 'confirmed'

    def action_release(self):
        self.state = 'released'

    @api.model
    def _cron_expire_reservations(self):
        print("reservation")
        """Automatically expire reservations past expiration_date"""
        expired_reservations = self.search([
            ('expiration_date', '<', fields.Datetime.now()),
            ('state', '=', 'confirmed')
        ])
        print(expired_reservations,"expired")
        expired_reservations.write({'state': 'expired'})
    def set_to_draft(self):
        self.write({'state': 'draft'})
    def cancel_reservation(self):
        self.write({'state': 'cancel'})

    def newquotation_from_reserved(self):
        # Validate that all lines have a vendor assigned
        if not self.partner_id:
            raise ValidationError(_("Please select a select for the quotation '%s'.") % self.name)

        # Create the RFQ
        sale_order = self.env['sale.order'].create({
            'partner_id': self.partner_id.id,
            'origin': self.name,
        })

        # Create the Purchase Order Line
        for rec in self.line_ids:
            self.env['sale.order.line'].create({
                'order_id': sale_order.id,
                'product_id': rec.product_id.id,
                'product_uom_qty': rec.quantity,
            })

        # Return the newly created RFQ form view
        return {
            'type': 'ir.actions.act_window',
            'name': 'Quotation',
            'res_model': 'sale.order',
            'res_id': sale_order.id,
            'view_mode': 'form',
        }
    def view_sale_orders(self):
        sale_ref=self.env['sale.order'].search([('origin','=',self.name)])
        if sale_ref:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Quotation',
                'res_model': 'sale.order',
                'res_id': sale_ref.id,
                'view_mode': 'form',
            }






class ProductReservationLine(models.Model):
    _name = 'product.reservation.line'
    _description = 'Product Reservation Line'

    reservation_id = fields.Many2one('product.reservation', string='Reservation', required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product', required=True)
    quantity = fields.Float(string='Reserved Quantity', required=True)

# Add sequence for reservation reference
class IrSequence(models.Model):
    _inherit = 'ir.sequence'

    @api.model
    def _reserve_product_sequence(self):
        return {
            'name': 'Product Reservation',
            'code': 'product.reservation',
            'prefix': 'RES/',
            'padding': 5,
        }
