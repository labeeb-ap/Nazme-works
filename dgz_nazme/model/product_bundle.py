from odoo import models, fields, api,_
from odoo.tools import float_compare
from odoo.exceptions import UserError
from odoo.tools.populate import compute


class ProductBundle(models.Model):
    _inherit = 'product.template'
    _description = 'Product Bundle'

    bundle_line_ids = fields.One2many('product.bundle.line', 'product_template_bundle_id', string="Products in Bundle")
    total_price = fields.Float(string="Total Price",compute='_compute_total_price')
    currency_id = fields.Many2one('res.currency', string="Currency", required=True, default=lambda self: self.env.company.currency_id)
    total_quantity=fields.Float("Total Quantity")
    is_bundle = fields.Boolean("is bundle")
    is_show=fields.Boolean("is show")

    # held_quantity = fields.Float(
    #     string="Held Quantity",
    #     compute="_compute_held_quantity",
    #     store=False
    # )
    #
    # sale_order_count = fields.Integer(
    #     string="Sale Orders",
    #     compute="_compute_held_quantity",
    #     store=False
    # )
    #
    # @api.depends("product_variant_ids")
    # def _compute_held_quantity(self):
    #     for product in self:
    #         # Get sale order lines where this product exists in confirmed orders
    #         sale_lines = self.env["sale.order.line"].search([
    #             ("product_id", "in", product.product_variant_ids.ids),
    #             ("order_id.state", "in", ["sale", "done"])
    #         ])
    #
    #         total_sold = sum(sale_lines.mapped("product_uom_qty"))
    #
    #         # Get stock pickings (deliveries) that are done for this product
    #         stock_moves = self.env["stock.move"].search([
    #             ("product_id", "in", product.product_variant_ids.ids),
    #             ("state", "=", "done"),
    #             ("picking_id.picking_type_id.code", "=", "outgoing")  # Only consider deliveries
    #         ])
    #
    #         total_delivered = sum(stock_moves.mapped("quantity_done"))
    #
    #         # Compute held quantity (Sold - Delivered)
    #         product.held_quantity = max(total_sold - total_delivered, 0)
    #         product.sale_order_count = len(sale_lines.mapped("order_id"))
    #
    # def action_view_sold_orders(self):
    #     """Opens a list of sale orders where this product is still held"""
    #     self.ensure_one()
    #
    #     # Find sale order lines where this product exists in confirmed orders
    #     sale_lines = self.env["sale.order.line"].search([
    #         ("product_id", "in", self.product_variant_ids.ids),
    #         ("order_id.state", "in", ["sale", "done"])
    #     ])
    #
    #     sale_orders = set()  # Use a set to avoid duplicates
    #
    #     for line in sale_lines:
    #         # Get total quantity sold in that order line
    #         total_sold = line.product_uom_qty
    #
    #         # Get total delivered quantity from stock moves
    #         stock_moves = self.env["stock.move"].search([
    #             ("product_id", "=", line.product_id.id),
    #             ("state", "=", "done"),
    #             ("picking_id.sale_id", "=", line.order_id.id),
    #             ("picking_id.picking_type_id.code", "=", "outgoing")  # Only consider deliveries
    #         ])
    #
    #         total_delivered = sum(stock_moves.mapped("quantity_done"))
    #
    #         # If sold quantity > delivered quantity, add to the list
    #         if total_sold > total_delivered:
    #             sale_orders.add(line.order_id.id)
    #
    #     return {
    #         "name": "Held Sale Orders",
    #         "type": "ir.actions.act_window",
    #         "view_mode": "tree,form",
    #         "res_model": "sale.order",
    #         "domain": [("id", "in", list(sale_orders))],  # Filter Sale Orders with undelivered products
    #         "context": {"create": False},
    #     }

    @api.onchange('is_bundle')
    def _onchange_is_bundle(self):
        if self.is_bundle:
            self.is_show = True
        else:
            self.is_show = False

    @api.depends('bundle_line_ids.subtotal')
    def _compute_total_price(self):
        for bundle in self:
            bundle.total_price = sum(line.subtotal for line in bundle.bundle_line_ids)
            if bundle.total_price:
                self.list_price=bundle.total_price
    # @api.depends('bundle_line_ids.quantity')
    # def _compute_total_quantity(self):
    #     for bundle in self:
    #         bundle.total_quantity = sum(record.quantity for record in bundle.bundle_line_ids)


