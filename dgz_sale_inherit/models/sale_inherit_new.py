from odoo import models, fields, api,_


class SaleInheritt(models.Model):
    _inherit = 'sale.order'

    cancel_reason = fields.Char(string="Reason For Cancel")


    def write(self, vals):
        res = super(SaleInheritt, self).write(vals)
        if self.state == 'draft' and self.opportunity_id:
            self.opportunity_id.expected_revenue = self.amount_total

        for order in self:
            if order.state == 'saleconfirm':
                custom_rec = self.env['sale.order.custom'].search([
                    ('sale_order_number', '=', order.name)
                ], limit=1)

                if custom_rec:
                    # Update existing custom record
                    custom_rec.write({
                        'sale_order_number': order.name,
                        'customer_name': order.partner_id.name or '',
                        # You could also update delivery_attachment if needed
                    })
                else:
                    # Create if it doesn't exist
                    self.env['sale.order.custom'].create({
                        'sale_order_number': order.name,
                        'customer_name': order.partner_id.name or '',
                    })

        return res

    def action_cancel(self):
        cancel_warning = self._show_cancel_wizard()
        if cancel_warning:
            self.ensure_one()
            template_id = self.env['ir.model.data']._xmlid_to_res_id(
                'sale.mail_template_sale_cancellation', raise_if_not_found=False
            )
            lang = self.env.context.get('lang')
            template = self.env['mail.template'].browse(template_id)
            if template.lang:
                lang = template._render_lang(self.ids)[self.id]
            ctx = {
                'default_use_template': bool(template_id),
                'default_template_id': template_id,
                'default_order_id': self.id,
                'mark_so_as_canceled': True,
                'default_email_layout_xmlid': "mail.mail_notification_layout_with_responsible_signature",
                'model_description': self.with_context(lang=lang).type_name,
            }
            return {
                'name': _('Cancel %s', self.type_name),
                'view_mode': 'form',
                'res_model': 'sale.order.cancel',
                'view_id': self.env.ref('dgz_sale_inherit.sale_order_cancel_view_form').id,
                'type': 'ir.actions.act_window',
                'context': ctx,
                'target': 'new'
            }
        else:
            return self._action_cancel()






