from odoo import api,models,fields,_

class Artattachment(models.Model):

    _name= "art.printing"

    partner_id=fields.Many2one('res.partner',string="Vendor")
    collection_agen_id=fields.Many2one('res.users',string="Collection Agent")
    order_date=fields.Date(string="Printing Date")
    state=fields.Selection([('darft','Draft'),('in_progress')])
    # art_attachment=