class ProductBundleLine(models.Model):
    _name = 'product.bundle.line'
    _description = 'Product Bundle Line'

    product_template_bundle_id = fields.Many2one('product.template', string="Product Bundle", ondelete='cascade')
    product_id = fields.Many2one('product.product', string="Product")
    quantity = fields.Float(string="Quantity", default=1.0)
    unit_price = fields.Float(string="Unit Price", related='product_id.lst_price', readonly=False)
    subtotal = fields.Float(string="Subtotal", compute="_compute_subtotal", store=True)
    tax_ids = fields.Many2many('account.tax', string="Taxes")
    image_128 = fields.Image(string="Image")

    @api.onchange('product_id')
    def onchange_sake_product_image(self):
    	for product in self:
    		product.image_128 = product.product_id.image_1920


    @api.depends('quantity', 'unit_price', 'tax_ids')
    def _compute_subtotal(self):
        for line in self:
            price = line.quantity * line.unit_price
            if line.tax_ids:
                taxes = line.tax_ids.compute_all(price, line.product_template_id.currency_id, line.quantity, product=line.product_id)
                line.subtotal = taxes['total_included']
            else:
                line.subtotal = price



class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    # bundle_id = fields.Many2one('product.template', string="Product Bundle")
    out_of_stock_products = fields.Text(string="Out of Stock Products",compute="_compute_out_of_stock_products", readonly=True)

    @api.depends('product_template_id', 'product_id', 'product_uom_qty')
    def _compute_out_of_stock_products(self):
        for line in self:
            out_of_stock = []

            # Check for bundle products
            if line.product_template_id and hasattr(line.product_template_id, 'bundle_line_ids'):
                for bundle_line in line.product_template_id.bundle_line_ids:
                    product = bundle_line.product_id
                    if product.qty_available < bundle_line.quantity:
                        out_of_stock.append(
                            f"{product.name} (Required: {bundle_line.quantity}, Available: {product.qty_available})"
                        )

            # Check for individual product
            if line.product_id and not line.product_template_id.bundle_line_ids:
                if line.product_id.qty_available < line.product_uom_qty:
                    out_of_stock.append(
                        f"{line.product_id.name} (Required: {line.product_uom_qty}, Available: {line.product_id.qty_available})"
                    )

            # Update the field with out-of-stock information
            line.out_of_stock_products = "\n".join(out_of_stock) if out_of_stock else ''
    # @api.onchange('product_template_id')
    # def _onchange_bundle_id(self):
    #     if self.product_template_id:
    #         print(self.product_template_id,"bundle")
    #         # Clear existing lines related to this order
    #         self.order_id.order_line = [(5, 0, 0)]
    #         for record in self.product_template_id:
    #             self.product_uom_qty=record.total_quantity

    def _action_launch_stock_rule(self, previous_product_uom_qty=False):
        """
        Launch procurement group run method with required/custom fields generated by a
        sale order line. procurement group will launch '_run_pull', '_run_buy' or '_run_manufacture'
        depending on the sale order line product rule.
        """
        if self._context.get("skip_procurement"):
            return True
        precision = self.env['decimal.precision'].precision_get('Product Unit of Measure')
        procurements = []
        for line in self:
            line = line.with_company(line.company_id)
            if line.state != 'sale' or not line.product_id.type in ('consu', 'product'):
                continue
            qty = line._get_qty_procurement(previous_product_uom_qty)
            if float_compare(qty, line.product_uom_qty, precision_digits=precision) == 0:
                continue

            group_id = line._get_procurement_group()
            if not group_id:
                group_id = self.env['procurement.group'].create(line._prepare_procurement_group_vals())
                line.order_id.procurement_group_id = group_id
            else:
                # In case the procurement group is already created and the order was
                # cancelled, we need to update certain values of the group.
                updated_vals = {}
                if group_id.partner_id != line.order_id.partner_shipping_id:
                    updated_vals.update({'partner_id': line.order_id.partner_shipping_id.id})
                if group_id.move_type != line.order_id.picking_policy:
                    updated_vals.update({'move_type': line.order_id.picking_policy})
                if updated_vals:
                    group_id.write(updated_vals)

            values = line._prepare_procurement_values(group_id=group_id)
            product_qty = line.product_uom_qty - qty

            line_uom = line.product_uom
            quant_uom = line.product_id.uom_id
            product_qty, procurement_uom = line_uom._adjust_uom_quantities(product_qty, quant_uom)
            if line.product_template_id.bundle_line_ids:
                for record in line.product_template_id.bundle_line_ids:
                    procurements.append(self.env['procurement.group'].Procurement(
                        record.product_id,  record.quantity, procurement_uom,
                        line.order_id.partner_shipping_id.property_stock_customer,
                        line.product_id.display_name, line.order_id.name, line.order_id.company_id, values))
            else:
                procurements.append(self.env['procurement.group'].Procurement(
                    line.product_id, product_qty, procurement_uom,
                    line.order_id.partner_shipping_id.property_stock_customer,
                    line.product_id.display_name, line.order_id.name, line.order_id.company_id, values))
        if procurements:
            procurement_group = self.env['procurement.group']
            if self.env.context.get('import_file'):
                procurement_group = procurement_group.with_context(import_file=False)
            procurement_group.run(procurements)

        # This next block is currently needed only because the scheduler trigger is done by picking confirmation rather than stock.move confirmation
        orders = self.mapped('order_id')
        for order in orders:
            pickings_to_confirm = order.picking_ids.filtered(lambda p: p.state not in ['cancel', 'done'])
            if pickings_to_confirm:
                # Trigger the Scheduler for Pickings
                pickings_to_confirm.action_confirm()
        return True

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _action_confirm(self):
        self.order_line._action_launch_stock_rule()
        record = super()._action_confirm()

        for order in self:
            if order.is_commission=='yes':
                order._add_commission_to_customer()

        return record

    def _add_commission_to_customer(self):
        self.ensure_one()

        self.env['commission.details'].create({
            'partner_id': self.partner_id.id,
            'sale_order_id': self.id,
            'commission_amount': self.commission_amount,
            'order_date': self.date_order,
            'user_id': self.user_id.id
        })

    # def _action_confirm(self):
    #     test = super(SaleOrder, self)._action_confirm()
    #     print(test,'hi')
    #
    #     for order in self:
    #         for line in order.order_line:
    #             # Check if the product is a bundle with bundle lines
    #             if line.product_template_id and line.product_template_id.bundle_line_ids:
    #                 moves_to_remove = line.move_ids.filtered(lambda m: m.product_id == line.product_id)
    #                 moves_to_remove.write({'state': 'cancel'})  # This cancels the move without unlinking it
    #                 print(moves_to_remove, "canceled moves")
    #                 # moves_to_remove.unlink()
    #
    #                 print(moves_to_remove.name,"moves")
    #
    #                 # Skip creating the main bundle product's move
    #                 # Create stock moves for each product in the bundle
    #                 for bundle_line in line.product_template_id.bundle_line_ids:
    #                     print(bundle_line.product_id.display_name,'biii')
    #                     self.env['stock.move'].create({
    #                         'name': bundle_line.product_id.display_name,
    #                         'product_id': bundle_line.product_id.id,
    #                         'product_uom_qty': bundle_line.quantity * line.product_uom_qty,
    #                         'product_uom': bundle_line.product_id.uom_id.id,
    #                         'picking_id': line.move_ids.picking_id.id,  # Reference to the delivery order
    #                         'sale_line_id': line.id,
    #                         'location_id': line.move_ids.location_id.id,
    #                         'location_dest_id': line.move_ids.location_dest_id.id,
    #                         'state': 'draft',
    #                     })
