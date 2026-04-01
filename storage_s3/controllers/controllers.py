# -*- coding: utf-8 -*-
# from odoo import http


# class StorageS3(http.Controller):
#     @http.route('/storage_s3/storage_s3', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/storage_s3/storage_s3/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('storage_s3.listing', {
#             'root': '/storage_s3/storage_s3',
#             'objects': http.request.env['storage_s3.storage_s3'].search([]),
#         })

#     @http.route('/storage_s3/storage_s3/objects/<model("storage_s3.storage_s3"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('storage_s3.object', {
#             'object': obj
#         })

