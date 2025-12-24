# -*- coding: utf-8 -*-
from odoo import http
import json
from werkzeug.exceptions import BadRequest

from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal, pager
from odoo.addons.website_sale.controllers.main import WebsiteSale
import logging
from datetime import datetime, timedelta
from odoo.addons.website.controllers.main import Website

_logger = logging.getLogger(__name__)


class CustomWebsite(Website):
    @http.route('/', auth='public', website=True)
    def index(self, **kw):
        # Call super to get the original response
        response = super(CustomWebsite, self).index(**kw)

        # Fetch "Featured" tag
        featured_tag = request.env['product.tag'].sudo().search([('name', '=', 'Featured')], limit=1)

        # Initialize variables
        featured_products = []
        featured_templates = []

        if featured_tag:
            # Fetch product variants tagged with Featured (existing logic)
            featured_products = request.env['product.product'].sudo().search([
                ('additional_product_tag_ids', 'in', featured_tag.ids)
            ], limit=8)

            # Fetch product templates tagged with Featured
            # Option 1: If product.template has a tag field (e.g., product_tag_ids)
            featured_templates = request.env['product.template'].sudo().search([
                ('product_tag_ids', 'in', featured_tag.ids)
            ], limit=3)

            # Option 2: If tags are only on product.product, get unique templates from variants
            if not featured_templates:  # Fallback if product.template doesn't have tags
                variant_ids = request.env['product.product'].sudo().search([
                    ('additional_product_tag_ids', 'in', featured_tag.ids)
                ]).ids
                featured_templates = request.env['product.template'].sudo().search([
                    ('product_variant_ids', 'in', variant_ids)
                ], limit=3)

        # Add both variables to the qcontext for the template
        response.qcontext['featured_products'] = featured_products
        response.qcontext['featured_templates'] = featured_templates

        return response


class Naazme_about(WebsiteSale):

    @http.route('/website_naazme/get_carousel_banners', type='json', auth='public', website=True)
    def get_carousel_banners(self, **kwargs):
        try:
            # Fetch banners with show_on_website=True, ordered by sequence
            banners = request.env['website.carousel.banner'].sudo().search(
                [('show_on_website', '=', True)],
                order='sequence'
            )
            # Prepare data for JSON response
            banner_data = []
            for banner in banners:
                # Convert binary image to base64 or URL
                image_url = f'/web/image/website.carousel.banner/{banner.id}/image' if banner.image else False
                banner_data.append({
                    'id': banner.id,
                    'name': banner.name,
                    'image': image_url,
                    'description': banner.description or '',
                    'url': banner.url or '',
                    'sequence': banner.sequence,
                })
            return {
                'status': 'success',
                'banners': banner_data
            }
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }
    @http.route('/about-us', auth='public', website=True, methods=['GET', 'POST'])
    def about_view(self, **kwargs):
        print('hii')
        return http.request.render('website_naazme.about-us')

    @http.route('/contact-us', auth='public', website=True, methods=['GET', 'POST'])
    def contact_view(self, **kwargs):
        return http.request.render('website_naazme.contact-us')

    @http.route('/reseller', auth='public', website=True, methods=['GET', 'POST'])
    def reseller_view(self, **kwargs):
        return http.request.render('website_naazme.reseller')

    @http.route('/sign-in', auth='public', website=True, methods=['GET', 'POST'])
    def sign_in_view(self, **kwargs):
        return http.request.render('website_naazme.sign-in')

    @http.route('/register', auth='public', website=True, methods=['GET', 'POST'])
    def register_view(self, **kwargs):
        return http.request.render('website_naazme.register')

    @http.route('/blog', auth='public', website=True, methods=['GET', 'POST'])
    def blog_view(self, **kwargs):
        return http.request.render('website_naazme.blog')

    @http.route('/blog-dtl', auth='public', website=True, methods=['GET', 'POST'])
    def blog_dtl_view(self, **kwargs):
        return http.request.render('website_naazme.blog-dtl')

    @http.route('/terms-dtl', auth='public', website=True, methods=['GET', 'POST'])
    def terms_view(self, **kwargs):
        return http.request.render('website_naazme.terms-dtl')

    @http.route(['/shop',
                 '/shop/page/<int:page>',
                 '/shop/category/<model("product.public.category"):category>',
                 '/shop/category/<model("product.public.category"):category>/page/<int:page>',
                 ], type='http', auth="public", website=True)
    def shop(self, **kwargs):
        response = super().shop(**kwargs)
        filtered_attributes = request.env['product.attribute'].search([
            ('visibility', '=', 'visible')
        ])
        if hasattr(response, 'qcontext'):
            response.qcontext['filtered_attributes'] = filtered_attributes
        return response




