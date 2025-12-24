from odoo import models, fields, api
from odoo.exceptions import UserError
from odoo.exceptions import ValidationError



class CustomerWizard(models.TransientModel):
    _name = 'customer.wizard'
    _description = 'Customer Delivery Wizard'

    product_line_ids = fields.One2many(
        'customer.wizard.line',
        'wizard_id',
        string='Products'
    )
    assigned_agent = fields.Many2one('res.users', string="Assigned Agent")


    sale_order_no = fields.Char(string='Sale Order No.')
    picked_customer_name = fields.Char(string='Customer')
    # customer_name = fields.Many2one('res.partner', string='Customer')
    customer = fields.Many2one('res.partner', string='Customer')
    shipping_date = fields.Date(string="Shipping Date")
    signature_delivery = fields.Binary(string="Signature")
    delivery_date = fields.Datetime(string="Delivery Date", help="Add Delivery date")
    is_courier = fields.Boolean(string="Courier" ,default=False)
    is_direct_courier = fields.Boolean(string="Direct Courier" ,default=False)
    is_direct_customer = fields.Boolean(string="Direct customer" ,default=False)
    courier_partner = fields.Char(string='Courier Partner')

    def action_confirm_delivery(self):

        """Create Stock Picking and Delivery History"""
        if not self.product_line_ids:
            raise UserError("No products selected for delivery.")

        sale_order = self.env['sale.order'].search([('name', '=', self.sale_order_no)], limit=1)
        if not sale_order:
            raise UserError("Sale Order not found!")

        stock_picking_model = self.env['stock.picking']
        stock_move_model = self.env['stock.move']

        # Source & Destination Location
        if self.is_courier:
            location_src = sale_order.location_courier_dest_id
            location_dest = self.env.ref('stock.stock_location_customers')
        elif self.is_direct_customer:
            location_src = sale_order.location_direct_customer_dest_id
            location_dest = self.env.ref('stock.stock_location_customers')
        elif self.is_direct_courier:
            location_src = sale_order.location_direct_courier_dest_id
            location_dest = self.env.ref('stock.stock_location_customers')
        else:
            location_src = sale_order.location_customer_dest_id
            location_dest = self.env.ref('stock.stock_location_customers')

        picking_type = self.env.ref('stock.picking_type_out')

        # Create Stock Picking
        picking = stock_picking_model.create({
            'partner_id': sale_order.partner_id.id,
            'picking_type_id': picking_type.id,
            'origin': sale_order.name,
            'location_id': location_src.id,
            'location_dest_id': location_dest.id,
        })

        # Create Stock Moves from wizard
        for wiz_line in self.product_line_ids:

            so_line = sale_order.order_line.filtered(lambda l: l.product_id.id == wiz_line.product_id.id)
            if not so_line:
                continue

            so_line.delivered_qty += wiz_line.delivering_qty

            if so_line.product_uom_qty == so_line.delivered_qty:
                so_line.customer_boolean = True

            stock_move_model.create({
                'picking_id': picking.id,
                'name': wiz_line.product_id.name,
                'product_id': wiz_line.product_id.id,
                'product_uom_qty': wiz_line.required_qty,
                'quantity_done': wiz_line.delivering_qty,
                'product_uom': so_line.product_uom.id,
                'location_id': location_src.id,
                'location_dest_id': location_dest.id,
            })

        picking.action_confirm()
        picking.action_assign()

        for move in picking.move_ids_without_package:
            move.quantity_done = move.product_uom_qty

        picking.with_context(skip_backorder=True).button_validate()

        # ---------------------------------------------------------
        # CREATE CUSTOMER DELIVERY HISTORY
        # ---------------------------------------------------------
        vals = {
            'name': self.env['ir.sequence'].next_by_code('customer.delivery.history') or '/',
            'sale_order_id': sale_order.id,
            'customer': self.customer.id,
            'date': self.shipping_date,
            'agent_id': self.assigned_agent.id,
            'picked_customer': self.picked_customer_name,
            'picking_id': picking.id,
            'signature': self.signature_delivery,
            'delivery_date': self.delivery_date,
            'courier_partner':self.courier_partner
        }

        # ✔ Add courier flag only when needed
        if self.is_courier:
            vals['is_courier'] = True
        elif self.is_direct_customer:
            vals['is_direct_customer'] = True
        elif self.is_direct_courier:
            vals['is_direct_courier'] = True
            vals['is_courier'] = True

        history = self.env['customer.delivery.history'].create(vals)

        # Add delivered products
        for wiz_line in self.product_line_ids:

            # Qty must be positive
            if wiz_line.delivering_qty <= 0:
                raise ValidationError("Delivering Quantity cannot be zero.")

            # delivering_qty must not exceed required_qty
            if wiz_line.delivering_qty > wiz_line.required_qty:
                raise ValidationError("Delivering Quantity cannot be greater than Required Quantity.")

            # NEW VALIDATION: delivered + delivering must not exceed required
            if (wiz_line.delivered_qty + wiz_line.delivering_qty) > wiz_line.required_qty:
                raise ValidationError(
                    f"Total delivered ({wiz_line.delivered_qty + wiz_line.delivering_qty}) "
                    f"cannot exceed Required Quantity ({wiz_line.required_qty}) "
                    f"for product {wiz_line.product_id.display_name}."
                )

            self.env['customer.delivery.history.line'].create({
                'history_id': history.id,
                'product_id': wiz_line.product_id.id,
                'delivered_qty': wiz_line.delivering_qty,
                'box_count': wiz_line.box_count,
                'image_128': wiz_line.image_128,
            })


        return {'type': 'ir.actions.act_window_close'}


class CustomerWizardLine(models.TransientModel):
    _name = 'customer.wizard.line'
    _description = 'Customer Delivery Wizard Line'

    wizard_id = fields.Many2one('customer.wizard', string="Wizard")

    product_id = fields.Many2one('product.product', string="Product")
    required_qty = fields.Float(string='Required Qty')
    delivering_qty = fields.Float(string='Delivering Qty')
    delivered_qty = fields.Float(string='Delivered Qty')
    box_count = fields.Integer(string="Box Count")

    product_status = fields.Char(string="Product Status")

    image_128 = fields.Image("Image")

    # @api.constrains('delivering_qty', 'required_qty')
    # def _check_delivering_qty(self):
    #     for record in self:
    #         if record.delivering_qty <= 0:
    #             raise ValidationError("Delivering Quantity cannot be zero or negative.")
    #
    #         if record.delivering_qty > record.required_qty:
    #             raise ValidationError("Delivering Quantity cannot be greater than Required Quantity.")