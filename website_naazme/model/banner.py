from odoo import models,fields,api,_

class WebsiteCarouselBanner(models.Model):
    _name = 'website.carousel.banner'
    _description = 'Website Carousel Banner'
    _order = 'sequence'

    name = fields.Char(string="Title", required=True)
    image = fields.Binary(string="Banner Image", attachment=True, required=True)
    description = fields.Text(string="Description")
    show_on_website = fields.Boolean(string="Show on Website", default=True)
    sequence = fields.Integer(string="Sequence", default=10)
    url = fields.Char(string="Redirect URL", help="Optional link when banner is clicked")