class StockController(http.Controller):
    @http.route('/get_product_stock', type='json', auth='public', methods=['POST'])
    def get_product_stock(self):
        # Try to get JSON payload
        try:
            # For newer Odoo versions (14+), use request.jsonrequest
            params = request.jsonrequest.get('params', {}) if hasattr(request, 'jsonrequest') else {}
            # Fallback for older versions or non-JSON-RPC requests
            if not params and request.httprequest.data:
                params = json.loads(request.httprequest.data.decode('utf-8')).get('params', {})
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Error decoding JSON: {e}")
            return {'error': 'Invalid JSON payload'}

        product_id = params.get('product_id')
        color_id = params.get('color_id')

        print(f"Received params: {params}")  # Debug log
        if not product_id:
            print("Error: Product ID is missing")
            return {'error': 'Product ID is required'}

        try:
            product = request.env['product.template'].sudo().browse(int(product_id))
            if not product.exists():
                print(f"Error: Product ID {product_id} not found")
                return {'error': f'Product ID {product_id} not found'}
        except ValueError:
            print(f"Error: Invalid Product ID {product_id}")
            return {'error': 'Invalid Product ID'}

        stock_data = {}
        for variant in product.product_variant_ids:
            size_value = variant.product_template_attribute_value_ids.filtered(
                lambda v: v.attribute_id.name == 'Size'
            )
            size = size_value.name if size_value else None
            color_value = variant.product_template_attribute_value_ids.filtered(
                lambda v: v.attribute_id.name == 'Color'
            )

            if size and (not color_id or (color_value and color_value.id == int(color_id))):
                size = '3XL' if size == 'XXXL' else size
                stock_qty = variant.qty_available
                stock_data[size] = int(stock_qty)

        color_name = request.env['product.template.attribute.value'].sudo().browse(int(color_id)).name if color_id else 'All'
        print(f"Stock data for product {product_id}, color {color_name}: {stock_data}")
        return stock_data

    _logger = logging.getLogger(__name__)

    @http.route('/shop/cart/custom_add', type='json', auth='public', methods=['POST'], website=True)
    def cart_custom_add(self):
        params = request.jsonrequest.get('params', {}) if hasattr(request, 'jsonrequest') else json.loads(
            request.httprequest.data.decode('utf-8')).get('params', {})
        _logger.info(f"Received params: {params}")

        product_id = params.get('product_id')
        color_quantities = params.get('color_quantities', [])
        print_positions = params.get('print_positions', {})

        print(product_id, 'hi')
        print(color_quantities, 'hi')
        print(print_positions, 'hi')

        if not product_id:
            _logger.error("Product ID is missing")
            return {'error': 'Product ID is required'}

        sale_order = request.website.sale_get_order(force_create=True)
        _logger.info(f"Sale order ID: {sale_order.id}, State: {sale_order.state}")

        # Add T-shirt
        for item in color_quantities:
            color_id = item.get('color_id')
            quantities = item.get('quantities', {})
            _logger.info(f"Processing color_id: {color_id}, quantities: {quantities}")
            if not color_id:
                continue
            for size, qty in quantities.items():
                product = request.env['product.product'].sudo().search([
                    ('product_tmpl_id', '=', int(product_id)),
                    ('product_template_attribute_value_ids', 'in', [int(color_id)]),
                    ('product_template_attribute_value_ids.name', '=', size),
                    ('product_template_attribute_value_ids.attribute_id.name', 'in', ['Size', 'Color'])
                ], limit=1)
                if not product:
                    _logger.error(f"No variant for product_id={product_id}, color_id={color_id}, size={size}")
                    continue
                _logger.info(f"Found T-shirt: {product.name}, ID: {product.id}, Price: {product.lst_price}")
                if qty > 0:
                    sale_order._cart_update(
                        product_id=product.id,
                        add_qty=qty,
                        set_qty=qty,
                        order_line_description=None
                    )

        # Add customization products
        for position, internal_ref in print_positions.items():
            _logger.info(f"Processing customization: position={position}, internal_ref={internal_ref}")
            custom_product = request.env['product.product'].sudo().search([
                ('default_code', '=', internal_ref)
            ], limit=1)
            if not custom_product:
                _logger.error(f"No product with default_code={internal_ref}")
                continue
            _logger.info(
                f"Found customization: {custom_product.name}, ID: {custom_product.id}, Price: {custom_product.lst_price}")
            sale_order._cart_update(
                product_id=custom_product.id,
                add_qty=1,
                set_qty=1,
                order_line_description=f"{position.capitalize()} Customization"
            )

        request.env.cr.commit()
        return {
            'cart_quantity': sale_order.cart_quantity,
            'amount_total': sale_order.amount_total
        }



