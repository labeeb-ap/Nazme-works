from odoo import models,fields,api,_
from odoo.exceptions import ValidationError


class Product_management(models.Model):
    _inherit = 'product.template'

    product_image = fields.Binary()
    assets_product_assigned_rel = fields.Many2one('assets.assigned','relation')
    assets_optional_product_rel = fields.Many2one('product.template','relation')
    # name = fields.Char('Product Name',required=True,tracking=True)
    default_code = fields.Char('Internal Referance',tracking=True)
    # sequence = fields.Char(string='Sequence Number', readonly=True)
    # category = fields.Many2one('asset.category','Category',tracking=True,required=True)
    model_number = fields.Char('Model Number')
    purchase_date = fields.Date('Purchase Date',required=True)
    purchase_value = fields.Integer('Purchase Value',required=True)
    supplier = fields.Char('Supplier',required=True)
    invoice_number = fields.Char('Invoice Number')
    serial_number = fields.Char('Serial Number')
    warranty_expiry = fields.Date('Warranty Expiry')
    product_condition = fields.Selection([('new', 'New'), ('good', 'Good'), ('repair', 'Need Repair'), ('damaged', 'Damaged')], default='new',required=True)
    current_status = fields.Selection([('available','Available'),('in_use','In Use'), ('in_maintenance','In Maintenance'),('retired','Retired')], default='available',compute="_compute_current_status", store=True )
    last_maintenance_date = fields.Date('Last Maintenance',tracking=True)
    next_maintenance_date = fields.Date('Upcoming Maintenance',tracking=True)
    notes = fields.Html('Notes')
    extra_image = fields.Many2many('ir.attachment',string='Additional images')
    asset_config_ids = fields.One2many('asset.config','asset_prod_rel_id','Asset Config',tracking=True)
    assigned_to = fields.Many2one('res.partner', 'Assigned to',readonly='1')
    optional_product_ids = fields.Many2many(
        'product.template',
        'assets_optional_product_rel',
        'product_id',
        'optional_product_id',
        string='Optional Products'
    )


    @api.depends('assigned_to','next_maintenance_date')
    def _compute_current_status(self):
        today = fields.Date.today()
        for record in self:
            if record.assigned_to:
                record.current_status = 'in_use'
                if record.next_maintenance_date == today:
                    record.current_status = 'in_maintenance'

            elif record.next_maintenance_date == today:
                record.current_status = 'in_maintenance'

            else:
                record.current_status = 'available'

    # @api.model
    # def create(self, vals):
    #     if 'sequence' not in vals or not vals['sequence']:
    #         vals['sequence'] = self.env['ir.sequence'].next_by_code('assets.product.sequence')
    #     if not vals.get('default_code'):
    #         vals['default_code'] = vals.get('sequence', '')
    #     return super(Product_management, self).create(vals)

    # def name_get(self):
    #     result = []
    #     for record in self:
    #         if record.default_code:
    #             default_code = record.default_code or ''
    #             name = record.name or ''
    #             formatted_name = f"[{default_code}] {name}"
    #             result.append((record.id, formatted_name))
    #         else:
    #             name = record.name or ''
    #             formatted_name = f"{name}"
    #             result.append((record.id, formatted_name))
    #     return result

    def set_available(self):
        for record in self:
            if record.assigned_to:
                raise ValidationError(_('The product %s is in use  to %s.') % (record.name, record.assigned_to.name))
            else:
                record.current_status = 'available'


    def set_retired(self):
        for record in self:
            if record.assigned_to:
                raise ValidationError(_('The product %s is in use  to %s.') % (record.name, record.assigned_to.name))
            else:
                record.current_status = 'retired'



class Product_Category(models.Model):
    _name = 'asset.category'
    name =  fields.Char('category name')

class Asset_Config(models.Model):
    _name = 'asset.config'
    asset_prod_rel_id = fields.Many2one('product.template','asset_prod_rel_id')
    software_installed = fields.Char('Software Installed',tracking=True)
    licence_key = fields.Char('Licence Installed',tracking=True)
    version_number = fields.Char('Version Number',tracking=True)
    installation_date = fields.Date('Installation Date',tracking=True)