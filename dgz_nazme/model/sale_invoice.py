import re
from email.policy import default

from odoo import fields, models, api, _, http
from odoo.exceptions import UserError, AccessError, ValidationError
from odoo.tools import float_is_zero, float_compare, float_round
from lxml import html

from odoo.tools.populate import compute
from lxml import etree

READONLY_FIELD_STATES = {
    state: [('readonly', True)]
    for state in {'sale', 'done', 'cancel', 'after_qc_completed'}
}
REQUIRED_FIELD_STATES_NEW = {
    state: [('required', True)]
    for state in {'sale_ex_approved', 'sale', 'done', 'cancel'}
}
LOCKED_FIELD_STATES = {
    state: [('readonly', True)]
    for state in {'done', 'cancel'}
}

INVOICE_STATUS = [
    ('upselling', 'Upselling Opportunity'),
    ('invoiced', 'Fully Invoiced'),
    ('to invoice', 'To Invoice'),
    ('no', 'Nothing to Invoice')
]


class SalesInvoices(models.Model):
    _inherit = 'sale.order'
    _order = 'sale_date desc'

    user_id = fields.Many2one(
        'res.users',
        string='Salesperson',
        default=lambda self: self.env.user
    )

    expected_delivery = fields.Date(string='Expected Delivery')
    days_between = fields.Integer(string='Days Between', compute='_compute_days_between', store=True)

    invoice_number = fields.Char(string='Invoice Number', readonly=True)
    payment_status = fields.Char(string='Payment Status', readonly=True, compute='_compute_payment_status')

    purchase_intention = fields.Char(string="Purchase Status", compute='_compute_purchase_order_numbers')
    is_payment_info_set = fields.Boolean(string='Payment Info Set', default=False)
    state = fields.Selection([
        ('draft', 'Quotation'),
        ('sent', 'Quotation Sent'),
        ('saleconfirm', 'Sales order'),
        ('sale_ex_approved', 'Sales Executive Approved'),
        ('sale', 'Accountant Approved'),
        ('operation_approved', 'Operation Manager Approved'),
        ('after_qc_completed', 'After Qc Completed'),
        # ('delivery_schedule', 'Delivery Schedule'),
        ('delivery_completed', 'Delivery Completed'),
        ('complete', 'Order Completed'),
        ('done', 'Locked'),
        ('cancel', 'Cancelled'),
    ], string='Status', tracking=True)
    confirmation_status = fields.Char(string="Status", compute="_compute_confirmation_status", store=True)
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string="Customer",
        required=True, readonly=False, change_default=True, index=True,
        tracking=1,
        states=READONLY_FIELD_STATES,
        domain="[('type', '=', 'contact'), ('company_id', 'in', (False, company_id))]")

    partner_invoice_id = fields.Many2one(
        comodel_name='res.partner',
        string="Invoice Address",
        compute='_compute_partner_invoice_id',
        store=True, readonly=False, required=True, precompute=True,
        states=LOCKED_FIELD_STATES,
        domain="['&', '|', ('company_id', '=', False), ('company_id', '=', company_id), ('type', '=', 'invoice')]"
    )
    partner_shipping_id = fields.Many2one(
        comodel_name='res.partner',
        string="Delivery Address",
        compute='_compute_partner_shipping_id',
        store=True, readonly=False, required=True, precompute=True,
        states=LOCKED_FIELD_STATES,
        domain="['&', '|', ('company_id', '=', False), ('company_id', '=', company_id), ('type', '=', 'delivery')]", )

    purchase_collection = fields.Selection([('assigned', 'Assigned'),
                                            ('non_assigned', 'Non Assigned')], string="Collection")
    delivery_status_product = fields.Char(
        string="Delivery Status",
        compute="_compute_show_schedule_delivery",
        store=True,
        default='Delivery Pending'
    )
    # delivery_status = fields.Selection([
    #     ('draft', 'Waiting'),
    #     ('waiting', 'Waiting Another Operation'),
    #     ('confirmed', 'Waiting'),
    #     ('assigned', 'Ready'),
    #     ('pending', 'Delivery Pending'),
    #     ('done', 'Delivery Done'),
    #     ('cancel', 'Cancelled')
    # ], string="Delivery Status", compute="_compute_delivery_status", store=True)
    delivery_schedule_date = fields.Date(
        string="Delivery Schedule Date", compute='_compute_delivery_schedule_date'
    )
    collection_agent = fields.Many2one('res.users', string="Collection Agent")
    assigned_agent = fields.Many2one('res.users', string="Assigned Agent")
    collection_agent_dit = fields.Many2one('res.users', string="Collection Agent")
    product_status = fields.Char("Product Availability", compute="_compute_product_status")
    final_produt_qc = fields.Char("Final Product Qc")
    attachment_ids = fields.Many2many(
        'ir.attachment',
        string="Attachments",
        help="Attach documents here",
        attachment=True, required=True,
    )
    delivery_location = fields.Char("Delivery Location", states=REQUIRED_FIELD_STATES_NEW, )
    is_empty = fields.Boolean(string="is empty", defualt=False)
    is_user_in_group = fields.Boolean(
        compute="_compute_is_user_in_group",
        string="Is User in Group",
    )
    delivery_ref = fields.Char("Delivery ref", compute="_compute_delivery_schedule_date")
    delivery_date = fields.Datetime(string="Delivery Date", help="Add Delivery date")

    purchase_order_numbers = fields.Char(
        string="Purchase Order Numbers",
        compute="_compute_purchase_order_numbers",
        store=True
    )
    quality_checking_status = fields.Selection([
        ('pass', 'Pass'),
        ('fail', 'Fail'),
        ('unknown', 'Unknown')
    ], string="QC Status", store=True)
    stock_approved = fields.Selection([
        ('approved', 'Approved'),
        ('no_approved', 'Not Approved'),
    ], string="Wh/Stock", store=True)
    accountant_approval_status = fields.Selection(
        [('acknowledgement', 'Acknowledgement'), ('hold', 'Hold'), ('reservation', 'Reservation'),
         ('approved', 'Finance Approved'), ('rejected', 'Finance Rejected')], string="Accountant Approval")
    operation_approval = fields.Selection(
        [('acknowledgement', 'Acknowledgement'), ('hold', 'Hold'), ('approved', 'Operations Approved'),
         ('production', 'Under Production'), ('rejected', 'Operations Rejected')],
        string="Operation Manager Approve")
    oversized_attachment_url = fields.Char(
        string="Attachment URL",
        help="Stores the link of an attachment if its size exceeds 5MB", tracking=True,
    )
    is_salesman = fields.Boolean(compute='_compute_user_groups')
    is_accounting_admin = fields.Boolean(compute='_compute_user_groups')
    is_operation_manager = fields.Boolean(compute='_compute_user_groups')
    record_count_purchase = fields.Integer(string='Purchase order count',
                                           compute='_compute_record_count_purchase_order')
    purchase_total = fields.Float("Purchase Total", compute='_compute_purchase_total')
    invoice_amount = fields.Float("Invoice Amount", compute='_compute_invoice_amount')
    extra_expenses_amount = fields.Float(string="Extra Expenses Amount", compute='_compute_extra_prices')
    net_profit = fields.Float(string="Net profit", compute='_compute_net_profit')
    expenses_count = fields.Integer(string="Expenses", compute='_compute_extra_prices')
    is_editable = fields.Boolean(
        string="Is Editable",
        compute="_compute_is_editable",
    )
    is_direct_delivery = fields.Boolean(
        string="Is Direct Delivery",
        default=False

    )
    vat_no = fields.Char('Vat Number')

    accountant_rejection_reason = fields.Text(string="Reason For Account Rejection")
    accountant_hold_reason = fields.Text(string="Reason For Account Hold")
    operation_manager_rejection_reason = fields.Text(string="Reason For Operation Manager Rejection")
    operation_manager_hold_reason = fields.Text(string="Reason For Operation Manager Hold")
    is_readonly = fields.Boolean(string="Is Readonly", defualt=False, compute='_compute_user_groups')
    payed_amount = fields.Monetary(string="Paid Amount", compute="_compute_payment_status", store=True,
                                   currency_field='currency_id')
    attachment_need_or_not = fields.Selection(selection=[
        ('need', "Attachment Need"),
        ('url_need', "Url Need"), ('not_need', "Not Need"), ], string="Attachment Need or Not", defualt='need')

    delivery_need_or_not = fields.Selection(
        [('delivery_need', 'Agent Delivery'),('customer_delivery','Customer Direct Delivery'),('courier','Courier'),('no_need_delivery', 'No Need Delivery')],string="Delivery Type")
    is_approved = fields.Boolean(string="is approved", default=False)
    street = fields.Char(string="Street")
    street2 = fields.Char(string="Street")
    city = fields.Char(string="Street")
    state_id = fields.Many2one(
        'res.country.state', string="Fed. State", domain="[('country_id', '=?', country_id)]"
    )
    zip = fields.Char(string="Char")
    country_id = fields.Many2one(string="Country", comodel_name='res.country',
                                 help="Country for which this tag is available, when applied on taxes.")

    customer_phone = fields.Char(
        related='partner_id.phone',
        string="Phone",
        help="Customer's phone number from the selected partner", readonly=False, tracking=True,
    )

    finance_concern_person = fields.Char(
        string="Finance Concern Person",
        related='partner_id.finance_concern_person',
        help="Name of the person responsible for finance-related matters", readonly=False, tracking=True,
    )

    email_id = fields.Char(
        string="Email ID",
        related='partner_id.email_id', readonly=False,
        help="Email ID of the finance concern person", tracking=True,
    )

    phone_number = fields.Char(
        string="Phone Number",
        related='partner_id.phone_number', readonly=False,
        help="Phone number of the finance concern person", tracking=True,
    )

    order_concern_person = fields.Char(
        string="Order Concern Person",
        related='partner_id.order_concern_person', readonly=False,
        help="Name of the person responsible for order-related matters", tracking=True,
    )

    order_email_id = fields.Char(
        string="Email ID",
        related='partner_id.order_email_id', readonly=False,
        help="Email ID of the order concern person", tracking=True,
    )

    order_phone_number = fields.Char(
        string="Phone Number",
        related='partner_id.order_phone_number', readonly=False,
        help="Phone number of the order concern person", tracking=True,
    )

    attachment_link_boolian = fields.Boolean(string="attchment boolian", defualt=False)
    # preproduction_video=fields.Binary(string="Pre Production Video")
    final_art_link = fields.Char(string="Final Art Work")
    # final_art_attachment_ids = fields.Many2many(
    #     'ir.attachment',
    #     'res_partner_final_art_attachment_ids',  # Unique relation table name
    #     'partner_id', 'attachment_id',
    #     string='Final Art Work'
    # )
    # preproduction_video = fields.Many2many(
    #     'ir.attachment',
    #     'res_partner_preproduction_video',  # Unique relation table name
    #     'partner_id', 'attachment_id',
    #     string="Pre Production Video"
    # )
    final_art_attachment_ids = fields.Char(string='Final Art Work')

    preproduction_video = fields.Char(string="Pre Production Video")

    is_order_complete = fields.Boolean(string="Order Complete", defualt=False)
    is_commission = fields.Selection([('no', 'No'), ('yes', 'Yes'), ])
    commission_amount = fields.Float('Commission Amount')
    is_fast_delivery_approved = fields.Boolean(string="Fast Delivery Approved", default=False)
    order_concern_address = fields.Boolean(string="Contact Other Address")
    order_finance_address = fields.Boolean(string="Finance Other Address")

    is_operation = fields.Boolean()
    operation = fields.Boolean()
    total_hide = fields.Boolean(default=True)

    invoice_status = fields.Selection(
        selection=INVOICE_STATUS,
        string="Invoice Status",
        compute='_compute_invoice_status',
        store=True)
    # def _compute_is_salesman(self):
    #     for record in self:
    #         user = self.env.user
    #         is_operation_manager = user.has_group('dgz_nazme.group_operation_manager')
    #         if is_operation_manager and record.user_id != user:
    #             record.is_operation = True
    warning_note = fields.Char(
        string="Warning Note",
        compute="_compute_warning_note",
        store=False
    )

    # note = fields.Html(
    #     string="Terms & Conditions",
    #     default=lambda self: self._default_note_template(),
    # )
    location_dest_id = fields.Many2one(
        'stock.location', "Warehouse Location", store=True, readonly=False)
    location_dir_dest_id = fields.Many2one(
        'stock.location', "Warehouse Location", store=True, readonly=False)

    note_cleaned_for_report = fields.Html(
        string='Cleaned Note',
        compute='_compute_note_cleaned_for_report',
        store=True
    )

    concern_person_name = fields.Many2one(
        'partner.order.person',
        string="Concern Person",
        domain="[('partner_id', '=', partner_id)]"  # only show contacts linked to this customer
    )
    concern_person_email = fields.Char(
        string="Concern Person Email",
        related="concern_person_name.email",
        store=True,
        readonly=True
    )

    concern_person_phone = fields.Char(
        string="Concern Person Phone",
        related="concern_person_name.phone",
        store=True,
        readonly=True
    )

    concern_person_name_finance = fields.Many2one(
        'partner.finance.person',
        string="Finance Concern Person",
        domain="[('partner_id', '=', partner_id)]",
        # only show contacts linked to this customer
    )
    concern_person_email_finance = fields.Char(
        string="Finance Concern Email",
        related="concern_person_name_finance.email",
        store=True,
    )

    concern_person_phone_finance = fields.Char(
        string="Finance Concern Phone",
        related="concern_person_name_finance.phone",
        store=True,
    )
    advance_amount = fields.Monetary(string="Advance payment", store=True,
                                   currency_field='currency_id')
    record_count = fields.Integer(string='Record Count', compute='_compute_record_count')

    location_customer_dest_id = fields.Many2one(
        'stock.location', "Warehouse Location", store=True, readonly=False)
    picked_customer = fields.Char(string='Customer ')
    courier_partner = fields.Char(string='Courier Partner')
    courier_partner_new = fields.Many2one(
        'courier.agent',
        string='Courier Partner'
    )
    courier_ids = fields.Many2many(
        'ir.attachment',
        'sale_order_courier_attachment_rel',  # another unique table
        'sale_order_id',
        'attachment_id',
        string="Courier Image",
        help="Attach courier documents for courier delivery",
    )

    location_courier_dest_id = fields.Many2one(
        'stock.location', "Warehouse Location", store=True, readonly=False)
    delivery_type = fields.Selection(
        [
            ('employee', 'Employee'),
            ('customer', 'Customer'),
            ('courier', 'Courier')
        ],
        string="Delivery Type",
    )
    direct_assigned_agent = fields.Many2one('res.users', string="Assigned Agent")
    location_direct_customer_dest_id = fields.Many2one(
        'stock.location', "Warehouse Location", store=True, readonly=False)
    picked_direct_customer = fields.Char(string='Customer ')
    location_direct_courier_dest_id = fields.Many2one(
        'stock.location', "Warehouse Location", store=True, readonly=False)
    direct_courier_partner = fields.Char(string='Courier Partner')
    direct_courier_partner_new = fields.Many2one(
        'courier.agent',
        string='Courier Partner'
    )
    direct_courier_ids = fields.Many2many(
        'ir.attachment',
        'sale_order_direct_courier_attachment_rel',  # unique table
        'sale_order_id',
        'attachment_id',
        string="Direct Courier Image",
        help="Attach courier documents for direct delivery",
    )


    signature_sale = fields.Binary(string="Sign")
    courier_delivery_complete=fields.Boolean(string="courier delivery complete")

    def cron_update_product_state(self):
        """Update sale order line product state based on delivery status."""
        delivery_status_product = 'Delivery Pending'

        # Find orders that are fully delivered
        sale_orders = self.search([
            ('state', 'in', ['delivery_completed']),  # confirmed orders
            ('delivery_status_product', '=', 'Delivery Pending')  # Odoo default field
        ])

        for order in sale_orders:
            for line in order.order_line:
                if line.product_state != "Delivery done":
                    line.write({'product_state': "Delivery done"})

    @api.onchange('concern_person_name_finance')
    def _onchange_concern_person_name_finance(self):
        """Auto fill email and phone when a concern person is selected."""
        for record in self:
            if record.concern_person_name_finance:
                record.concern_person_email_finance = record.concern_person_name_finance.email
                record.concern_person_phone_finance = record.concern_person_name_finance.phone
            else:
                record.concern_person_name_finance = False
                record.concern_person_name_finance = False

    @api.onchange('concern_person_name')
    def _onchange_concern_person_name(self):
        """Auto fill email and phone when a concern person is selected."""
        for record in self:
            if record.concern_person_name:
                record.concern_person_email = record.concern_person_name.email
                record.concern_person_phone = record.concern_person_name.phone
            else:
                record.concern_person_email = False
                record.concern_person_phone = False

    @api.constrains('attachment_ids', 'attachment_need_or_not')
    def _check_required_attachments(self):
        """Ensure attachments follow required logic and file size <= 5 MB."""
        size_limit = 5 * 1024 * 1024  # 5 MB

        for rec in self:
            # Reset URL flag
            # rec.attachment_link_boolian = False

            # --- 🔹 Always check file size for any uploaded attachments ---
            for attachment in rec.attachment_ids:
                if attachment.file_size and attachment.file_size > size_limit:
                    rec.attachment_link_boolian = True
                    raise ValidationError(_(
                        "The attachment '%s' exceeds the 5 MB file size limit. "
                        "Please either remove this file or provide it via URL (set 'Attachment need or not' to 'Url need' and remove these document)."
                    ) % attachment.name)

            # --- 🔹 Case 1: Attachments required ---
            if rec.attachment_need_or_not == 'need' and not rec.attachment_ids:
                raise ValidationError(_("Please upload the required attachment(s)."))

            # --- 🔹 Case 2: URL required ---
            if rec.attachment_need_or_not == 'url_need' and not rec.oversized_attachment_url:
                raise ValidationError(_("Please provide the required attachment URL."))

    @api.depends('note')
    def _compute_note_cleaned_for_report(self):
        for order in self:
            if order.note:
                # Use regex to replace one or more occurrences of '&nbsp;' with a single space
                clean_html = re.sub(r'(&nbsp;)+', ' ', order.note)
                order.note_cleaned_for_report = clean_html
            else:
                order.note_cleaned_for_report = False

    # @api.model
    # def _default_note_template(self):
    #     payment_term_name = self.payment_term_id.name if self.payment_term_id else "___"
    #     return self._build_note(payment_term_name)
    #
    # def _build_note(self, payment_term_name):
    #     return f"""<p><strong>PAYMENT TERMS</strong></p>
    #     <p>{payment_term_name}</p>
    #     <p><strong>TERMS AND CONDITIONS</strong></p>
    #     <ul>
    #       <li>50% advance & balance upon delivery</li>
    #       <li>delivery : 6 working days from all approval</li>
    #     </ul>
    #     """
    #
    # @api.onchange('payment_term_id')
    # def _onchange_payment_term_id(self):
    #     if self.payment_term_id:
    #         payment_term_name = self.payment_term_id.name
    #         if self.note:
    #             # Parse existing note content
    #             try:
    #                 tree = html.fromstring(self.note)
    #                 # Find the payment term paragraph (second <p> tag after <strong>PAYMENT TERMS</strong>)
    #                 payment_term_p = tree.xpath("//p[strong[text()='PAYMENT TERMS']]/following-sibling::p[1]")
    #                 if payment_term_p:
    #                     # Update only the payment term text
    #                     payment_term_p[0].text = payment_term_name
    #                     # Convert back to HTML string
    #                     self.note = html.tostring(tree, encoding='unicode')
    #                 else:
    #                     # Fallback to default note if structure is unexpected
    #                     self.note = self._build_note(payment_term_name)
    #             except Exception:
    #                 # If parsing fails, fallback to default note
    #                 self.note = self._build_note(payment_term_name)
    #         else:
    #             # If no note exists, set the default
    #             self.note = self._build_note(payment_term_name)

    # @api.onchange('payment_term_id')
    # def _onchange_adding_pmt_id_to_note(self):
    #     if not self.payment_term_id:
    #         return
    #
    #     new_term_name = self.payment_term_id.display_name
    #
    #     # --- 1. Headers ---
    #     term_header = '<p><strong>PAYMENT TERMS</strong></p>'
    #     terms_header = '<p><strong>TERMS AND CONDITIONS</strong></p>'
    #
    #     # --- 2. Default Payment Terms Block ---
    #     default_payment_points = f"""
    #                {term_header}
    #                <p>{new_term_name}</p>
    #                <ul>
    #                    <li>Payment should be made in accordance with the terms stated above.</li>
    #                    <li>Timely settlement ensures smooth account processing and uninterrupted service.</li>
    #                    <li>Any delay in payment may result in additional charges or interest as per policy.</li>
    #                    <li>We appreciate your cooperation in adhering to the agreed schedule.</li>
    #                </ul>
    #            """
    #
    #     # --- 3. Default Terms & Conditions Block ---
    #     default_terms_points = f"""
    #                {terms_header}
    #                <ul>
    #                    <li>All goods and services are provided in accordance with company policies and applicable laws.</li>
    #                    <li>Orders once confirmed cannot be cancelled without prior approval.</li>
    #                    <li>The company shall not be liable for delays caused by circumstances beyond its control.</li>
    #                    <li>By proceeding, the customer agrees to abide by the stated terms and conditions.</li>
    #                </ul>
    #            """
    #
    #     # --- 4. Prepare current note ---
    #     current_note = self.note or ''
    #
    #     # --- 5. Remove old PAYMENT TERMS section if it exists ---
    #     current_note = re.sub(
    #         r'(?s)<p><strong>PAYMENT TERMS</strong></p>.*?(?=<p><strong>TERMS AND CONDITIONS</strong></p>|$)',
    #         '',
    #         current_note).strip()
    #
    #     # --- 6. Remove old TERMS & CONDITIONS section if it exists ---
    #     current_note = re.sub(r'(?s)<p><strong>TERMS AND CONDITIONS</strong></p>.*$',
    #                           '',
    #                           current_note).strip()
    #
    #     # --- 7. Rebuild the note with fresh content ---
    #     self.note = f"{default_payment_points}{default_terms_points}{current_note}"
    #
    @api.depends('state')
    def _compute_warning_note(self):
        for rec in self:
            if rec.show_schedule_delivery and rec.state == 'operation_approved':
                if not rec.delivery_need_or_not:
                    rec.warning_note = _("⚠ Select value in delivery need or not and continue")
                else:
                    rec.warning_note = _("⚠ Continue with schedule delivery")
            else:
                rec.warning_note = False

    @api.depends('state', 'order_line.invoice_status')
    def _compute_invoice_status(self):
        """
        Compute the invoice status of a SO. Possible statuses:
        - no: if the SO is not in status 'sale' or 'done', we consider that there is nothing to
          invoice. This is also the default value if the conditions of no other status is met.
        - to invoice: if any SO line is 'to invoice', the whole SO is 'to invoice'
        - invoiced: if all SO lines are invoiced, the SO is invoiced.
        - upselling: if all SO lines are invoiced or upselling, the status is upselling.
        """
        unconfirmed_orders = self.filtered(
            lambda so: so.state not in ['sale', 'done', 'operation_approved', 'after_qc_completed', 'complete',
                                        'delivery_completed'])
        unconfirmed_orders.invoice_status = 'no'
        confirmed_orders = self - unconfirmed_orders
        if not confirmed_orders:
            return
        line_invoice_status_all = [
            (d['order_id'][0], d['invoice_status'])
            for d in self.env['sale.order.line'].read_group([
                ('order_id', 'in', confirmed_orders.ids),
                ('is_downpayment', '=', False),
                ('display_type', '=', False),
            ],
                ['order_id', 'invoice_status'],
                ['order_id', 'invoice_status'], lazy=False)]
        for order in confirmed_orders:
            line_invoice_status = [d[1] for d in line_invoice_status_all if d[0] == order.id]
            if order.state not in ('sale', 'done', 'operation_approved', 'after_qc_completed', 'complete',
                                   'delivery_completed'):
                order.invoice_status = 'no'
            elif any(invoice_status == 'to invoice' for invoice_status in line_invoice_status):
                order.invoice_status = 'to invoice'
            elif line_invoice_status and all(invoice_status == 'invoiced' for invoice_status in line_invoice_status):
                order.invoice_status = 'invoiced'
            elif line_invoice_status and all(
                    invoice_status in ('invoiced', 'upselling') for invoice_status in line_invoice_status):
                order.invoice_status = 'upselling'
            else:
                order.invoice_status = 'no'

    @api.onchange('partner_id')
    def _onchange_partner_id_vat(self):
        for order in self:
            order.vat_no = order.partner_id.vat or ''
            order.order_concern_person = order.partner_id.order_concern_person
            order.order_email_id = order.partner_id.order_email_id
            order.order_phone_number = order.partner_id.order_phone_number
            order.finance_concern_person = order.partner_id.finance_concern_person
            order.email_id = order.partner_id.email_id
            order.phone_number = order.partner_id.phone_number

    # @api.onchange('order_concern_address')
    # def _onchange_order_concern_address(self):
    #     if self.order_concern_address:
    #         self.order_concern_person = False
    #         self.order_email_id = False
    #         self.order_phone_number = False

    def action_confirm(self):
        res = super(SalesInvoices, self).action_confirm()

        # Cancel the generated stock pickings.
        for order in self:
            order.date_order = order.sale_date
            pickings = order.picking_ids.filtered(lambda p: p.state not in ['cancel', 'done'])
            for picking in pickings:
                picking.action_cancel()

        return res

    #
    # def _create_invoices(self, grouped=False, final=False, date=None):
    #     """
    #     Override to allow invoice creation in custom states.
    #     """
    #     allowed_states = ['sale', 'sale_ex_approved', 'operation_approved', 'after_qc_completed', 'delivery_schedule','complete']
    #     for order in self:
    #         if order.state not in allowed_states:
    #             raise UserError(_(
    #                 'You can only create an invoice when the order is in one of the following states: %s. '
    #                 'Current state: %s') % (', '.join(allowed_states), order.state))
    #
    #     # Call the parent method to create invoices
    #     return super(SalesInvoices, self)._create_invoices(grouped=grouped, final=final, date=date)

    # def _get_invoiceable_lines(self, final=False):
    #     """
    #     Override to ensure lines are invoiceable in custom states.
    #     """
    #     # Get invoiceable lines from the parent method
    #     invoiceable_lines = super(SalesInvoices, self)._get_invoiceable_lines(final=final)
    #     # If no invoiceable lines are found, check if we can force invoicing in custom states
    #     allowed_states = ['sale', 'sale_ex_approved', 'operation_approved', 'after_qc_completed', 'delivery_schedule','complete']
    #     print(allowed_states,"allowed states")
    #     print(invoiceable_lines)
    #     if not invoiceable_lines and self.state in allowed_states:
    #         invoiceable_lines = self.order_line.filtered(lambda l: l.product_id and l.qty_to_invoice > 0)
    #         if not invoiceable_lines:
    #             # If still no invoiceable lines, assume ordered quantities for allowed states
    #             for line in self.order_line:
    #                 if line.product_id and line.product_id.invoice_policy == 'order':
    #                     line.qty_to_invoice = line.product_uom_qty - line.qty_invoiced
    #                 elif line.product_id and line.product_id.invoice_policy == 'delivery':
    #                     # Optionally, allow invoicing even for delivered quantities
    #                     line.qty_to_invoice = line.product_uom_qty - line.qty_invoiced
    #                 if line.qty_to_invoice > 0:
    #                     invoiceable_lines |= line
    #     return invoiceable_lines

    # @api.onchange('attachment_ids')
    # def _onchange_attachment_ids(self):
    #     """Prevent attachments >5MB, show warning notification, and allow URL input."""
    #     size_limit = 5 * 1024 * 1024  # 5MB in bytes
    #     valid_attachments = []
    #     large_file_detected = False
    #
    #     for attachment in self.attachment_ids:
    #         if attachment.file_size and attachment.file_size > size_limit:
    #             large_file_detected = True  # Flag large file
    #         else:
    #             valid_attachments.append(attachment.id)  # Keep valid ones
    #
    #     if large_file_detected:
    #         self.attachment_ids = [(6, 0, valid_attachments)]  # Keep only valid attachments
    #         self.attachment_link_boolian = True  # Show URL field
    #
    #         # Return a notification warning
    #         return {
    #             'warning': {
    #                 'title': _("Warning"),
    #                 'message': _("File size is more than 5MB. You can add its URL instead."),
    #                 'type': 'notification',
    #                 'sticky': True,
    #             }
    #         }

    # chatter_hide=fields.Boolean(string="Chatter hide",defualt=False)

    # street_invoice = fields.Char()
    # street2_invoice = fields.Char()
    # zip_invoice = fields.Char(change_default=True)
    # city_invoice = fields.Char()
    # state_id_invoice = fields.Many2one("res.country.state", string='State', ondelete='restrict')
    #
    # country_id_invoice = fields.Many2one('res.country', string='Country', ondelete='restrict')
    # country_code_invoice = fields.Char(related='country_id.code', string="Country Code")
    # street_delivery = fields.Char()
    # street2_delivery = fields.Char()
    # zip_delivery = fields.Char(change_default=True)
    # city_delivery = fields.Char()
    # state_id_delivery = fields.Many2one("res.country.state", string='State', ondelete='restrict')
    #
    # country_id_delivery = fields.Many2one('res.country', string='Country', ondelete='restrict')
    # country_code_delivery = fields.Char(related='country_id.code', string="Country Code")
    #
    # @api.onchange('partner_id')
    # def _onchange_partner_id(self):
    #
    #     """Auto-fill invoice and delivery address details from the selected customer."""
    #

    # def hide_chatter(self):
    #     """ Hide the chatter """
    #     self.write({'chatter_hide': True})
    #
    # def show_chatter(self):
    #     """ Show the chatter """
    #     self.write({'chatter_hide': False})

    # @api.onchange('date_order', 'delivery_date')
    # def _onchange_check_delivery_gap(self):
    #     """This method runs when fields change in the UI but does not persist data."""
    #     for order in self:
    #         if order.date_order and order.delivery_date:
    #             order_date = order.date_order.date()
    #             delivery_date_new = order.delivery_date
    #
    #             gap = (delivery_date_new - order_date).days
    #             # Always set is_approved based on gap
    #             order.is_approved = gap < 7  # Set True if gap < 7 days
    #
    #             if gap < 7:
    #                 return {
    #                     'warning': {
    #                         'title': "Fast Delivery Alert",
    #                         'message': "Delivery Date is less than 7 days from Order Date. Approval is required."
    #                     }
    #                 }

    # def fields_get(self, allfields=None, attributes=None):
    #     res = super(SalesInvoices, self).fields_get(allfields, attributes)
    #     # Make all fields readonly when is_bool is True
    #     for rec in self:
    #         if rec.is_fast_delivery_approved:
    #             for field in res:
    #                 res[field]['readonly'] = True
    #     return res

    # def fields_get(self, allfields=None, attributes=None):
    #     fields_data = super().fields_get(allfields=allfields, attributes=attributes)
    #     # Log to debug the record and is_bool value
    #     # Check if record exists and is_bool is True
    #     if self and self.is_bool:
    #         for field_name, field in fields_data.items():
    #             if field_name not in ["message_follower_ids"]:  # Exclude this field
    #                 field["readonly"] = True  # Make field readonly
    #                 _logger.info("Field '%s' set to readonly", field_name)
    #     return fields_data

    def _update_approval_status(self):
        """Common function to update approval status."""
        for order in self:
            if order.date_order and order.delivery_date and not order.is_fast_delivery_approved:
                order_date = order.date_order.date()
                delivery_date_new = order.delivery_date.date()  # convert datetime to date
                gap = (delivery_date_new - order_date).days
                order.is_approved = gap < 3  # Set True if gap < 3 days

    courier_history_count = fields.Integer(
        string="Courier Delivery",
        compute="_compute_courier_history_count"
    )

    def _compute_courier_history_count(self):
        for rec in self:
            rec.courier_history_count = self.env['customer.delivery.history'].search_count([
                ('sale_order_id', '=', rec.id),('is_courier','=',True)
            ])
            print(rec.courier_history_count,'courier_history_count')

    def action_view_courier_history(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Customer Delivery History',
            'res_model': 'customer.delivery.history',
            'view_mode': 'tree,form',
            'domain': [
                ('sale_order_id', '=', self.id),
                ('is_courier', '=', True)
            ],
            'context': {'default_sale_order_id': self.id},
        }

    def courier_delivery(self):
        self.ensure_one()
        wizard_lines = []

        for line in self.order_line.filtered(lambda l: l.product_id and l.product_id.type != 'service'):
            if line.product_state in ['After QC Completed', 'Partial delivery','In Operation']:
                wizard_lines.append((0, 0, {
                    'product_id': line.product_id.id,
                    'required_qty': line.product_uom_qty,
                    'box_count': line.box_count,
                    'product_status': line.product_state,
                    'image_128': line.image_128,
                    'delivered_qty':line.delivered_qty
                }))

        wizard = self.env['customer.wizard'].create({
            'product_line_ids': wizard_lines,
            'sale_order_no': self.name,
            'customer': self.partner_id.id,
            'courier_partner': self.courier_partner_new.name,
            'delivery_date': self.delivery_date,
            'is_courier':True

        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'customer.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
            'view_id': self.env.ref('dgz_nazme.view_customer_wizard_form').id,
        }



    delivery_history_count = fields.Integer(
        string="Customer Delivery",
        compute="_compute_delivery_history_count"
    )

    def _compute_delivery_history_count(self):
        for rec in self:
            print('hellooo')
            rec.delivery_history_count = self.env['customer.delivery.history'].search_count([
                ('sale_order_id', '=', rec.id),('is_courier','=',False)
            ])
            print('rec.delivery_history_count',rec.delivery_history_count)


    def action_view_delivery_history(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Customer Delivery History',
            'res_model': 'customer.delivery.history',
            'view_mode': 'tree,form',
            'domain': [('is_courier','=',False),('sale_order_id', '=', self.id)],
            'context': {'default_sale_order_id': self.id},
        }
    def customer_delivery(self):
        self.ensure_one()
        wizard_lines = []

        for line in self.order_line.filtered(lambda l: l.product_id and l.product_id.type != 'service'):
            if line.product_state in ['After QC Completed', 'Partial delivery','In Operation']:
                wizard_lines.append((0, 0, {
                    'product_id': line.product_id.id,
                    'required_qty': line.product_uom_qty,
                    'box_count': line.box_count,
                    'product_status': line.product_state,
                    'image_128': line.image_128,
                    'delivered_qty': line.delivered_qty

                }))


        wizard = self.env['customer.wizard'].create({
            'product_line_ids': wizard_lines,
            'sale_order_no': self.name,
            'customer':self.partner_id.id,
            'picked_customer_name': self.picked_customer,
            'assigned_agent':self.assigned_agent.id,
            'delivery_date':self.delivery_date




        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'customer.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
            'view_id': self.env.ref('dgz_nazme.view_customer_wizard_form').id,
        }



    # direct_customer_delivery = fields.Integer(
    #     string="Customer Delivery",
    #     compute="_compute_direct_customer"
    # )
    #
    # def _compute_direct_customer(self):
    #     for rec in self:
    #         print('hellooo')
    #         rec.direct_customer_delivery = self.env['customer.delivery.history'].search_count([
    #             ('sale_order_id', '=', rec.id),('is_direct_customer','=',True)
    #         ])
    #         print('rec.delivery_history_count',rec.direct_customer_delivery)
    #
    #
    # def action_view_direct_customer(self):
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Customer Delivery History',
    #         'res_model': 'customer.delivery.history',
    #         'view_mode': 'tree,form',
    #         'domain': [('is_direct_customer','=',True),('sale_order_id', '=', self.id)],
    #         'context': {'default_sale_order_id': self.id},
    #     }

    def direct_customer(self):
        self.ensure_one()
        wizard_lines = []

        for line in self.order_line.filtered(lambda l: l.product_id and l.product_id.type != 'service'):
            if line.product_state in ['No purchase order','Partial delivery']:
                wizard_lines.append((0, 0, {
                    'product_id': line.product_id.id,
                    'required_qty': line.product_uom_qty,
                    'box_count': line.box_count,
                    'product_status': line.product_state,
                    'image_128': line.image_128,
                    'delivered_qty':line.delivered_qty

                }))

        wizard = self.env['customer.wizard'].create({
            'product_line_ids': wizard_lines,
            'sale_order_no': self.name,
            'customer': self.partner_id.id,
            'picked_customer_name': self.picked_direct_customer,
            'assigned_agent': self.direct_assigned_agent.id,
            'delivery_date': self.delivery_date,
            'is_direct_customer':True

        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'customer.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
            'view_id': self.env.ref('dgz_nazme.view_customer_wizard_form').id,
        }

    # direct_courier_delivery = fields.Integer(
    #     string="Customer Delivery",
    #     compute="_compute_direct_courier"
    # )
    #
    # def _compute_direct_courier(self):
    #     for rec in self:
    #         print('hellooo')
    #         rec.direct_courier_delivery = self.env['customer.delivery.history'].search_count([
    #             ('sale_order_id', '=', rec.id), ('is_direct_courier', '=', True)
    #         ])
    #         print('rec.delivery_history_count', rec.direct_courier_delivery)
    #
    # def action_view_direct_courier(self):
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Customer Delivery History',
    #         'res_model': 'customer.delivery.history',
    #         'view_mode': 'tree,form',
    #         'domain': [('is_direct_courier', '=', True), ('sale_order_id', '=', self.id)],
    #         'context': {'default_sale_order_id': self.id},
    #     }

    def direct_courier(self):
        self.ensure_one()
        wizard_lines = []

        for line in self.order_line.filtered(lambda l: l.product_id and l.product_id.type != 'service'):
            if line.product_state in ['No purchase order','Partial delivery']:
                wizard_lines.append((0, 0, {
                    'product_id': line.product_id.id,
                    'required_qty': line.product_uom_qty,
                    'box_count': line.box_count,
                    'product_status': line.product_state,
                    'image_128': line.image_128,
                    'delivered_qty': line.delivered_qty

                }))

        wizard = self.env['customer.wizard'].create({
            'product_line_ids': wizard_lines,
            'sale_order_no': self.name,
            'customer': self.partner_id.id,
            'courier_partner': self.direct_courier_partner_new.name,
            'delivery_date': self.delivery_date,
            'is_direct_courier': True

        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'customer.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
            'view_id': self.env.ref('dgz_nazme.view_customer_wizard_form').id,
        }







        """Button: Create a new Stock Picking and Move lines from Sale Order"""
        stock_picking_model = self.env['stock.picking']
        stock_move_model = self.env['stock.move']

        for order in self:
            # FIXED: No trailing comma
            location_src = order.location_customer_dest_id
            location_dest = self.env.ref('stock.stock_location_customers')

            if not location_src:
                raise UserError("Please select Warehouse Location before delivery.")

            picking_type = self.env.ref('stock.picking_type_out')  # Delivery

            # Create picking
            picking = stock_picking_model.create({
                'partner_id': order.partner_id.id,
                'picking_type_id': picking_type.id,
                'origin': order.name,
                'location_id': location_src.id,  # From Warehouse
                'location_dest_id': location_dest.id  # To Customer
            })

            # Create stock moves
            for line in order.order_line:
                line.delivered_qty=line.product_uom_qty
                line.product_state = 'Delivery done'
                if not line.product_id or line.product_id.type not in ['product', 'consu']:
                    continue  # skip services

                stock_move_model.create({
                    'picking_id': picking.id,
                    'name': line.name,
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.product_uom_qty,
                    'quantity_done': line.product_uom_qty,
                    'product_uom': line.product_uom.id,
                    'location_id': location_src.id,
                    'location_dest_id': location_dest.id,
                })

            # Confirm picking
            picking.action_confirm()
            picking.action_assign()

            # Set done qty
            for move in picking.move_ids_without_package:
                move.quantity_done = move.product_uom_qty

            # Validate (skip backorder wizard)
            picking.with_context(skip_backorder=True).button_validate()

        return True



    def action_approve_fast_delivery(self):
        """Approve fast delivery orders by resetting the boolean."""
        for order in self:
            order.write({
                'is_approved': False,
                'is_fast_delivery_approved': True  # Mark as approved
            })
        # for order in self:
        #     print(order)
        #     order.is_approved = False
        #     print(order.is_approved,"is" )
        #     order.message_post(body="Fast delivery approved.")

    collection_count = fields.Integer(
        string="Delivery",
        compute="_compute_collection_count"
    )

    def _compute_collection_count(self):
        for order in self:
            order.collection_count = self.env['collection.details'].search_count([
                ('origin', '=', order.name),
                ('is_final_delivery', '=', True)
            ])

    def action_view_collections(self):
        self.ensure_one()
        return {
            'name': "Delivery Collections",
            'type': 'ir.actions.act_window',
            'res_model': 'collection.details',
            'view_mode': 'tree',
            'domain': [('origin', '=', self.name),('is_final_delivery','=',True)],
            'context': {'default_origin': self.name},
            'target': 'current',
        }

    def schedule_delivery(self):
        if self.delivery_need_or_not == 'delivery_need':
            if self.invoice_count == 0:
                for line in self.order_line:
                    if line.product_id:
                        if line.product_id.invoice_policy == 'order':
                            line.qty_to_invoice = line.product_uom_qty - line.qty_invoiced
                        elif line.product_id.invoice_policy == 'delivery':
                            line.qty_to_invoice = line.product_uom_qty - line.qty_invoiced

            """Open the schedule delivery wizard instead of direct delivery"""
            wizard_lines = []
            for order in self:
                product_lines = order.order_line.filtered(lambda l: l.product_id)
                for line in product_lines:
                    # Skip service-type products
                    if line.product_id.type == 'service':
                        continue

                    if line.product_state != 'Delivery done':
                        wizard_lines.append((0, 0, {
                            'product_id': line.product_id.id,
                            'demand_quantity': line.product_uom_qty - line.delivered_qty,
                            'required_qty': line.product_uom_qty,
                            'box_count': line.box_count,
                            'product_state': line.product_state,
                            'delivered_quantity': line.delivered_qty,
                            'image_128': line.image_128,
                        }))

                wizard = self.env['schedule.delivery.wizard'].create({
                    'sale_order_id': self.id,
                    'delivery_agent_id': self.collection_agent.id,
                    'delivery_location': self.delivery_location,
                    'delivery_date': self.delivery_date,
                    'attachment_url': self.oversized_attachment_url,
                    'attachment_ids': [(6, 0, self.attachment_ids.ids)],
                    'product_line_ids': wizard_lines,
                    'location_dest_id': self.location_dest_id.id,
                })

                return {
                    'type': 'ir.actions.act_window',
                    'res_model': 'schedule.delivery.wizard',
                    'view_mode': 'form',
                    'res_id': wizard.id,
                    'target': 'new',
                    'view_id': self.env.ref('dgz_nazme.view_schedule_delivery_wizard_form').id,
                }

    def direct_delivery(self):
        if self.invoice_count == 0:
            for line in self.order_line:
                if line.product_id:
                    if line.product_id.invoice_policy == 'order':
                        line.qty_to_invoice = line.product_uom_qty - line.qty_invoiced
                    elif line.product_id.invoice_policy == 'delivery':
                        line.qty_to_invoice = line.product_uom_qty - line.qty_invoiced

        """Open the schedule delivery wizard instead of direct delivery"""
        wizard_lines = []
        for order in self:
            product_lines = order.order_line.filtered(lambda l: l.product_id)
            for line in product_lines:
                # Skip service-type products
                if line.product_id.type == 'service':
                    continue
                if line.product_state == 'Delivery done':
                    continue

                wizard_lines.append((0, 0, {
                    'product_id': line.product_id.id,
                    'demand_quantity': line.product_uom_qty - line.delivered_qty,
                    'required_qty': line.product_uom_qty,
                    'box_count': line.box_count,
                    'product_state': line.product_state,
                    'delivered_quantity': line.delivered_qty,
                    'image_128': line.image_128,
                }))

            wizard = self.env['schedule.delivery.wizard'].create({
                'sale_order_id': self.id,
                # 'delivery_agent_id': self.collection_agent.id,
                'delivery_agent_id': self.collection_agent_dit.id,
                'delivery_location': self.delivery_location,
                'delivery_date': self.delivery_date,
                'location_dest_id': self.location_dir_dest_id.id,
                'attachment_ids': [(6, 0, self.attachment_ids.ids)],
                'attachment_url': self.oversized_attachment_url,
                'product_line_ids': wizard_lines
            })

            return {
                'type': 'ir.actions.act_window',
                'res_model': 'schedule.delivery.wizard',
                'view_mode': 'form',
                'res_id': wizard.id,
                'target': 'new',
                'view_id': self.env.ref('dgz_nazme.view_schedule_delivery_wizard_form').id,
            }

    def print_delivery_note(self):
        self.ensure_one()
        wizard_lines = []

        for line in self.order_line.filtered(lambda l: l.product_id and l.product_id.type != 'service'):
            wizard_lines.append((0, 0, {
                'product_id': line.product_id.id,
                'required_qty': line.product_uom_qty,
                'box_count': line.box_count,
                'product_status': line.product_state,
                'image_128': line.image_128,
            }))

        sale_name = self.name
        numeric_part = ''.join(ch for ch in sale_name if ch.isdigit())
        delivery_ref = f"DN{numeric_part}"

        wizard = self.env['delivery.wizard'].create({
            'product_line_ids': wizard_lines,
            'sale_order_no': self.name,
            'customer_name': self.partner_id.id,
            'delivery_address': self.partner_shipping_id.id,
            'shipping_date': self.delivery_date,
            'signature_delivery': self.signature_sale,
            'name': delivery_ref,
        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'delivery.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
            'view_id': self.env.ref('dgz_nazme.view_delivery_wizard_form').id,
        }

    def action_print_delivery_note(self):
        picking_ids = self.env['stock.picking'].search([
            ('origin', '=', self.name),
            ('picking_type_id.code', '=', 'outgoing'),
            ('from_sale_order', '=', True),
        ])
        print(picking_ids, 'picking_ids')

        if not picking_ids:
            raise UserError("No related Delivery Orders found.")

        return self.env.ref('stock.action_report_delivery').report_action(picking_ids)

    def action_show_order_lines(self):
        pass
        # self.ensure_one()
        # order_lines = [{
        #     'product': line.product_id.display_name,
        #     'quantity': line.product_uom_qty,
        #     'price_unit': line.price_unit,
        #     'subtotal': line.price_subtotal,
        #     'product_state': getattr(line, 'product_state', 'N/A'),
        #     'order_id': self.id,  # Ensure this matches data-res-id in UI
        # } for line in self.order_line]
        #
        # return {
        #     'type': 'ir.actions.client',
        #     'tag': 'show_order_lines_js',
        #     'params': {
        #         'order_id': self.id,
        #         'order_lines': order_lines,
        #     }
        # }

    def get_order_lines(self, sale_order_ids):
        orders = self.browse(sale_order_ids)
        lines_data = []
        for order in orders:
            for line in order.order_line:
                lines_data.append({
                    "product_id": (line.product_id.id, line.product_id.name),
                    "product_uom_qty": line.product_uom_qty,
                    "product_uom": (line.product_uom.id, line.product_uom.name),
                })
        return lines_data

    @api.depends('invoice_ids.amount_total', 'invoice_ids.amount_residual')
    def _compute_payment_status(self):
        for order in self:
            total_amount = 0
            amount_residual = 0
            # Iterate through related invoices to get the total amount and residual amount
            for invoice in order.invoice_ids:
                total_amount += invoice.amount_total
                amount_residual += invoice.amount_residual
            paid_amount = total_amount - amount_residual
            # Determine payment status based on total amount and amount residual
            if total_amount == 0:
                order.payment_status = "No Invoices"
                order.payed_amount = 0.0
            elif amount_residual == 0:
                order.payment_status = "Paid"
                order.payed_amount = paid_amount
            elif amount_residual < total_amount:
                order.payment_status = "Partially Paid"
                order.payed_amount = paid_amount
            else:
                order.payment_status = "Not Paid"
                order.payed_amount = 0.0

    @api.onchange('operation_approval')
    def _onchange_operation_approval(self):
        if self.operation_approval == 'approved':
            if self.invoice_count == 0:
                for line in self.order_line:
                    if line.product_id:
                        if line.product_id.invoice_policy == 'order':
                            line.qty_to_invoice = line.product_uom_qty - line.qty_invoiced
                        elif line.product_id.invoice_policy == 'delivery':
                            line.qty_to_invoice = line.product_uom_qty - line.qty_invoiced

            self.state = 'operation_approved'

    def _compute_user_groups(self):
        """Compute user group-related fields based on user groups and state."""
        user = self.env.user
        for record in self:
            # Check if the user is an administrator
            is_admin = user.has_group("base.group_system")
            # Check if the user is an accountant
            is_accountant = user.has_group("account.group_account_manager")
            # Check if the user is a salesman
            is_salesman = user.has_group("sales_team.group_sale_salesman")
            is_operation = user.has_group("dgz_nazme.group_operation_manager")
            # is_salesman = user.has_group("sales_team.group_sale_salesman") and not (
            #         user.has_group("sales_team.group_sale_manager") or
            #         user.has_group("sales_team.group_sale_salesman_all_leads")
            # )

            # Set is_salesman to True if the user is an administrator or a salesman
            record.is_salesman = (is_admin or is_salesman) and not (is_operation and not is_admin)

            # Determine is_readonly based on state and admin status
            if record.state in ['sale_ex_approved', 'sale', 'operation_approved', 'delivery_completed',
                                'after_qc_completed'] and not is_admin:
                if record.accountant_approval_status == 'rejected' or record.operation_approval == 'rejected':
                    record.is_readonly = False
                else:
                    record.is_readonly = True
            elif record.state == 'saleconfirm':
                if is_admin or is_salesman == True:
                    record.is_readonly = False
                else:
                    record.is_readonly = True

            else:
                record.is_readonly = False
            # Set is_accounting_admin to False if state is 'sale'
            if record.state == 'sale':
                record.is_accounting_admin = False
            else:
                record.is_accounting_admin = is_accountant
                # ✅ is_operation_manager is True ONLY if user is operation manager and NOT in any other group
            if is_operation and not (is_admin or is_accountant):
                record.is_operation_manager = True
            else:
                record.is_operation_manager = False
                # Check if the user is an operation manager
            if is_operation:
                record.operation = True
            else:
                record.operation = False

    # def _compute_user_groups(self):
    #     """Compute user group-related fields based on user groups and state."""
    #     user = self.env.user
    #     for record in self:
    #         # Check if the user is an administrator
    #         is_admin = user.has_group("base.group_system")
    #         # Check if the user is an accountant
    #         is_accountant = user.has_group("account.group_account_manager")
    #         # Check if the user is a salesman
    #         is_salesman = user.has_group("sales_team.group_sale_salesman") and not (
    #                 user.has_group("sales_team.group_sale_manager") or
    #                 user.has_group("sales_team.group_sale_salesman_all_leads")
    #         )
    #         # Set is_salesman to True if the user is an administrator or a salesman
    #         record.is_salesman = is_admin or is_salesman
    #
    #         # Determine is_readonly based on state and admin status
    #         if record.state in ['sale_ex_approved', 'sale', 'operation_approved', 'delivery_schedule',
    #                             'after_qc_completed'] and not is_admin:
    #             if record.accountant_approval_status == 'rejected' or record.operation_approval == 'rejected':
    #                 record.is_readonly = False
    #             else:
    #                 record.is_readonly = True
    #         elif record.state == 'saleconfirm':
    #             if is_admin or is_salesman == True:
    #              record.is_readonly = False
    #             else:
    #                 record.is_readonly = True
    #
    #         # Set is_accounting_admin to False if state is 'sale'
    #         if record.state == 'sale':
    #             record.is_accounting_admin = False
    #         else:
    #             record.is_accounting_admin = is_accountant
    #
    #         # Check if the user is an operation manager
    #         record.is_operation_manager = user.has_group("dgz_nazme.group_operation_manager")

    def _compute_is_editable(self):
        """Allow edit only for Admin and Accountant when state is 'sale_ex_approved', 'sale', or 'done'"""
        for record in self:
            user = self.env.user
            if record.state in ["sale_ex_approved", "sale", "done"]:
                record.is_editable = user.has_group("account.group_account_manager") or user.has_group(
                    "base.group_system")
            else:
                record.is_editable = False  # Editable for everyone in other states

    def send_to_accountant(self):
        self.write({'state': 'sale_ex_approved'})

    def create_art_attachment(self):
        for record in self:
            # Ensure there are attachments and a customer is set
            if record.attachment_ids and record.partner_id:
                for attachment in record.attachment_ids:
                    self.env['art.attach.partner'].create({
                        'partner_id': record.partner_id.id,
                        'name': f"Art Attachment for {record.partner_id.name}",
                        'attachment_ids': [(6, 0, [attachment.id])]  # ✅ Create a separate record per attachment
                    })

    @api.model
    def create(self, vals):
        if 'order_line' in vals:
            for line in vals.get('order_line'):
                product_id = line[2].get('product_id')
                if product_id:
                    product = self.env['product.product'].browse(product_id)

                    # ❗ Skip validation if the product is a service
                    if product.type == 'service':
                        continue

                    # ❗ Validate only non-service products
                    if not product.default_code:
                        raise ValidationError("The selected product does not have a SKU!")

        if not vals.get('opportunity_id'):
            if not vals.get('state'):

                partner_id = vals.get('partner_id')

                partner_name = ""
                if partner_id:
                    partner = self.env['res.partner'].browse(partner_id)
                    partner_name = partner.name

                data = self.env['crm.lead'].sudo().create({
                    'partner_id': partner_id,
                    'type': 'opportunity',
                    'name': partner_name or 'New Opportunity'
                })
                vals['opportunity_id'] = data.id

        order = super(SalesInvoices, self).create(vals)
        order._update_approval_status()
        return order

    def write(self, values):
        user = self.env.user
        if not values:
            return super(SalesInvoices, self).write(values)
        restricted_states = ['draft', 'quotation', 'saleconfirm', 'sale_ex_approved']

        for record in self:
            current_state = record.state  # The current state before the update
            new_state = values.get('state', current_state)  # The state after update
            protected_fields = [
                'partner_id',
                'order_line',
                'date_order',
                'delivery_date',
                'delivery_location',
                'payment_term_id',
                'pricelist_id',
                'order_concern_person',
                'order_email_id',
                'finance_concern_person',
                'email_id',
                'phone_number',
                'attachment_need_or_not',
                'attachments_ids',
                'oversized_attachment_url'
                'customer_phone',
                'partner_invoice_id',
                'partner_shipping_id',
                'vat_no',
                'note',
                'order_concern_address',
                'order_phone_number',
                'is_commission',
                'accountant_approval_status'
            ]

            for record in self:
                # Check if the user is an operation manager and the record is in a restricted state
                if record.state in restricted_states and record.is_operation_manager:
                    # --- MODIFIED: Check if any of the changed fields are protected ---
                    if any(field in values for field in protected_fields):
                        # Provide a more helpful error message
                        raise ValidationError(_(
                            "As an Operation Manager, you cannot modify record at this stage. Contact the administrator"
                        ))

            attachment_value = values.get('attachment_need_or_not', record.attachment_need_or_not)
            delivery_date_value = values.get('delivery_date', record.delivery_date)
            delivery_location_value = values.get('delivery_location', record.delivery_location)

        # Reset is_fast_delivery_approved if delivery_date is changed
        if 'delivery_date' in values:
            values['is_fast_delivery_approved'] = False

        update_status = any(field in values for field in ['date_order', 'delivery_date'])
        if values.get('operation_approval') == 'approved':
            values['state'] = 'operation_approved'
        res = super(SalesInvoices, self).write(values)

        # Call only if needed and fast delivery is not approved
        if update_status and not self.is_fast_delivery_approved:
            self._update_approval_status()
        if 'attachment_ids' in values:
            self.create_art_attachment()  # Ensure this doesn't write to self

        if 'order_line' in values:
            for line in values['order_line']:
                if isinstance(line, (list, tuple)) and len(line) > 2 and isinstance(line[2], dict):
                    line_data = line[2]
                    product_id = line_data.get('product_id')

                    if product_id:
                        product = self.env['product.product'].browse(product_id)
                        if not product.default_code:
                            raise ValidationError(_("Product SKU is required!"))

        return res

    # @api.onchange('partner_id')
    # def _onchange_partner_id(self):
    #     if self.partner_id:
    #         self.vat_no = self.partner_id.vat
    #         # Get all related art.attach.partner records for the selected customer
    #         art_attachments = self.env['art.attach.partner'].search([('partner_id', '=', self.partner_id.id)])
    #
    #         if art_attachments:
    #             # ✅ Assign Many2many values correctly to the sale order field `artattachment_ids`
    #             self.attachment_ids = [(6, 0, art_attachments.attachment_ids.ids)]
    #
    #             # ✅ Correctly update One2many field in partner
    #             self.partner_id.write({'attachments_ids': [(6, 0, art_attachments.ids)]})
    #         else:
    #             # ✅ Clear the Many2many field if no attachments found
    #             self.attachment_ids = [(5,)]

    @api.depends_context('uid')
    def _compute_is_user_in_group(self):
        group = self.env.ref('dgz_nazme.group_operation_manager')  # Replace with your group XML ID
        for record in self:
            record.is_user_in_group = group in self.env.user.groups_id

    def redirect_to_map(self):
        if self.delivery_location:
            # Construct the Google Maps URL with the delivery location coordinates
            map_url = f"https://www.google.com/maps/search/?api=1&query={self.delivery_location}"
            return {
                'type': 'ir.actions.act_url',
                'url': map_url,
                'target': 'new',
            }
        else:
            print("Delivery location not specified.")

    @api.depends('state')
    def _compute_confirmation_status(self):
        for order in self:
            order.confirmation_status = order.state  # Store the exact current state

    is_sales_order = fields.Boolean(string="Is Sales Order", default=False)

    is_duplicate = fields.Boolean(string="Duplicate Created", default=False)
    converted_message = fields.Char(string="Conversion Note", readonly=True)
    sale_date = fields.Datetime(
        string="sale orderDate",
        readonly=True,
        default=lambda self: fields.Datetime.now(), )
    cancel_reason = fields.Char(string="Reason For Cancel")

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
                'view_id': self.env.ref('dgz_nazme.sale_order_cancel_view_form').id,
                'type': 'ir.actions.act_window',
                'context': ctx,
                'target': 'new'
            }
        else:
            return self._action_cancel()


    def action_sale_confirmed(self):
        for order in self:
            if not order.order_line:
                # Raise a proper user-friendly popup message
                raise ValidationError(_("You cannot confirm a sale order without products."))

            if order.is_sales_order:
                order.write({
                    'state': 'saleconfirm',
                    'is_empty': True,
                })
            else:
                order.write({
                    'state': 'saleconfirm',
                    'is_empty': True,
                    'is_sales_order': True,
                    'sale_date': fields.Datetime.now()
                })
                original_sequence = order.seq
                sale_order_name = order.name
                quote_create_date = order.create_date
                new_order = order.copy({
                    'is_empty': False,
                    'is_sales_order': False,
                    'is_duplicate': True,
                    'name': original_sequence,
                    'sale_date': quote_create_date,
                    'converted_message': _(
                        "This quotation has already been converted into Sale Order %s. Please refer to that order for further processing.") % sale_order_name,
                })
        if self.opportunity_id:
            won_stage = self.env['crm.stage'].search([('name', '=', 'Won')], limit=1)
            if won_stage:
                self.opportunity_id.stage_id = won_stage.id
    def copy(self, default=None):
        self.ensure_one()
        default = dict(default or {})
        datee=fields.Datetime.now()
        print(datee,"datee")


        # If the record being duplicated is already a duplicate
        if self.is_duplicate:
            default.update({
                'is_duplicate': False,  # Reset duplicate flag
                'converted_message': False,  # Remove message
                'is_sales_order': False,  # Normal quotation
                'is_empty': False,
                'sale_date':datee,
            })
        return super(SalesInvoices, self).copy(default)

    @api.model
    def _cron_migrate_create_date_to_custom_field(self):
        orders_to_update = self.search([('sale_date', '=', False)])
        if not orders_to_update:
            return
        print(f"Found {len(orders_to_update)} sale orders to update.")
        for order in orders_to_update:
            date_to_use = order.create_date
            if date_to_use:
                order.write({'sale_date': date_to_use})

    def _has_salesman_access(self):
        return self.env.user.has_group('sales_team.group_sale_salesman')

    def _compute_purchase_order_numbers(self):
        for order in self:
            purchase_orders = self.env['purchase.order'].sudo().search([('origin', '=', order.name)])
            # order.purchase_order_numbers = ', '.join(purchase_orders.mapped('name')) if purchase_orders else ''
            # order.purchase_intention = ', '.join(purchase_orders.mapped('state')) if purchase_orders else ''
            # Fetch purchase orders, collection details, and QC orders related to the order

    # @api.depends('picking_ids.state')
    # def _compute_delivery_status(self):
    #     for order in self:
    #         # Get the state of the related pickings
    #         pickings = order.picking_ids.filtered(
    #             lambda p: p.state in ['draft', 'waiting', 'confirmed', 'assigned', 'done', 'cancel'])
    #         if pickings:
    #             if pickings[0].state == 'done':
    #                 order.delivery_status = 'done'  # Show status of the first relevant picking
    #         else:
    #             order.delivery_status = 'draft'  # Default if no pickings

    @api.depends('picking_ids.scheduled_date', 'picking_ids.state')
    def _compute_delivery_schedule_date(self):
        for order in self:
            # Filter pickings in the 'done' state
            deliveries = order.picking_ids.filtered(lambda p: p.state == 'done')
            if deliveries:
                # Get the latest scheduled date
                order.delivery_schedule_date = max(deliveries.mapped('scheduled_date'))
                # Concatenate all names of 'done' deliveries
                order.delivery_ref = ', '.join(deliveries.mapped('name'))
            else:
                order.delivery_schedule_date = False
                order.delivery_ref = False

    @api.depends('picking_ids.products_availability')
    def _compute_product_status(self):
        for order in self:
            # Filter out canceled pickings and get related deliveries
            deliveries = order.picking_ids.filtered(lambda p: p.state not in ['cancel'])

            if deliveries:
                availability_statuses = deliveries.mapped('products_availability')

                # Set product_status based on aggregated availability status
                if all(status == 'Available' for status in availability_statuses):
                    order.product_status = 'Available'
                elif any(status == 'Available' for status in availability_statuses):
                    order.product_status = 'Partially Available'
                else:
                    order.product_status = 'Not Available'
            else:
                # order.delivery_schedule_date = False
                order.product_status = 'No Delivery Scheduled'

    @api.depends('date_order', 'expected_delivery')
    def _compute_days_between(self):
        for order in self:
            if order.date_order and order.expected_delivery:
                # Calculate the difference in days
                date_order = fields.Date.from_string(order.date_order)
                expected_delivery = fields.Date.from_string(order.expected_delivery)
                days_diff = (expected_delivery - date_order).days
                # Set days_between to 0 if the difference is negative
                order.days_between = max(0, days_diff)
            else:
                order.days_between = 0

    @api.depends('invoice_ids.amount_total', 'invoice_ids.amount_residual')
    def _compute_payment_status(self):
        for order in self:
            total_amount = 0
            amount_residual = 0

            # Iterate through related invoices to get the total amount and residual amount
            for invoice in order.invoice_ids:
                total_amount += invoice.amount_total
                amount_residual += invoice.amount_residual

            # Determine payment status based on total amount and amount residual
            if total_amount == 0:
                order.payment_status = "No Invoices"
            elif amount_residual == 0:
                order.payment_status = "Paid"
            elif amount_residual < total_amount:
                order.payment_status = "Partially Paid"
            else:
                order.payment_status = "Not Paid"

    def _compute_extra_prices(self):
        for rec in self:
            # Search for expenses linked to the current Sale Order
            expenses = self.env['hr.expense'].search([
                ('origin', '=', rec.name),
                ('state', 'in', ['draft', 'reported', 'approved', 'done'])
            ])
            # Sum up the total amounts for the matched expenses
            rec.extra_expenses_amount = sum(expenses.mapped('total_amount_company'))
            rec.expenses_count = len(expenses)

    # def _compute_invoice_amount(self):
    #     for rec in self:
    #         invoice_rec = self.env['account.move'].search([
    #             ('source_ref', '=', rec.name),
    #             ('payment_state', 'in', ['paid', 'partial', 'in_payment'])
    #         ])
    #         rec.invoice_amount = sum(invoice_rec.mapped(lambda inv: inv.amount_total - inv.amount_residual))

    def _compute_invoice_amount(self):
        for rec in self:
            invoices = self.env['account.move'].search([
                ('source_ref', '=', rec.name),
                ('state', 'in', ['draft', 'posted'])
            ])
            rec.invoice_amount = sum(invoices.mapped('amount_total'))

    def _compute_purchase_total(self):
        for rec in self:
            purchases = self.env['purchase.order'].search([
                ('origin', '=', rec.name),
                ('state', 'not in', ['cancel'])
            ])
            rec.purchase_total = sum(purchases.mapped('amount_total'))

    @api.depends('invoice_amount', 'purchase_total', 'extra_expenses_amount')
    def _compute_net_profit(self):
        for record in self:
            record.net_profit = record.invoice_amount - (record.purchase_total + record.extra_expenses_amount)

    def _compute_record_count_purchase_order(self):
        for record in self:
            purchase_orders = self.env['purchase.order'].sudo().search([
                ('origin', '=', record.name)
            ])
            record.record_count_purchase = len(purchase_orders)

    def view_purchase_order(self):
        purchase_order = self.env['purchase.order'].search([('origin', '=', self.name)])
        if self.record_count_purchase == 1:
            return {
                'name': 'Purchase Order',
                'type': 'ir.actions.act_window',
                'res_model': 'purchase.order',
                'view_mode': 'form',
                'res_id': purchase_order.id,
            }
        elif self.record_count_purchase > 1:
            return {
                'name': 'Purchase Order',
                'type': 'ir.actions.act_window',
                'res_model': 'purchase.order',
                'view_mode': 'tree,form',
                'domain': [('id', 'in', purchase_order.ids)],
            }
        else:
            print("No purchase orders found.")

    def view_extra_expenses(self):
        expenses = self.env['hr.expense'].search([
            ('origin', '=', self.name),
            ('state', 'in', ['draft', 'reported', 'approved', 'done'])
        ])
        if self.expenses_count == 1:
            return {
                'name': 'Extra Expense',
                'type': 'ir.actions.act_window',
                'res_model': 'hr.expense',
                'view_mode': 'form',
                'res_id': expenses.id,
            }
        elif self.expenses_count > 1:
            return {
                'name': 'Extra Expenses',
                'type': 'ir.actions.act_window',
                'res_model': 'hr.expense',
                'view_mode': 'tree,form',
                'domain': [('id', 'in', expenses.ids)],
            }
        else:
            print("No purchase orders found.")

    rfq_created = fields.Boolean(string="RFQ Created", compute="_compute_rfq_created", store=False)

    def _compute_rfq_created(self):
        for record in self:
            all_products = []
            for line in record.order_line:
                if line.product_template_id.is_bundle:
                    all_products.extend(line.product_template_id.bundle_line_ids.mapped('product_id'))
                else:
                    all_products.append(line.product_id)
            rfq_products = self.env['purchase.order.line'].search([
                ('order_id.origin', '=', record.name),
                ('product_id', 'in', [p.id for p in all_products])
            ]).mapped('product_id.id')
            record.rfq_created = all(p.id in rfq_products for p in all_products)

    def create_rfq(self):
        self.ensure_one()
        required_products = []
        for order in self:
            product_lines = order.order_line.filtered(lambda l: l.product_id)
            for line in product_lines:
                # Skip if product is a service
                if line.product_id.type == 'service':
                    continue
                if line.product_state == 'Delivery done':
                    continue

                if line.product_template_id.is_bundle:
                    for bundle_line in line.product_template_id.bundle_line_ids:
                        # Skip service products inside bundles too
                        if bundle_line.product_id.type == 'service':
                            continue
                        product = bundle_line.product_id
                        required_products.append((0, 0, {
                            'product_id': product.id,
                            'available_quantity': product.qty_available,
                            'needed_quantity': bundle_line.quantity,
                            'selling_price': line.price_unit,
                            'source_document': self.name,
                            'image_128': bundle_line.image_128,
                        }))

                else:
                    product = line.product_id
                    required_products.append((0, 0, {
                        'product_id': product.id,
                        'available_quantity': product.qty_available,
                        'needed_quantity': line.product_uom_qty,
                        'image_128': line.image_128,
                        'source_document': self.name,
                        'selling_price': line.price_unit,

                    }))

            # Always create RFQ
            wizard = self.env['create.rfq.wizard'].create({
                'required_product_ids': required_products,
                'delivery_date': self.delivery_date,
                'art_attachment_ids': [(6, 0, self.attachment_ids.ids)],
                'art_link': self.oversized_attachment_url,
                'partner_id': self.partner_id.id,
            })
            return {
                'type': 'ir.actions.act_window',
                'name': 'Create RFQ',
                'res_model': 'create.rfq.wizard',
                'res_id': wizard.id,
                'view_mode': 'form',
                'target': 'new',
            }

    def extra_expenses(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Add Expenses',
            'res_model': 'sale.expenses',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_ref': self.id,
            },
        }

    def advance_payment(self):
        print(self.pricelist_id.currency_id.id, "currency")
        if not self.partner_id:
            raise UserError("Please set a customer for the sale order before proceeding.")
        return {
            'type': 'ir.actions.act_window',
            'name': 'Advance Payment',
            'res_model': 'invoice.advance.payment',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_partner_id': self.partner_id.id,
                'default_invoice_currency_id': self.pricelist_id.currency_id.id,
                'default_sale_ref': self.name,
            },
        }

    @api.model
    def get_done_sale_orders(self):
        """
        Returns a list of sale orders in 'approved' state for the current user,
        with specific fields in a custom dictionary format.
        """
        user = self.env.user
        # Search for orders with the specified domain
        orders = self.search([('accountant_approval_status', '=', 'approved'), ('user_id', '=', user.id)])

        # Construct a custom dictionary with the desired fields
        result = []
        for order in orders:
            result.append({
                'id': order.id,
                'name': order.name,
                'partner_id': order.partner_id.name,  # Fetch the partner's name
                'date_order': order.date_order,  # Add more fields as needed
                'amount_total': order.amount_total,
                # Add any other fields you want to include
            })

        return result

    def _compute_record_count(self):
        payments = self.env['account.payment'].search([('sale_ref', '=', self.name)])
        self.record_count = len(payments)
        self.advance_amount = sum(payments.mapped('amount'))

    def advance_payment_view(self):
        payment_method = self.env['account.payment'].search([('sale_ref', '=', self.name)])
        number_of_payments = len(payment_method)

        if number_of_payments == 1:
            return {
                'name': 'Advance Payment',
                'type': 'ir.actions.act_window',
                'res_model': 'account.payment',
                'view_mode': 'form',
                'res_id': payment_method.id,
            }
        elif number_of_payments > 1:
            return {
                'name': 'Advance Payment',
                'type': 'ir.actions.act_window',
                'res_model': 'account.payment',
                'view_mode': 'tree,form',
                'domain': [('id', 'in', payment_method.ids)],
            }
        else:
            print("No Advance Payment Method found.")

    show_schedule_delivery = fields.Boolean(
        string="Show Schedule Delivery",
        compute="_compute_show_schedule_delivery",
        store=False
    )

    @api.depends('order_line.product_state', 'order_line.product_id')
    def _compute_show_schedule_delivery(self):
        for order in self:
            # Filter only non-service products
            product_lines = order.order_line.filtered(
                lambda l: l.product_id and l.product_id.type != 'service'
            )

            # Determine whether to show schedule delivery button
            order.show_schedule_delivery = any(
                line.product_state in ['After QC Completed', 'Partial delivery','In Operation']
                for line in product_lines
            )

            # Determine delivery status
            if not product_lines:
                order.delivery_status_product = 'Delivery Pending'
            else:
                is_all_done = all(
                    line.product_state == 'Delivery done'
                    for line in product_lines
                )
                order.delivery_status_product = 'Delivery Done' if is_all_done else 'Delivery Pending'

                # Update order state when all deliveries done
                if is_all_done and not order.is_order_complete:
                    order.state = 'delivery_completed'
                else:
                    order.state = order.state

    @api.onchange('show_schedule_delivery')
    def _onchange_show_schedule_delivery(self):
        """Set delivery_need_or_not based on show_schedule_delivery"""
        for order in self:
            if not order.show_schedule_delivery:
                order.delivery_need_or_not = 'no_need_delivery'

    def order_complete(self):
        for record in self:
            custom_model = self.env['sale.order.custom']
            custom_rec = custom_model.search([
                ('sale_order_number', '=', record.name)
            ], limit=1)
            if custom_rec:
                custom_rec.write({
                    'pre_production_video': record.preproduction_video,
                    'final_art_attachment': record.final_art_attachment_ids,
                })
            else:
                custom_model.create({
                    'sale_order_number': record.name,
                    'pre_production_video': record.preproduction_video,
                    'final_art_attachment': record.final_art_attachment_ids,
                })

        self.is_order_complete = True
        self.write({'state': 'complete'})


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    @api.model
    def create(self, vals):
        # Create the purchase order record
        purchase_order = super(PurchaseOrder, self).create(vals)

        # Check if the 'origin' field contains a sale order name
        origin = vals.get('origin', '')
        if origin:
            # Find the corresponding sale order based on the name in 'origin'
            sale_order = self.env['sale.order'].search([('name', '=', origin.split(' - ')[-1])], limit=1)
            if sale_order:
                # Update the purchase_order_numbers field in the sale order
                if sale_order.purchase_order_numbers:
                    sale_order.purchase_order_numbers += f", {purchase_order.name}"
                else:
                    sale_order.purchase_order_numbers = purchase_order.name

        return purchase_order


class SaleAdvancePaymentInvInherit(models.TransientModel):
    _inherit = 'sale.advance.payment.inv'
    _description = "Sales Advance Payment Invoice"

    def _get_dynamic_selection_options(self):
        # Replace with your logic to determine which option to show
        return [('delivered', "Regular invoice")]

    advance_payment_method = fields.Selection(selection='_get_dynamic_selection_options', string='Regular Payment')


class saleorderlineinherit(models.Model):
    _inherit = "sale.order.line"


    customer_boolean = fields.Boolean(string="Customer boolean", defualt=False)


    sample_delivery_methode = fields.Selection([('physical', 'Physical'), ('video', 'Video')],
                                               string="Sample Delivery Date")
    sample_delivery = fields.Date(string="Sample Delivery")
    purchase_vendor_id = fields.Many2one(
        'res.partner',
        string='Purchase Vendor',
        domain="[('supplier_rank', '>', 0)]"
    )
    production_vendor_id = fields.Many2one(
        'res.partner',
        string='Production Vendor',
        domain="[('supplier_rank', '>', 0)]"
    )
    new_state = fields.Char(string="Product State")
    product_state = fields.Char(string="Product Status", compute='_compute_purchase_order_number')
    hide_prices = fields.Boolean(compute="_compute_hide_prices")
    box_count = fields.Float(string="Box")
    delivered_qty = fields.Float('Delivered quantity')

    @api.depends('product_id', 'product_uom', 'product_uom_qty')
    def _compute_price_unit(self):
        for line in self:
            if line.qty_invoiced > 0 or (line.product_id.expense_policy == 'cost' and line.is_expense):
                continue

            if not line.product_uom or not line.product_id:
                line.price_unit = 0.0
                continue

            # Compute default sale price
            line = line.with_company(line.company_id)
            price = line._get_display_price()
            default_price = line.product_id._get_tax_included_unit_price_from_price(
                price,
                line.currency_id or line.order_id.currency_id,
                product_taxes=line.product_id.taxes_id.filtered(
                    lambda tax: tax.company_id == line.env.company
                ),
                fiscal_position=line.order_id.fiscal_position_id,
            )

            # 🧠 Logic:
            # - If product changed → always reset to default price
            # - Else, only reset if price_unit was same as default before (not manually changed)
            if not line._origin or line.product_id != line._origin.product_id:
                line.price_unit = default_price
            elif not line.price_unit or abs(line.price_unit - default_price) < 0.0001:
                line.price_unit = default_price
            # else: keep manually changed price

    # @api.onchange('product_id')
    # def _onchange_product_id_warning(self):
    #     res = super(saleorderlineinherit, self)._onchange_product_id_warning()
    #
    #     if self.product_id:
    #         product = self.product_id
    #
    #         name = product.name or ''
    #         if product.default_code:
    #             name = f"{name} [{product.default_code}]"
    #         self.name = name
    #     return res

    def _get_5_percent_tax(self):
        return self.env['account.tax'].search([('amount', '=', 5), ('type_tax_use', '=', 'sale')], limit=1)

    @api.model
    def create(self, vals):
        # if "price_unit" in vals and vals.get("order_id"):
        #     order = self.env['sale.order'].browse(vals["order_id"])
        #     if order and not order.is_accounting_admin:
        #         # Get default price from product
        #         product = self.env['product.product'].browse(vals.get("product_id"))
        #         default_price = product.lst_price if product else vals["price_unit"]
        #
        #         if vals["price_unit"] != default_price:
        #             raise AccessError(_("Only Admin or Accountant can change Unit Price."))

        # your existing logic
        tax_5 = self._get_5_percent_tax()
        if tax_5:
            vals['tax_id'] = [(6, 0, tax_5.ids)]
        if 'product_uom_qty' in vals:
            vals['qty_to_invoice'] = vals['product_uom_qty']

        return super().create(vals)

    def write(self, vals):
        # if "price_unit" in vals:
        #     for line in self:
        #         if not line.order_id.is_accounting_admin:
        #             raise AccessError(
        #                 _("Only Admin or Accountant can change Unit Price."))
        tax_5 = self._get_5_percent_tax()
        if tax_5 and 'product_id' in vals:
            vals['tax_id'] = [(6, 0, tax_5.ids)]
        if 'product_uom_qty' in vals:
            for line in self:
                line.qty_to_invoice = vals['product_uom_qty']
        return super().write(vals)

    @api.onchange('product_id')
    def _onchange_product_set_5_percent_tax(self):
        tax_5 = self._get_5_percent_tax()
        if tax_5:
            self.tax_id = [(6, 0, tax_5.ids)]

    @api.depends('order_id.is_operation_manager')
    def _compute_hide_prices(self):
        for line in self:
            line.hide_prices = line.order_id.is_operation_manager

    def default_get(self, fields_list):
        """ Set default 5% VAT when creating new products """
        res = super(saleorderlineinherit, self).default_get(fields_list)
        tax_5_percent = self.env['account.tax'].search([('amount', '=', 5), ('type_tax_use', '=', 'sale')], limit=1)
        if tax_5_percent:
            res['tax_id'] = [(6, 0, tax_5_percent.ids)]
        return res

    @api.onchange('product_uom_qty')
    def _onchange_qty_set_qty_to_invoice(self):
        self.qty_to_invoice = self.product_uom_qty

    @api.depends('qty_invoiced', 'qty_delivered', 'product_uom_qty', 'state')
    def _compute_qty_to_invoice(self):
        """
        Compute the quantity to invoice. If the invoice policy is order, the quantity to invoice is
        calculated from the ordered quantity. Otherwise, the quantity delivered is used.
        """
        for line in self:
            if line.state in ['sale', 'done', 'operation_approved', 'after_qc_completed', 'complete',
                              'delivery_completed'] and not line.display_type:
                if line.product_id.invoice_policy == 'order':
                    line.qty_to_invoice = line.product_uom_qty - line.qty_invoiced
                else:
                    line.qty_to_invoice = line.qty_delivered - line.qty_invoiced
            else:
                line.qty_to_invoice = 0

    @api.depends('state', 'product_uom_qty', 'qty_delivered', 'qty_to_invoice', 'qty_invoiced')
    def _compute_invoice_status(self):
        """
        Compute the invoice status of a SO line. Possible statuses:
        - no: if the SO is not in status 'sale' or 'done', we consider that there is nothing to
          invoice. This is also the default value if the conditions of no other status is met.
        - to invoice: we refer to the quantity to invoice of the line. Refer to method
          `_compute_qty_to_invoice()` for more information on how this quantity is calculated.
        - upselling: this is possible only for a product invoiced on ordered quantities for which
          we delivered more than expected. The could arise if, for example, a project took more
          time than expected but we decided not to invoice the extra cost to the client. This
          occurs only in state 'sale', so that when a SO is set to done, the upselling opportunity
          is removed from the list.
        - invoiced: the quantity invoiced is larger or equal to the quantity ordered.
        """
        precision = self.env['decimal.precision'].precision_get('Product Unit of Measure')
        for line in self:
            if line.state not in ('sale', 'done', 'operation_approved', 'after_qc_completed', 'complete',
                                  'delivery_completed'):
                line.invoice_status = 'no'
            elif line.is_downpayment and line.untaxed_amount_to_invoice == 0:
                line.invoice_status = 'invoiced'
            elif not float_is_zero(line.qty_to_invoice, precision_digits=precision):
                line.invoice_status = 'to invoice'
            elif line.state == 'sale' and line.product_id.invoice_policy == 'order' and \
                    line.product_uom_qty >= 0.0 and \
                    float_compare(line.qty_delivered, line.product_uom_qty, precision_digits=precision) == 1:
                line.invoice_status = 'upselling'
            elif float_compare(line.qty_invoiced, line.product_uom_qty, precision_digits=precision) >= 0:
                line.invoice_status = 'invoiced'
            else:
                line.invoice_status = 'no'

    @api.depends('state', 'product_uom_qty', 'qty_delivered', 'qty_to_invoice', 'qty_invoiced')
    def _compute_invoice_status(self):
        """
        Compute the invoice status of a SO line. Possible statuses:
        - no: if the SO is not in status 'sale' or 'done', we consider that there is nothing to
          invoice. This is also the default value if the conditions of no other status is met.
        - to invoice: we refer to the quantity to invoice of the line. Refer to method
          `_compute_qty_to_invoice()` for more information on how this quantity is calculated.
        - upselling: this is possible only for a product invoiced on ordered quantities for which
          we delivered more than expected. The could arise if, for example, a project took more
          time than expected but we decided not to invoice the extra cost to the client. This
          occurs only in state 'sale', so that when a SO is set to done, the upselling opportunity
          is removed from the list.
        - invoiced: the quantity invoiced is larger or equal to the quantity ordered.
        """
        precision = self.env['decimal.precision'].precision_get('Product Unit of Measure')
        for line in self:
            if line.state not in ('sale', 'done', 'operation_approved', 'after_qc_completed', 'complete',
                                  'delivery_completed'):
                line.invoice_status = 'no'
            elif line.is_downpayment and line.untaxed_amount_to_invoice == 0:
                line.invoice_status = 'invoiced'
            elif not float_is_zero(line.qty_to_invoice, precision_digits=precision):
                line.invoice_status = 'to invoice'
            elif line.state == 'sale' and line.product_id.invoice_policy == 'order' and \
                    line.product_uom_qty >= 0.0 and \
                    float_compare(line.qty_delivered, line.product_uom_qty, precision_digits=precision) == 1:
                line.invoice_status = 'upselling'
            elif float_compare(line.qty_invoiced, line.product_uom_qty, precision_digits=precision) >= 0:
                line.invoice_status = 'invoiced'
            else:
                line.invoice_status = 'no'

    def _compute_purchase_order_number(self):
        for order in self:
            purchase_orders = self.env['purchase.order'].sudo().search([('origin', '=', order.order_id.name)])
            collection_orders = self.env['collection.details'].sudo().search([('origin', '=', order.order_id.name)])
            qc_orders = self.env['stock.picking'].sudo().search([('del_ref', '=', order.order_id.name)])
            art_orders = self.env['art.print'].sudo().search([('del_ref', '=', order.order_id.name)])
            qc_out_orders = self.env['stock.picking'].sudo().search([('origin', '=', order.order_id.name)])
            new_collection = self.env['collection.details'].search(
                [('origin', '=', order.order_id.name),
                 ('is_final_delivery', '=', True)])
            # Iterate over the sale order lines
            for line in self:
                # Find the corresponding purchase order line based on the product
                purchase_order_line = self.env['purchase.order.line'].sudo().search([
                    ('order_id', 'in', purchase_orders.ids),
                    ('product_id', '=', line.product_id.id)
                ], limit=1)
                # Default state
                line.product_state = 'No purchase order'
                if order.order_id.is_direct_delivery:
                    if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                        line.product_state = 'Delivery done'
                    elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                        line.product_state = 'Partial delivery'

                if order.order_id.is_direct_delivery:
                    direct_delivery = self.env['collection.details'].search(
                        [('origin', '=', order.order_id.name),
                         ('is_final_delivery', '=', True)])
                    print(direct_delivery, "final collection")
                    if direct_delivery:
                        direct_delivery_line = self.env['collection.product.line'].sudo().search([
                            ('collection_id', 'in', direct_delivery.ids),
                            ('product_id', '=', line.product_id.id)
                        ], limit=1)
                        print(direct_delivery_line, "final collection line")
                        if direct_delivery_line:
                            # Corrected: Get state from collection.details, NOT collection.product.line
                            parent_direct_production = direct_delivery_line.collection_id
                            if parent_direct_production:
                                if parent_direct_production.state == 'pending':
                                    line.product_state = 'Delivery pending'
                                elif parent_direct_production.state == 'acknowledgement':
                                    line.product_state = 'Delivery acknowledgement'
                                elif parent_direct_production.state == 'picking':
                                    line.product_state = 'Picking From Stock'
                                elif parent_direct_production.state == 'done' and line.delivered_qty != line.product_uom_qty:
                                    line.product_state = 'Partial delivery'
                                elif parent_direct_production.state == 'done' and line.delivered_qty == line.product_uom_qty:
                                    line.product_state = 'Delivery done'
                                elif parent_direct_production.state == 'delivery_done' and line.delivered_qty != line.product_uom_qty:
                                    line.product_state = 'partial delivery'
                                elif parent_direct_production.state == 'delivery_done' and line.delivered_qty == line.product_uom_qty:
                                    line.product_state = 'Delivery done'
                                elif parent_direct_production.state == 'cancel':
                                    line.product_state = 'Delivery cancelled'
                                else:
                                    line.new_state = parent_direct_production.state

                # If a matching purchase order line is found, set the purchase status
                if purchase_order_line:
                    purchase_order = purchase_order_line.order_id
                    line.purchase_vendor_id = purchase_order.partner_id.id
                    if purchase_order.state == 'draft':
                        line.product_state = 'RFQ created'  # Override 'draft' state with 'purchase'
                    elif purchase_order.state == 'purchase':
                        line.product_state = 'Purchase Confirmed'
                    elif purchase_order.state == 'done':
                        line.product_state = 'purchase Locked'
                    elif purchase_order.state == 'delivery':
                        line.product_state = 'In to delivery'
                        new_collection = self.env['collection.details'].search(
                            [('name', '=', order.order_id.name),
                             ('is_final_delivery', '=', True)])
                        if new_collection:
                            collect_production = self.env[
                                'collection.product.line'].sudo().search([
                                ('collection_id', 'in', new_collection.ids),
                                ('product_id', '=', line.product_id.id)
                            ], limit=1)
                            if collect_production:
                                # Corrected: Get state from collection.details, NOT collection.product.line
                                parent_collect_production = collect_production.collection_id
                                if parent_collect_production:
                                    if parent_collect_production.state == 'pending':
                                        line.product_state = 'Delivery pending'
                                    elif parent_collect_production.state == 'acknowledgement':
                                        line.product_state = 'Delivery acknowledgement'
                                    elif parent_collect_production.state == 'picking':
                                        line.product_state = 'Picking From Stock'
                                        print(collect_production, "collect_production")
                                        line.box_count = collect_production.box_count
                                    elif parent_collect_production.state == 'done' and line.delivered_qty != line.product_uom_qty:
                                        line.product_state = 'Partial delivery'
                                        line.box_count = collect_production.box_count

                                    elif parent_collect_production.state == 'done' and line.delivered_qty == line.product_uom_qty:
                                        line.product_state = 'Delivery done'
                                        line.box_count = collect_production.box_count

                                    elif parent_collect_production.state == 'delivery_done' and line.delivered_qty != line.product_uom_qty:
                                        line.product_state = 'Partial delivery'
                                        line.box_count = collect_production.box_count

                                    elif parent_collect_production.state == 'delivery_done' and line.delivered_qty == line.product_uom_qty:
                                        line.product_state = 'Delivery done'
                                        line.box_count = collect_production.box_count

                                    elif parent_collect_production.state == 'cancel':
                                        line.product_state = 'Delivery cancelled'
                                    else:
                                        line.new_state = parent_collect_production.state

                    elif purchase_order.state == 'production':
                        line.product_state = 'In to production'
                        art_order_line = self.env['art.move'].sudo().search([
                            ('art_id', 'in', art_orders.ids),
                            ('product_id', '=', line.product_id.id)
                        ], limit=1)
                        if art_order_line and art_order_line.art_id:
                            print(art_order_line.art_id.state, "line.art_order_line.art_id.state")

                            if art_order_line.art_id.state == 'deliver_to_production':
                                collection_orders_prod = self.env['collection.details'].sudo().search(
                                    [('name', '=', order.order_id.name)])
                                for col_rec in collection_orders_prod:
                                    prod_rec = self.env['art.print'].search([('name', '=', col_rec.origin)])
                                    product_collection = self.env['collection.details'].search([
                                        ('name', '=', order.order_id.name),
                                        ('origin', 'in', prod_rec.mapped('name')), ('is_production_delivery', '=', True)
                                    ])
                                    print(product_collection, "product_collection")

                                    if product_collection:
                                        collection_order_after = self.env['collection.product.line'].sudo().search([
                                            ('collection_id', 'in', product_collection.ids),
                                            ('product_id', '=', line.product_id.id)
                                        ], limit=1)

                                        if collection_order_after:
                                            # Get state from collection.details, NOT collection.product.line
                                            parent_order = collection_order_after.collection_id
                                            if parent_order and parent_order.state == 'pending':
                                                line.product_state = 'production delivery pending'
                                            elif parent_order and parent_order.state == 'acknowledgement':
                                                line.product_state = 'production delivery Acknowledgement'
                                            elif parent_order and parent_order.state == 'delivery_done':
                                                line.product_state = 'production delivery Done'
                                            elif parent_order and parent_order.state == 'cancel':
                                                line.product_state = 'production delivery cancel'

                                            else:
                                                line.product_state = parent_order.state

                            elif art_order_line.art_id.state == 'draft':
                                line.product_state = 'Production Pending'
                            elif art_order_line.art_id.state == 'acknowledgement':
                                line.product_state = 'Production Acknowledgement'
                            elif art_order_line.art_id.state == 'progress':
                                line.product_state = 'Under Production'
                            elif art_order_line.art_id.state == 'done':
                                line.product_state = 'Production Completed'
                            elif art_order_line.art_id.state == 'done':
                                line.product_state = 'Production Completed'
                            elif art_order_line.art_id.state == 'production_collection':
                                collection_orders_prod_cln = self.env['collection.details'].sudo().search(
                                    [('sale_ref', '=', order.order_id.name)])
                                for col_rec in collection_orders_prod_cln:
                                    prod_rec = self.env['art.print'].search([('name', '=', col_rec.origin)])
                                    product_collection = self.env['collection.details'].search([
                                        ('sale_ref', '=', order.order_id.name),
                                        ('origin', 'in', prod_rec.mapped('name')),
                                        ('is_production_delivery', '=', False)
                                    ])
                                    if product_collection:
                                        collection_order_after = self.env['collection.product.line'].sudo().search([
                                            ('collection_id', 'in', product_collection.ids),
                                            ('product_id', '=', line.product_id.id)
                                        ], limit=1)
                                        if collection_order_after:
                                            # Get state from collection.details, NOT collection.product.line
                                            parent_order = collection_order_after.collection_id
                                            if parent_order and parent_order.state == 'pending':
                                                line.product_state = 'production Collection pending'
                                            elif parent_order and parent_order.state == 'acknowledgement':
                                                line.product_state = 'production Collection Acknowledgement'
                                            elif parent_order and parent_order.state == 'done':
                                                line.product_state = 'production Collection Done'
                                            elif parent_order and parent_order.state == 'done':
                                                line.product_state = 'production Collection Done'
                                            elif parent_order and parent_order.state == 'dropped_ware_house':
                                                line.product_state = 'Dropped To WareHouse'
                                            elif parent_order and parent_order.state == 'hand_over':
                                                line.product_state = 'production Collection Handover Qc'
                                            elif parent_order and parent_order.state == 'cancel':
                                                line.product_state = 'production Collection cancel'

                                            else:
                                                line.product_state = parent_order.state
                            elif art_order_line.art_id.state == 'send_to_qc':
                                line.product_state = 'Send To After QC'
                            elif art_order_line.art_id.state == 'operation':
                                line.product_state = 'In Operation'

                                if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                    line.product_state = 'Delivery done'
                                elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                    line.product_state = 'Partial delivery'

                                if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                    line.product_state = 'Delivery done'
                                elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                    line.product_state = 'Partial delivery'

                                final_delivery = self.env['collection.details'].search(
                                    [('origin', '=', order.order_id.name),
                                     ('is_final_delivery', '=', True)])
                                print(final_delivery, "final delivery")
                                for rec in final_delivery:
                                    new_collection = self.env['collection.details'].search(
                                        [('origin', '=', rec.origin),
                                         ('is_final_delivery', '=', True)])
                                    if new_collection:
                                        collect_production = self.env[
                                            'collection.product.line'].sudo().search([
                                            ('collection_id', 'in', new_collection.ids),
                                            ('product_id', '=', line.product_id.id)
                                        ], limit=1)
                                        if collect_production:
                                            print("collection")
                                            # Corrected: Get state from collection.details, NOT collection.product.line
                                            parent_collect_production = collect_production.collection_id
                                            if parent_collect_production:
                                                if parent_collect_production.state == 'pending':
                                                    line.product_state = 'Delivery pending'
                                                elif parent_collect_production.state == 'acknowledgement':
                                                    line.product_state = 'Delivery acknowledgement'
                                                elif parent_collect_production.state == 'picking':
                                                    line.product_state = 'Picking From Stock'
                                                elif parent_collect_production.state == 'done' and line.delivered_qty != line.product_uom_qty:
                                                    line.product_state = 'Partial delivery'
                                                elif parent_collect_production.state == 'done' and line.delivered_qty == line.product_uom_qty:
                                                    line.product_state = 'Delivery done'
                                                elif parent_collect_production.state == 'delivery_done' and line.delivered_qty != line.product_uom_qty:
                                                    line.product_state = 'Partial delivery'
                                                elif parent_collect_production.state == 'delivery_done' and line.delivered_qty == line.product_uom_qty:
                                                    line.product_state = 'Delivery done'
                                                elif parent_collect_production.state == 'cancel':
                                                    line.product_state = 'Delivery cancelled'
                                                else:

                                                    line.new_state = parent_collect_production.state

                            else:
                                line.product_state = art_order_line.art_id.state

                            for rec_art_aft in art_orders:
                                prod_qc_rec = self.env['stock.picking'].search(
                                    [('Art_print_origin', '=', rec_art_aft.name)])
                                if prod_qc_rec:
                                    qc_after_line = self.env['stock.move'].sudo().search([
                                        ('picking_id', 'in', prod_qc_rec.ids),
                                        ('product_id', '=', line.product_id.id)
                                    ], limit=1)
                                    if qc_after_line:
                                        if qc_after_line.picking_id.state == 'assigned':
                                            line.product_state = "After QC Pending"
                                        elif qc_after_line.picking_id.state == 'acknowledgement':
                                            line.product_state = "After Qc Acknowledgement"
                                            line.box_count = qc_after_line.box_count
                                        elif qc_after_line.picking_id.state == 'qc_approved':
                                            line.product_state = "After Qc Approved"
                                        elif qc_after_line.picking_id.state == 'qc_rejected':
                                            line.product_state = 'After QC Rejected'
                                        elif qc_after_line.picking_id.state == 'done':
                                            line.product_state = 'After QC Done'
                                        elif qc_after_line.picking_id.state == 'send_to_operation':
                                            line.product_state = 'After QC Completed'
                                        else:
                                            line.new_state = qc_after_line.picking_id.state

                                        if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                            line.product_state = 'Delivery done'
                                        elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                            line.product_state = 'Partial delivery'

                                        if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                            line.product_state = 'Delivery done'
                                        elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                            line.product_state = 'Partial delivery'

                                        final_delivery = self.env['collection.details'].search(
                                            [('origin', '=', order.order_id.name),
                                             ('is_final_delivery', '=', True)])
                                        print(final_delivery, "final delivery")
                                        for rec in final_delivery:
                                            new_collection = self.env['collection.details'].search(
                                                [('origin', '=', rec.origin),
                                                 ('is_final_delivery', '=', True)])
                                            if new_collection:
                                                collect_production = self.env[
                                                    'collection.product.line'].sudo().search([
                                                    ('collection_id', 'in', new_collection.ids),
                                                    ('product_id', '=', line.product_id.id)
                                                ], limit=1)
                                                if collect_production:
                                                    print("collection")
                                                    # Corrected: Get state from collection.details, NOT collection.product.line
                                                    parent_collect_production = collect_production.collection_id
                                                    if parent_collect_production:
                                                        if parent_collect_production.state == 'pending':
                                                            line.product_state = 'Delivery pending'
                                                        elif parent_collect_production.state == 'acknowledgement':
                                                            line.product_state = 'Delivery acknowledgement'
                                                        elif parent_collect_production.state == 'picking':
                                                            line.product_state = 'Picking From Stock'
                                                        elif parent_collect_production.state == 'done' and line.delivered_qty != line.product_uom_qty:
                                                            line.product_state = 'Partial delivery'
                                                        elif parent_collect_production.state == 'done' and line.delivered_qty == line.product_uom_qty:
                                                            line.product_state = 'Delivery done'
                                                        elif parent_collect_production.state == 'delivery_done' and line.delivered_qty != line.product_uom_qty:
                                                            line.product_state = 'Partial delivery'
                                                        elif parent_collect_production.state == 'delivery_done' and line.delivered_qty == line.product_uom_qty:
                                                            line.product_state = 'Delivery done'
                                                        elif parent_collect_production.state == 'cancel':
                                                            line.product_state = 'Delivery cancelled'
                                                        else:

                                                            line.new_state = parent_collect_production.state

                    elif purchase_order.state == 'qc':
                        line.product_state = 'In to After Qc'
                        prod_qc_rec = self.env['stock.picking'].search(
                            [('origin', '=', order.order_id.name), ('is_purchase_hand_over', '=', True)])
                        print(prod_qc_rec, "prod_qc_rec")
                        if prod_qc_rec:
                            qc_after_line = self.env['stock.move'].sudo().search([
                                ('picking_id', 'in', prod_qc_rec.ids),
                                ('product_id', '=', line.product_id.id)
                            ], limit=1)
                            if qc_after_line:
                                if qc_after_line.picking_id.state == 'draft':
                                    line.product_state = "After QC Pending"
                                elif qc_after_line.picking_id.state == 'acknowledgement':
                                    line.product_state = "After Qc Acknowledgement"
                                    line.box_count = qc_after_line.box_count


                                elif qc_after_line.picking_id.state == 'assigned':
                                    line.product_state = "After QC ready"
                                    line.box_count = qc_after_line.box_count

                                elif qc_after_line.picking_id.state == 'qc_approved':
                                    line.product_state = "After Qc Approved"
                                    line.box_count = qc_after_line.box_count

                                elif qc_after_line.picking_id.state == 'qc_rejected':
                                    line.product_state = 'After QC Rejected'
                                elif qc_after_line.picking_id.state == 'done':
                                    line.product_state = 'After QC Done'
                                elif qc_after_line.picking_id.state == 'send_to_operation':
                                    line.product_state = 'After QC Completed'
                                    line.box_count = qc_after_line.box_count

                                else:
                                    line.new_state = qc_after_line.picking_id.state

                                if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                    line.product_state = 'Delivery done'
                                elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                    line.product_state = 'Partial delivery'

                                if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                    line.product_state = 'Delivery done'
                                elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                    line.product_state = 'Partial delivery'

                                for rec in new_collection:
                                    new_collection = self.env['collection.details'].search(
                                        [('origin', '=', rec.name),
                                         ('is_final_delivery', '=', True)])
                                    if new_collection:
                                        collect_production = self.env[
                                            'collection.product.line'].sudo().search([
                                            ('collection_id', 'in', new_collection.ids),
                                            ('product_id', '=', line.product_id.id)
                                        ], limit=1)

                                        if collect_production:
                                            # Corrected: Get state from collection.details, NOT collection.product.line
                                            parent_collect_production = collect_production.collection_id

                                            if parent_collect_production:
                                                if parent_collect_production.state == 'pending':
                                                    line.product_state = 'Delivery pending'
                                                    print("newwwiudhuuy")
                                                elif parent_collect_production.state == 'acknowledgement':
                                                    line.product_state = 'Delivery acknowledgement'
                                                elif parent_collect_production.state == 'picking':
                                                    line.product_state = 'Picking From Stock'
                                                elif parent_collect_production.state == 'done' and line.delivered_qty != line.product_uom_qty:
                                                    line.product_state = 'Partial delivery'
                                                elif parent_collect_production.state == 'done' and line.delivered_qty == line.product_uom_qty:
                                                    line.product_state = 'Delivery done'
                                                elif parent_collect_production.state == 'delivery_done' and line.delivered_qty != line.product_uom_qty:
                                                    line.product_state = 'Partial delivery'
                                                elif parent_collect_production.state == 'delivery_done' and line.delivered_qty == line.product_uom_qty:
                                                    line.product_state = 'Delivery done'
                                                elif parent_collect_production.state == 'cancel':
                                                    line.product_state = 'Delivery cancelled'
                                                else:
                                                    line.new_state = parent_collect_production.state



                    elif purchase_order.state == 'cancel':
                        line.product_state = 'Purchase order cancelled'
                    elif purchase_order.state == 'collection':
                        new_collection = self.env['collection.details'].search(
                            [('origin', '=', line.order_id.name),
                             ('is_final_delivery', '=', False), ('is_production_delivery', '=', False)])
                        # Find the corresponding collection order line
                        collection_order_line = self.env['collection.product.line'].sudo().search([
                            ('collection_id', 'in', new_collection.ids),
                            ('product_id', '=', line.product_id.id)
                        ], limit=1)
                        if collection_order_line:
                            collection_order = collection_order_line.collection_id
                            if collection_order.state == 'pending':
                                line.product_state = 'PreQC collection pending'
                            elif collection_order.state == 'pending':
                                line.product_state = 'PreQC collection Pending'
                            elif collection_order.state == 'acknowledgement':
                                line.product_state = 'PreQC collection Acknowledge'
                            elif collection_order.state == 'done':
                                line.product_state = 'PreQC collection Done'
                            elif collection_order.state == 'hand_over':
                                line.product_state = 'Handover to Before QC'
                            elif collection_order.state == 'dropped_ware_house':
                                line.product_state = 'Dropped To Warehouse'
                            elif collection_order.state == 'operation':
                                line.product_state = 'In Operation'

                                if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                    line.product_state = 'Delivery done'
                                elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                    line.product_state = 'Partial delivery'

                                if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                    line.product_state = 'Delivery done'
                                elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                    line.product_state = 'Partial delivery'

                                final_collection = self.env['collection.details'].search(
                                    [('origin', '=', order.order_id.name),
                                     ('is_final_delivery', '=', True)])
                                if final_collection:
                                    collect_production = self.env[
                                        'collection.product.line'].sudo().search([
                                        ('collection_id', 'in', final_collection.ids),
                                        ('product_id', '=', line.product_id.id)
                                    ], limit=1)
                                    if collect_production:
                                        # Corrected: Get state from collection.details, NOT collection.product.line
                                        parent_collect_production = collect_production.collection_id
                                        if parent_collect_production:
                                            if parent_collect_production.state == 'pending':
                                                line.product_state = 'Delivery pending'
                                            elif parent_collect_production.state == 'acknowledgement':
                                                line.product_state = 'Delivery acknowledgement'
                                            elif parent_collect_production.state == 'picking':
                                                line.product_state = 'Picking From Stock'
                                            elif parent_collect_production.state == 'done' and line.delivered_qty != line.product_uom_qty:
                                                line.product_state = 'Partial delivery'
                                            elif parent_collect_production.state == 'done' and line.delivered_qty == line.product_uom_qty:
                                                line.product_state = 'Delivery done'
                                            elif parent_collect_production.state == 'delivery_done' and line.delivered_qty != line.product_uom_qty:
                                                line.product_state = 'Partial delivery'
                                            elif parent_collect_production.state == 'delivery_done' and line.delivered_qty == line.product_uom_qty:
                                                line.product_state = 'Delivery done'
                                            elif parent_collect_production.state == 'cancel':
                                                line.product_state = 'Delivery cancelled'
                                            else:
                                                line.new_state = parent_collect_production.state
                            elif collection_order.state == 'cancel':
                                line.product_state = 'PreQC collection cancelled'
                                # Find the corresponding QC order line
                            qc_order_line = self.env['stock.move'].sudo().search([
                                ('picking_id', 'in', qc_orders.ids),
                                ('product_id', '=', line.product_id.id)
                            ], limit=1)

                            if qc_order_line:
                                if qc_order_line.picking_id.state == 'assigned':
                                    line.product_state = 'BeforeQC Pending'
                                elif qc_order_line.picking_id.state == 'acknowledgement':
                                    line.product_state = 'BeforeQC Acknowledgement'
                                elif qc_order_line.picking_id.state == 'qc_approved':
                                    line.product_state = 'BeforeQC Approved'
                                elif qc_order_line.picking_id.state == 'qc_rejected':
                                    line.product_state = 'BeforeQCRejected'
                                elif qc_order_line.picking_id.state == 'done':
                                    line.product_state = 'BeforeQC Done'
                                elif qc_order_line.picking_id.state == 'in_to_production':
                                    line.product_state = 'BeforeQC Send To production'
                                elif qc_order_line.picking_id.state == 'send_to_operation':
                                    line.product_state = 'In Operation'

                                    if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                        line.product_state = 'Delivery done'
                                    elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                        line.product_state = 'Partial delivery'

                                    if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                        line.product_state = 'Delivery done'
                                    elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                        line.product_state = 'Partial delivery'
                                    final_collection = self.env['collection.details'].search(
                                        [('origin', '=', order.order_id.name),
                                         ('is_final_delivery', '=', True)])
                                    if final_collection:
                                        collect_production = self.env[
                                            'collection.product.line'].sudo().search([
                                            ('collection_id', 'in', final_collection.ids),
                                            ('product_id', '=', line.product_id.id)
                                        ], limit=1)
                                        if collect_production:
                                            # Corrected: Get state from collection.details, NOT collection.product.line
                                            parent_collect_production = collect_production.collection_id
                                            if parent_collect_production:
                                                if parent_collect_production.state == 'pending':
                                                    line.product_state = 'Delivery pending'
                                                elif parent_collect_production.state == 'acknowledgement':
                                                    line.product_state = 'Delivery acknowledgement'
                                                elif parent_collect_production.state == 'picking':
                                                    line.product_state = 'Picking From Stock'
                                                elif parent_collect_production.state == 'done' and line.delivered_qty != line.product_uom_qty:
                                                    line.product_state = 'Partial delivery'
                                                elif parent_collect_production.state == 'done' and line.delivered_qty == line.product_uom_qty:
                                                    line.product_state = 'Delivery done'
                                                elif parent_collect_production.state == 'delivery_done' and line.delivered_qty != line.product_uom_qty:
                                                    line.product_state = 'Partial delivery'
                                                elif parent_collect_production.state == 'delivery_done' and line.delivered_qty == line.product_uom_qty:
                                                    line.product_state = 'Delivery done'
                                                elif parent_collect_production.state == 'cancel':
                                                    line.product_state = 'Delivery cancelled'
                                                else:
                                                    line.new_state = parent_collect_production.state



                                else:
                                    line.product_state = qc_order_line.picking_id.state

                                art_order_line = self.env['art.move'].sudo().search([
                                    ('art_id', 'in', art_orders.ids),
                                    ('product_id', '=', line.product_id.id)
                                ], limit=1)
                                if art_order_line:
                                    line.production_vendor_id = art_order_line.art_id.partner_id.id
                                    if art_order_line.art_id.state == 'draft':
                                        line.product_state = 'Production Pending'
                                    elif art_order_line.art_id.state == 'acknowledgement':
                                        line.product_state = 'Production Acknowledgement'
                                    elif art_order_line.art_id.state == 'deliver_to_production':
                                        collection_orders_pro_del = self.env['collection.details'].sudo().search(
                                            [('name', '=', order.order_id.name)])
                                        for col_rec in collection_orders_pro_del:
                                            prod_rec = self.env['art.print'].search([('del_ref', '=', col_rec.name)])
                                            product_collection = self.env['collection.details'].search([
                                                ('name', '=', order.order_id.name),
                                                ('origin', 'in', prod_rec.mapped('name')),
                                                ('is_production_delivery', '=', True)
                                            ])
                                            if product_collection:
                                                collection_order_after = self.env[
                                                    'collection.product.line'].sudo().search([
                                                    ('collection_id', 'in', product_collection.ids),
                                                    ('product_id', '=', line.product_id.id)
                                                ], limit=1)

                                                if collection_order_after:
                                                    # Get state from collection.details, NOT collection.product.line
                                                    parent_order = collection_order_after.collection_id
                                                    if parent_order and parent_order.state == 'pending':
                                                        line.product_state = 'production delivery pending'
                                                    elif parent_order and parent_order.state == 'acknowledgement':
                                                        line.product_state = 'production delivery Acknowledgement'
                                                    elif parent_order and parent_order.state == 'picking':
                                                        line.product_state = 'production delivery warehouse picking'
                                                    elif parent_order and parent_order.state == 'delivery_done':
                                                        line.product_state = 'production delivery Done'
                                                    elif parent_order and parent_order.state == 'cancel':
                                                        line.product_state = 'production delivery cancel'
                                                    else:
                                                        line.product_state = parent_order.state
                                    elif art_order_line.art_id.state == 'progress':
                                        line.product_state = 'Under Production'
                                    elif art_order_line.art_id.state == 'done':
                                        line.product_state = 'Production Completed'
                                    elif art_order_line.art_id.state == 'done':
                                        line.product_state = 'Production Completed'

                                    elif art_order_line.art_id.state == 'production_collection':
                                        collection_orders_pro_coln = self.env['collection.details'].sudo().search(
                                            [('sale_ref', '=', order.order_id.name)])
                                        for col_rec in collection_orders_pro_coln:
                                            prod_rec = self.env['art.print'].search(
                                                [('del_ref', '=', col_rec.sale_ref)])
                                            product_collection = self.env['collection.details'].search([
                                                ('sale_ref', '=', order.order_id.name),
                                                ('origin', 'in', prod_rec.mapped('name')),
                                                ('is_production_delivery', '=', False)
                                            ])
                                            if product_collection:
                                                collection_order_after = self.env[
                                                    'collection.product.line'].sudo().search([
                                                    ('collection_id', 'in', product_collection.ids),
                                                    ('product_id', '=', line.product_id.id)
                                                ], limit=1)
                                                if collection_order_after:
                                                    # Get state from collection.details, NOT collection.product.line
                                                    parent_order = collection_order_after.collection_id
                                                    if parent_order and parent_order.state == 'pending':
                                                        line.product_state = 'production Collection pending'
                                                    elif parent_order and parent_order.state == 'acknowledgement':
                                                        line.product_state = 'production Collection Acknowledgement'
                                                    elif parent_order and parent_order.state == 'done':
                                                        line.product_state = 'production Collection Done'
                                                    elif parent_order and parent_order.state == 'done':
                                                        line.product_state = 'production Collection Done'
                                                    elif parent_order and parent_order.state == 'hand_over':
                                                        line.product_state = 'production Collection Handover Qc'
                                                    elif parent_order and parent_order.state == 'cancel':
                                                        line.product_state = 'production Collection cancel'

                                                    else:
                                                        line.product_state = parent_order.state
                                    elif art_order_line.art_id.state == 'send_to_qc':
                                        line.product_state = 'Send To After QC'
                                    elif art_order_line.art_id.state == 'operation':
                                        line.product_state = 'In Operation'

                                        if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                            line.product_state = 'Delivery done'
                                        elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                            line.product_state = 'Partial delivery'

                                        if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                            line.product_state = 'Delivery done'
                                        elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                            line.product_state = 'Partial delivery'
                                        final_collection = self.env['collection.details'].search(
                                            [('origin', '=', order.order_id.name),
                                             ('is_final_delivery', '=', True)])
                                        if final_collection:
                                            collect_production = self.env[
                                                'collection.product.line'].sudo().search([
                                                ('collection_id', 'in', final_collection.ids),
                                                ('product_id', '=', line.product_id.id)
                                            ], limit=1)
                                            if collect_production:
                                                # Corrected: Get state from collection.details, NOT collection.product.line
                                                parent_collect_production = collect_production.collection_id
                                                if parent_collect_production:
                                                    if parent_collect_production.state == 'pending':
                                                        line.product_state = 'Delivery pending'
                                                    elif parent_collect_production.state == 'acknowledgement':
                                                        line.product_state = 'Delivery acknowledgement'
                                                    elif parent_collect_production.state == 'picking':
                                                        line.product_state = 'Picking From Stock'
                                                    elif parent_collect_production.state == 'done' and line.delivered_qty != line.product_uom_qty:
                                                        line.product_state = 'Partial delivery'
                                                    elif parent_collect_production.state == 'done' and line.delivered_qty == line.product_uom_qty:
                                                        line.product_state = 'Delivery done'
                                                    elif parent_collect_production.state == 'delivery_done' and line.delivered_qty != line.product_uom_qty:
                                                        line.product_state = 'Partial delivery'
                                                    elif parent_collect_production.state == 'delivery_done' and line.delivered_qty == line.product_uom_qty:
                                                        line.product_state = 'Delivery done'
                                                    elif parent_collect_production.state == 'cancel':
                                                        line.product_state = 'Delivery cancelled'
                                                    else:
                                                        line.new_state = parent_collect_production.state
                                    else:
                                        line.product_state = art_order_line.art_id.state

                                    for rec_art_aft in art_orders:
                                        prod_qc_rec = self.env['stock.picking'].search(
                                            [('Art_print_origin', '=', rec_art_aft.name)])
                                        if prod_qc_rec:
                                            qc_after_line = self.env['stock.move'].sudo().search([
                                                ('picking_id', 'in', prod_qc_rec.ids),
                                                ('product_id', '=', line.product_id.id)
                                            ], limit=1)
                                            if qc_after_line:
                                                if qc_after_line.picking_id.state == 'assigned':
                                                    line.product_state = "After QC Pending"
                                                elif qc_after_line.picking_id.state == 'acknowledgement':
                                                    line.product_state = "After Qc Acknowledgement"
                                                    line.box_count = qc_after_line.box_count

                                                elif qc_after_line.picking_id.state == 'qc_approved':
                                                    line.product_state = "After Qc Approved"
                                                    line.box_count = qc_after_line.box_count

                                                elif qc_after_line.picking_id.state == 'qc_rejected':
                                                    line.product_state = 'After QC Rejected'
                                                elif qc_after_line.picking_id.state == 'done':
                                                    line.product_state = 'After QC Done'
                                                    line.box_count = qc_after_line.box_count

                                                elif qc_after_line.picking_id.state == 'send_to_operation':
                                                    line.product_state = 'After QC Completed'
                                                    line.box_count = qc_after_line.box_count

                                                else:
                                                    line.new_state = qc_after_line.picking_id.state

                                                if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                                    line.product_state = 'Delivery done'
                                                elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                                    line.product_state = 'Partial delivery'

                                                if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                                    line.product_state = 'Delivery done'
                                                elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                                    line.product_state = 'Partial delivery'

                                                final_collection = self.env['collection.details'].search(
                                                    [('origin', '=', order.order_id.name),
                                                     ('is_final_delivery', '=', True)])
                                                if final_collection:
                                                    collect_production = self.env[
                                                        'collection.product.line'].sudo().search([
                                                        ('collection_id', 'in', final_collection.ids),
                                                        ('product_id', '=', line.product_id.id)
                                                    ], limit=1)
                                                    if collect_production:
                                                        # Corrected: Get state from collection.details, NOT collection.product.line
                                                        parent_collect_production = collect_production.collection_id
                                                        if parent_collect_production:
                                                            if parent_collect_production.state == 'pending':
                                                                line.product_state = 'Delivery pending'
                                                            elif parent_collect_production.state == 'acknowledgement':
                                                                line.product_state = 'Delivery acknowledgement'
                                                            elif parent_collect_production.state == 'picking':
                                                                line.product_state = 'Picking From Stock'
                                                            elif parent_collect_production.state == 'done' and line.delivered_qty != line.product_uom_qty:
                                                                line.product_state = 'Partial delivery'
                                                            elif parent_collect_production.state == 'done' and line.delivered_qty == line.product_uom_qty:
                                                                line.product_state = 'Delivery done'
                                                            elif parent_collect_production.state == 'delivery_done' and line.delivered_qty != line.product_uom_qty:
                                                                line.product_state = 'Partial delivery'
                                                            elif parent_collect_production.state == 'delivery_done' and line.delivered_qty == line.product_uom_qty:
                                                                line.product_state = 'Delivery done'
                                                            elif parent_collect_production.state == 'cancel':
                                                                line.product_state = 'Delivery cancelled'
                                                            else:
                                                                line.new_state = parent_collect_production.state
                    elif purchase_order.state == 'before_qc':
                        qc_order_line = self.env['stock.move'].sudo().search([
                            ('picking_id', 'in', qc_orders.ids),
                            ('product_id', '=', line.product_id.id)
                        ], limit=1)

                        if qc_order_line:
                            if qc_order_line.picking_id.state == 'assigned':
                                line.product_state = 'BeforeQC Pending'
                            elif qc_order_line.picking_id.state == 'acknowledgement':
                                line.product_state = 'BeforeQC Acknowledgement'
                            elif qc_order_line.picking_id.state == 'qc_approved':
                                line.product_state = 'BeforeQC Approved'
                            elif qc_order_line.picking_id.state == 'qc_rejected':
                                line.product_state = 'BeforeQCRejected'
                            elif qc_order_line.picking_id.state == 'done':
                                line.product_state = 'BeforeQC Done'
                            elif qc_order_line.picking_id.state == 'in_to_production':
                                line.product_state = 'BeforeQC Send To production'
                            elif qc_order_line.picking_id.state == 'send_to_operation':
                                line.product_state = 'In Operation'

                                if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                    line.product_state = 'Delivery done'
                                elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                    line.product_state = 'Partial delivery'

                                if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                    line.product_state = 'Delivery done'
                                elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                    line.product_state = 'Partial delivery'

                                final_collection = self.env['collection.details'].search(
                                    [('origin', '=', order.order_id.name),
                                     ('is_final_delivery', '=', True)])
                                if final_collection:
                                    collect_production = self.env[
                                        'collection.product.line'].sudo().search([
                                        ('collection_id', 'in', final_collection.ids),
                                        ('product_id', '=', line.product_id.id)
                                    ], limit=1)
                                    if collect_production:
                                        # Corrected: Get state from collection.details, NOT collection.product.line
                                        parent_collect_production = collect_production.collection_id
                                        if parent_collect_production:
                                            if parent_collect_production.state == 'pending':
                                                line.product_state = 'Delivery pending'
                                            elif parent_collect_production.state == 'acknowledgement':
                                                line.product_state = 'Delivery acknowledgement'
                                            elif parent_collect_production.state == 'picking':
                                                line.product_state = 'Picking From Stock'
                                            elif parent_collect_production.state == 'done' and line.delivered_qty != line.product_uom_qty:
                                                line.product_state = 'Partial delivery'
                                            elif parent_collect_production.state == 'done' and line.delivered_qty == line.product_uom_qty:
                                                line.product_state = 'Delivery done'
                                            elif parent_collect_production.state == 'delivery_done' and line.delivered_qty != line.product_uom_qty:
                                                line.product_state = 'Partial delivery'
                                            elif parent_collect_production.state == 'delivery_done' and line.delivered_qty == line.product_uom_qty:
                                                line.product_state = 'Delivery done'
                                            elif parent_collect_production.state == 'cancel':
                                                line.product_state = 'Delivery cancelled'
                                            else:
                                                line.new_state = parent_collect_production.state
                            else:
                                line.product_state = qc_order_line.picking_id.state

                            art_order_line = self.env['art.move'].sudo().search([
                                ('art_id', 'in', art_orders.ids),
                                ('product_id', '=', line.product_id.id)
                            ], limit=1)
                            if art_order_line:
                                line.production_vendor_id = art_order_line.art_id.partner_id.id
                                if art_order_line.art_id.state == 'draft':
                                    line.product_state = 'Production Pending'
                                elif art_order_line.art_id.state == 'acknowledgement':
                                    line.product_state = 'Production Acknowledgement'
                                elif art_order_line.art_id.state == 'deliver_to_production':
                                    collection_orders_pro_del = self.env['collection.details'].sudo().search(
                                        [('name', '=', order.order_id.name)])
                                    for col_rec in collection_orders_pro_del:
                                        prod_rec = self.env['art.print'].search([('del_ref', '=', col_rec.name)])
                                        product_collection = self.env['collection.details'].search([
                                            ('name', '=', order.order_id.name),
                                            ('origin', 'in', prod_rec.mapped('name')),
                                            ('is_production_delivery', '=', True)
                                        ])
                                        if product_collection:
                                            collection_order_after = self.env[
                                                'collection.product.line'].sudo().search([
                                                ('collection_id', 'in', product_collection.ids),
                                                ('product_id', '=', line.product_id.id)
                                            ], limit=1)

                                            if collection_order_after:
                                                # Get state from collection.details, NOT collection.product.line
                                                parent_order = collection_order_after.collection_id
                                                if parent_order and parent_order.state == 'pending':
                                                    line.product_state = 'production delivery pending'
                                                elif parent_order and parent_order.state == 'acknowledgement':
                                                    line.product_state = 'production delivery Acknowledgement'
                                                elif parent_order and parent_order.state == 'picking':
                                                    line.product_state = 'production delivery warehouse picking'
                                                elif parent_order and parent_order.state == 'delivery_done':
                                                    line.product_state = 'production delivery Done'
                                                elif parent_order and parent_order.state == 'cancel':
                                                    line.product_state = 'production delivery cancel'
                                                else:
                                                    line.product_state = parent_order.state
                                elif art_order_line.art_id.state == 'progress':
                                    line.product_state = 'Under Production'
                                elif art_order_line.art_id.state == 'done':
                                    line.product_state = 'Production Completed'
                                elif art_order_line.art_id.state == 'done':
                                    line.product_state = 'Production Completed'

                                elif art_order_line.art_id.state == 'production_collection':
                                    collection_orders_pro_coln = self.env['collection.details'].sudo().search(
                                        [('sale_ref', '=', order.order_id.name)])
                                    for col_rec in collection_orders_pro_coln:
                                        prod_rec = self.env['art.print'].search(
                                            [('del_ref', '=', col_rec.sale_ref)])
                                        product_collection = self.env['collection.details'].search([
                                            ('sale_ref', '=', order.order_id.name),
                                            ('origin', 'in', prod_rec.mapped('name')),
                                            ('is_production_delivery', '=', False)
                                        ])
                                        if product_collection:
                                            collection_order_after = self.env[
                                                'collection.product.line'].sudo().search([
                                                ('collection_id', 'in', product_collection.ids),
                                                ('product_id', '=', line.product_id.id)
                                            ], limit=1)
                                            if collection_order_after:
                                                # Get state from collection.details, NOT collection.product.line
                                                parent_order = collection_order_after.collection_id
                                                if parent_order and parent_order.state == 'pending':
                                                    line.product_state = 'production Collection pending'
                                                elif parent_order and parent_order.state == 'acknowledgement':
                                                    line.product_state = 'production Collection Acknowledgement'
                                                elif parent_order and parent_order.state == 'done':
                                                    line.product_state = 'production Collection Done'
                                                elif parent_order and parent_order.state == 'done':
                                                    line.product_state = 'production Collection Done'
                                                elif parent_order and parent_order.state == 'hand_over':
                                                    line.product_state = 'production Collection Handover Qc'
                                                elif parent_order and parent_order.state == 'cancel':
                                                    line.product_state = 'production Collection cancel'

                                                else:
                                                    line.product_state = parent_order.state
                                elif art_order_line.art_id.state == 'send_to_qc':
                                    line.product_state = 'Send To After QC'
                                else:
                                    line.product_state = art_order_line.art_id.state

                                for rec_art_aft in art_orders:
                                    prod_qc_rec = self.env['stock.picking'].search(
                                        [('Art_print_origin', '=', rec_art_aft.name)])
                                    if prod_qc_rec:
                                        qc_after_line = self.env['stock.move'].sudo().search([
                                            ('picking_id', 'in', prod_qc_rec.ids),
                                            ('product_id', '=', line.product_id.id)
                                        ], limit=1)
                                        if qc_after_line:
                                            if qc_after_line.picking_id.state == 'assigned':
                                                line.product_state = "After QC Pending"
                                            elif qc_after_line.picking_id.state == 'acknowledgement':
                                                line.product_state = "After Qc Acknowledgement"
                                                line.box_count = qc_after_line.box_count
                                            elif qc_after_line.picking_id.state == 'qc_approved':
                                                line.product_state = "After Qc Approved"
                                                line.box_count = qc_after_line.box_count

                                            elif qc_after_line.picking_id.state == 'qc_rejected':
                                                line.product_state = 'After QC Rejected'
                                            elif qc_after_line.picking_id.state == 'done':
                                                line.product_state = 'After QC Done'
                                                line.box_count = qc_after_line.box_count

                                            elif qc_after_line.picking_id.state == 'send_to_operation':
                                                line.product_state = 'After QC Completed'
                                                line.box_count = qc_after_line.box_count

                                            else:
                                                line.new_state = qc_after_line.picking_id.state

                                            if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                                line.product_state = 'Delivery done'
                                            elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                                line.product_state = 'Partial delivery'

                                            if line.delivered_qty == line.product_uom_qty and line.customer_boolean is True:
                                                line.product_state = 'Delivery done'
                                            elif line.delivered_qty > 0 and line.delivered_qty != line.product_uom_qty and line.customer_boolean is False:
                                                line.product_state = 'Partial delivery'

                                            final_collection = self.env['collection.details'].search(
                                                [('origin', '=', order.order_id.name),
                                                 ('is_final_delivery', '=', True)])
                                            if final_collection:
                                                collect_production = self.env[
                                                    'collection.product.line'].sudo().search([
                                                    ('collection_id', 'in', final_collection.ids),
                                                    ('product_id', '=', line.product_id.id)
                                                ], limit=1)
                                                if collect_production:
                                                    # Corrected: Get state from collection.details, NOT collection.product.line
                                                    parent_collect_production = collect_production.collection_id
                                                    if parent_collect_production:
                                                        if parent_collect_production.state == 'pending':
                                                            line.product_state = 'Delivery pending'
                                                        elif parent_collect_production.state == 'acknowledgement':
                                                            line.product_state = 'Delivery acknowledgement'
                                                        elif parent_collect_production.state == 'picking':
                                                            line.product_state = 'Picking From Stock'
                                                        elif parent_collect_production.state == 'done' and line.delivered_qty != line.product_uom_qty:
                                                            line.product_state = 'Partial delivery'
                                                        elif parent_collect_production.state == 'done' and line.delivered_qty == line.product_uom_qty:
                                                            line.product_state = 'Delivery done'
                                                        elif parent_collect_production.state == 'delivery_done' and line.delivered_qty != line.product_uom_qty:
                                                            line.product_state = 'Partial delivery'
                                                        elif parent_collect_production.state == 'delivery_done' and line.delivered_qty == line.product_uom_qty:
                                                            line.product_state = 'Delivery done'
                                                        elif parent_collect_production.state == 'cancel':
                                                            line.product_state = 'Delivery cancelled'
                                                        else:
                                                            line.new_state = parent_collect_production.state

                    else:
                        line.product_state = purchase_order.state