# class SaleOrder(models.Model):
#     _inherit = 'sale.order'
#
#     def action_confirm(self):
#         # Call the original confirm action to proceed with standard confirmation
#         res = super(SaleOrder, self).action_confirm()
#
#         # Get the warehouse ID and destination location (customers location)
#         warehouse_id = self.warehouse_id.id
#         dest_location_id = self.env.ref('stock.stock_location_customers').id  # Customer location
#
#         # Set the company_id (you can choose to use self.company_id or self.env.company)
#         company_id = self.company_id.id
#
#         for line in self.order_line:
#             if line.product_template_id:
#                 # If the order line is a bundle, we need to create stock moves for the individual products inside the bundle
#                 for bundle_line in line.product_template_id.bundle_line_ids:
#                     product = bundle_line.product_id
#                     required_qty = bundle_line.quantity * line.product_uom_qty  # Total quantity needed for the bundle
#
#                     # Check stock availability for the product in the bundle using raw SQL
#                     stock_qty_sql = """
#                            SELECT COALESCE(SUM(quantity), 0) AS available_qty
#                            FROM stock_quant
#                            WHERE product_id = %s
#                            AND location_id = %s
#                        """
#                     self.env.cr.execute(stock_qty_sql, (product.id, self.warehouse_id.lot_stock_id.id))
#                     available_qty = self.env.cr.fetchone()[0]
#
#                     if available_qty < required_qty:
#                         raise UserError(_('Not enough stock for product %s. Required: %d, Available: %d') % (
#                             product.display_name, required_qty, available_qty))
#
#                     # Insert stock move into the stock_move table (creating draft move initially)
#                     stock_move_sql = """
#                            INSERT INTO stock_move (name, product_id, product_uom_qty, product_uom, location_id, location_dest_id, sale_line_id, state, company_id, procure_method)
#                            VALUES (%s, %s, %s, %s, %s, %s, %s, 'draft', %s, 'make_to_order')
#                            RETURNING id
#                        """
#                     self.env.cr.execute(stock_move_sql, (
#                         f"Stock move for {product.display_name} from bundle",
#                         product.id,
#                         required_qty,
#                         product.uom_id.id,
#                         self.warehouse_id.lot_stock_id.id,  # Assuming lot_stock_id is the stock location
#                         dest_location_id,  # Customers location
#                         line.id,
#                         company_id,  # Explicitly set the company_id
#                     ))
#
#                     # Get the ID of the inserted stock move
#                     stock_move_id = self.env.cr.fetchone()[0]
#
#                     # Confirm, Assign, and Complete the Stock Move using raw SQL
#                     try:
#                         # Confirm the stock move (changing state to 'confirmed')
#                         self.env.cr.execute("""
#                                UPDATE stock_move
#                                SET state = 'confirmed'
#                                WHERE id = %s
#                            """, (stock_move_id,))
#
#                         # Assign the stock move (changing state to 'assigned')
#                         self.env.cr.execute("""
#                                UPDATE stock_move
#                                SET state = 'assigned'
#                                WHERE id = %s
#                            """, (stock_move_id,))
#
#                         # Mark the stock move as done (changing state to 'done' to reduce stock)
#                         self.env.cr.execute("""
#                                UPDATE stock_move
#                                SET state = 'done'
#                                WHERE id = %s
#                            """, (stock_move_id,))
#
#                     except Exception as e:
#                         raise UserError(_('Error processing stock move: %s') % str(e))
#
#         return res
#     def action_confirm(self):
#         # Call the original confirm action to proceed with the standard confirmation workflow
#         res = super(SaleOrder, self).action_confirm()
#
#         # Check each order line for out-of-stock products
#         for line in self.order_line:
#             if line.product_template_id:
#                 for bundle_line in line.product_template_id.bundle_line_ids:
#                     product = bundle_line.product_id
#                     required_qty = bundle_line.quantity
#
#                     # If product stock is insufficient, create an RFQ
#                     if product.qty_available < required_qty:
#                         self._create_request_for_quotation(product, required_qty - product.qty_available)
#
#         return res
#
#     def _create_request_for_quotation(self, product, quantity):
#         """ Helper method to create a Request for Quotation (RFQ) """
#         # Find a supplier for the product
#         vendor = product.seller_ids[:1]  # Get the first vendor associated with the product
#         if not vendor:
#             return  # Skip if no vendor is found for the product
#
#         # Create RFQ
#         purchase_order = self.env['purchase.order'].create({
#             'partner_id': vendor.partner_id.id,  # Set vendor using partner_id
#             'order_line': [(0, 0, {
#                 'product_id': product.id,
#                 'product_qty': quantity,
#                 'price_unit': vendor.price,  # Use vendor's price if available
#                 'date_planned': fields.Date.today(),
#             })]
#         })
#         purchase_order.message_post(body=f"Automatically created RFQ for out-of-stock product {product.display_name}")
