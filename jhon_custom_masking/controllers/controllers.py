# -*- coding: utf-8 -*-
# from odoo import http


# class JhonCustomMasking(http.Controller):
#     @http.route('/jhon_custom_masking/jhon_custom_masking', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/jhon_custom_masking/jhon_custom_masking/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('jhon_custom_masking.listing', {
#             'root': '/jhon_custom_masking/jhon_custom_masking',
#             'objects': http.request.env['jhon_custom_masking.jhon_custom_masking'].search([]),
#         })

#     @http.route('/jhon_custom_masking/jhon_custom_masking/objects/<model("jhon_custom_masking.jhon_custom_masking"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('jhon_custom_masking.object', {
#             'object': obj
#         })

