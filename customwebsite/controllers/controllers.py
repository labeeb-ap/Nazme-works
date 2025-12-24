# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request
from odoo.exceptions import ValidationError
import re
from markupsafe import escape

from odoo.addons.website_sale.controllers.main import WebsiteSale

class CustomWebsite(http.Controller):

    @http.route('/registration', type='http', auth='public', website=True)
    def registration_form(self, **kw):
        """ Render the registration form """
        return request.render('customwebsite.registration_template')

    @http.route('/submit_registration', type='http', auth='public', website=True, methods=['POST'])
    def submit_registration(self, **post):
        """ Handle form submission with validation """

        # Sanitize inputs to prevent XSS
        company_name = escape(post.get('company_name', '').strip())
        contact_name = escape(post.get('contact_name', '').strip())
        email = escape(post.get('email', '').strip())
        contact_number = escape(post.get('contact_number', '').strip())
        company_address = escape(post.get('company_address', '').strip())

        # Validation
        if not all([company_name, contact_name, email, contact_number, company_address]):
            return request.render('customwebsite.registration_template', {
                'error': "All fields are required."
            })

        if not re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', email):
            return request.render('customwebsite.registration_template', {
                'error': "Invalid email format."
            })

        if not contact_number.isdigit() or not (8 <= len(contact_number) <= 15):
            return request.render('customwebsite.registration_template', {
                'error': "Contact number must be 8-15 digits long."
            })

        request.env['agency.registration'].sudo().create({
            'name': contact_name,
            'company_name': company_name,
            'email': email,
            'contact_number': contact_number,
            'company_address': company_address,
        })
        return request.render('customwebsite.thank_you_template')

class CustomWebsiteSale(WebsiteSale):

    @http.route(['/shop/<model("product.template"):product>'], type='http', auth="public", website=True, sitemap=True)
    def product(self, product, category='', search='', **kwargs):
        if request.env.user.has_group('customwebsite.group_administrator'):
            return super(CustomWebsiteSale, self).product(product, category=category, search=search, **kwargs)
        else:
            return request.redirect('/shop')