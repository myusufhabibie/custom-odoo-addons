# -*- coding: utf-8 -*-
{
    'name': "Storage S3",

    'summary': "Make storage of attachments using Amazon S3 or compatible services",

    'description': "Make storage of attachments using Amazon S3 or compatible services",

    'author': "Jhon Joseph Abie",
    'website': "joniquestnew@gmail.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['base'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'views/views.xml',
        'views/templates.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}

