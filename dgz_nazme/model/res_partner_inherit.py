from odoo import fields,api,models,_

class RespartnerInherit(models.Model):
    _inherit = "res.partner"

    attachments_ids=fields.One2many('art.attach.partner',"partner_id",string="Attachment ids")
    finance_concern_person = fields.Char(string="Finance Concern person",tracking=True,)
    email_id = fields.Char(string="Email ID",tracking=True,)
    phone_number = fields.Char(string="Phone Number",tracking=True,)
    order_concern_person = fields.Char(string="Order Concern person",tracking=True,)
    order_email_id = fields.Char(string="Email ID",tracking=True,)
    order_phone_number = fields.Char(string="Phone Number",tracking=True,)


    # One2many for Finance Concern Person
    finance_person_ids = fields.One2many(
        'partner.finance.person',
        'partner_id',
        string="Finance Concern Persons",
        tracking=True
    )

    # One2many for Order Concern Person
    order_person_ids = fields.One2many(
        'partner.order.person',
        'partner_id',
        string="Order Concern Persons",
        tracking=True
    )

    @api.onchange('parent_id')
    def onchange_parent_id(self):

        # Call the parent method to retain address synchronization
        res = super(RespartnerInherit, self).onchange_parent_id()

        if self.parent_id:
            # Debugging info
            print(f"Parent selected: {self.parent_id.name} ({self.parent_id.id})")
            print(f"Contact type: {self.type}")

            # Copy parent's name for contact, invoice, or delivery types if name is empty
            if self.type in ('contact', 'invoice', 'delivery', 'other') and not self.name:
                self.name = self.parent_id.name

                print(f"Name copied from parent: {self.name}")

        return res


    # @api.model
    # def create(self, vals):
    #     if 'name' in vals and isinstance(vals['name'], str):
    #     # print("hiii")
    #         vals['name'] = vals['name'].title()
    #     return super().create(vals)
    #
    # def write(self, vals):
    #     # if 'name' in vals and isinstance(vals['name'], str):
    #     print("hiiii")
    #         # vals['name'] = vals['name'].title()
    #     return super().write(vals)

    # def _get_dynamic_selection_options(self):
    #     # Replace with your logic to determine which option to show
    #     return [('person', 'Company')]
    #
    # company_type = fields.Selection(string='Company Type',
    #                                 selection='_get_dynamic_selection_options', compute='_compute_company_type',
    #                                 inverse='_write_company_type'
    #                                 )
    #
    # @api.depends('company_type')  # Adjust based on your actual logic
    # def _compute_company_type(self):
    #     for record in self:
    #         record.company_type = 'person'  # Must match one of the valid selection values
    #
    # def _write_company_type(self):
    #     for record in self:
    #         if record.company_type == 'company':  # If a user somehow enters 'company'
    #             record.company_type = 'person'  # Store it as 'individual'
    # supplier_saved = fields.Boolean('Is Supplier', default=False, company_dependent=True, )

    # partner_type = fields.Selection(
    #     [('customer', 'Customer'), ('supplier', 'Supplier')],
    #     string="Partner Type",
    #     default='customer',
    #     company_dependent=True,
    # )
    #
    # @api.onchange('partner_type')
    # def _onchange_partner_type(self):
    #     """Set is_supplier based on the partner_type selection."""
    #     if self.partner_type == 'customer':
    #
    #         self.supplier_saved = True
    #
    #     else:
    #         self.supplier_saved = False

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


class PartnerFinancePerson(models.Model):
    _name = "partner.finance.person"
    _description = "Finance Concern Person"

    name = fields.Char(string="Name", required=True)
    email = fields.Char(string="Email ID")
    phone = fields.Char(string="Phone Number")
    partner_id = fields.Many2one('res.partner', string="Partner")


class PartnerOrderPerson(models.Model):
    _name = "partner.order.person"
    _description = "Order Concern Person"

    name = fields.Char(string="Name", required=True)
    email = fields.Char(string="Email ID")
    phone = fields.Char(string="Phone Number")
    partner_id = fields.Many2one('res.partner', string="Partner")


class Artattachment(models.Model):
    _name = "art.attach.partner"


    _description = "Art Attachment"

    partner_id = fields.Many2one(
        'res.partner',
        string="Customer",
        required=True
    )
    name = fields.Char(
        string="Description",
        required=True,
        help="Description or name of the attachment"
    )
    attachment_ids = fields.Many2many(
        'ir.attachment',  # ✅ Linking to Odoo's built-in attachment model
        'art_attachment_rel',  # ✅ Custom relation table (created automatically)
        'art_attach_id',  # ✅ Foreign key in the relation table (for this model)
        'attachment_id',  # ✅ Foreign key in the relation table (for ir.attachment)
        string="Attachments",
        help="Upload multiple attachment files"
    )

    filename = fields.Char(
        string="Filename",
        help="Name of the file attached"
    )
    mimetype = fields.Char(
        string="MIME Type",
        help="MIME type of the uploaded file (e.g., image/jpeg, application/pdf)"
    )