# class WebsiteSale(http.Controller):
#     @http.route(['/shop/cart/update_json'], type='json', auth='public', methods=['POST'], website=True)
#     def cart_update_json(self):
#         params = request.jsonrequest.get('params', {}) if hasattr(request, 'jsonrequest') else json.loads(request.httprequest.data.decode('utf-8')).get('params', {})
#         product_id = params.get('product_id')
#         color_quantities = params.get('color_quantities', [])
#         print_positions = params.get('print_positions', {})
#
#         if not product_id:
#             return {'error': 'Product ID is required'}
#
#         # Define customization prices
#         customization_prices = {
#             'embroidery': 8.0,
#             'screen_printing': 5.0,
#             'digital_transfer': 10.0
#         }
#
#         sale_order = request.website.sale_get_order(force_create=True)
#         for item in color_quantities:
#             color_id = item.get('color_id')
#             quantities = item.get('quantities', {})
#             for size, qty in quantities.items():
#                 product = request.env['product.product'].sudo().search([
#                     ('product_tmpl_id', '=', int(product_id)),
#                     ('product_template_attribute_value_ids', 'in', [int(color_id)]),
#                     ('product_template_attribute_value_ids.name', '=', size),
#                     ('product_template_attribute_value_ids.attribute_id.name', 'in', ['Size', 'Color'])
#                 ], limit=1)
#                 if product and qty > 0:
#                     # Calculate extra price from customizations
#                     extra_price = 0.0
#                     description = []
#                     for position, method in print_positions.items():
#                         if method in customization_prices:
#                             extra_price += customization_prices[method]
#                             description.append(f"{position.capitalize()}: {method.replace('_', ' ').title()} (${customization_prices[method]:.2f})")
#                     # Update order line with custom price
#                     order_line = sale_order._cart_update(
#                         product_id=product.id,
#                         add_qty=qty,
#                         set_qty=qty,
#                         order_line_description='\n'.join(description) if description else None
#                     )
#                     if order_line and extra_price > 0:
#                         order_line = request.env['sale.order.line'].sudo().browse(order_line)
#                         order_line.price_unit = product.lst_price + extra_price
#         return {
#             'cart_quantity': sale_order.cart_quantity,
#             'amount_total': sale_order.amount_total
#         }

