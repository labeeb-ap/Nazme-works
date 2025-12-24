from odoo import api,models,fields,_


class RespartnerInherits(models.Model):
    _inherit = "res.partner"

    collection_location_ids = fields.One2many(
        "vendor.collection.location",
        "partner_id",
        string="Collection Locations"
    )

class VendorCollectionLocation(models.Model):
    _name = "vendor.collection.location"
    _description = "Vendor Collection Location"

    name = fields.Char(string="Location Name", required=True)
    address = fields.Text(string="Address")
    partner_id = fields.Many2one("res.partner", string="Vendor", required=True)

