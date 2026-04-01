# -*- coding: utf-8 -*-
# from odoo import http


# class JhonCustomUi(http.Controller):
#     @http.route('/jhon_custom_ui/jhon_custom_ui', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/jhon_custom_ui/jhon_custom_ui/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('jhon_custom_ui.listing', {
#             'root': '/jhon_custom_ui/jhon_custom_ui',
#             'objects': http.request.env['jhon_custom_ui.jhon_custom_ui'].search([]),
#         })

#     @http.route('/jhon_custom_ui/jhon_custom_ui/objects/<model("jhon_custom_ui.jhon_custom_ui"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('jhon_custom_ui.object', {
#             'object': obj
#         })

