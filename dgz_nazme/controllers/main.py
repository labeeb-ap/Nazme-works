# my_module/controllers/main.py
from odoo import http
from odoo.http import request

class MyControllers(http.Controller):
    @http.route('/contact/us', auth='public', website=False,)
    def render_template(self):
        return request.render('dgz_nazme.contact_us_template_nazme', {})

    @http.route('/api/get_products', auth='public', type='json', methods=['POST'], csrf=False)
    def get_products(self):
        print("hello")
        products = request.env['product.product'].sudo().search([])

        data = []
        for product in products:
            data.append({
                "name": product.name,
                "price": product.list_price,
                "description": product.description_sale or "",
                "sku": product.default_code,
                "category": product.categ_id.name,
            })

        return {"status": "success", "products": data}
