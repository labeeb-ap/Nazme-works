# -*- coding: utf-8 -*-
# from odoo import http


# class DgzNazme(http.Controller):
#     @http.route('/dgz_nazme/dgz_nazme', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/dgz_nazme/dgz_nazme/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('dgz_nazme.listing', {
#             'root': '/dgz_nazme/dgz_nazme',
#             'objects': http.request.env['dgz_nazme.dgz_nazme'].search([]),
#         })

#     @http.route('/dgz_nazme/dgz_nazme/objects/<model("dgz_nazme.dgz_nazme"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('dgz_nazme.object', {
#             'object': obj
#         })
