from odoo import models, fields, api, _

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    @api.model
    def get_approved_quotes(self):
        data = []
        approved_quotes = self.search([
            ('accountant_approval_status', '=', 'approved'),
            ('state', '=', 'sale'),
            ('delivery_status', '!=', 'done')
        ])
        for quotations in approved_quotes:
            state_label = dict(self._fields['state'].selection).get(quotations.state, quotations.state)
            vals = {
                'id': quotations.id,
                'name': quotations.name,
                'customer_name': quotations.partner_id.name,  # ✅ Now returning the actual name
                'address': quotations.partner_shipping_id.display_name or '',  # ✅ Fix for address
                'state': state_label,
                'date': quotations.delivery_date.strftime('%d-%m-%Y') if quotations.delivery_date else '',
            }
            data.append(vals)
        return data




    @api.model
    def get_op_manager_approved_quotes(self):
        data = []
        approved_quotes = self.search([
            ('operation_approval', '=', 'approved'),
            ('state', '=', 'operation_approved'),
            ('delivery_status', '!=', 'done')
        ])

        for quotations in approved_quotes:
            state_label = dict(self._fields['state'].selection).get(quotations.state, quotations.state)
            vals = {
                'id': quotations.id,
                'name': quotations.name,
                'customer_name': quotations.partner_id.name,  # ✅ Now returning the actual name
                'address': quotations.partner_shipping_id.display_name or '',  # ✅ Fix for address
                'state': state_label,
                'date': quotations.delivery_date.strftime('%d-%m-%Y') if quotations.delivery_date else '',
            }
            data.append(vals)

        return data

    @api.model
    def get_notification(self):
        line = []
        new_quotations = self.search([('state', '=', 'draft')])
        for rec in new_quotations:
            line.append({
                'id': rec.id,
                'name': rec.name,
                'partner_id': rec.partner_id.name,
                'validity_date': rec.validity_date,
                'state': rec.state,
            })
        return line
