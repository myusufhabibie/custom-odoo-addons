# -*- coding: utf-8 -*-
{
    'name': "jhon_custom_ui",

    'summary': "Custom UI for Odoo",

    'description': "Jhon Joseph Custom UI for Odoo",

    'author': "Jhon Joseph",
    'website': "joniquestnew@gmail.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['web'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'views/views.xml',
        'views/templates.xml',
        # 'views/user_menu_patch_views.xml',
    ],
    'assets': {
        'web.assets_backend' : [
            "jhon_custom_ui/static/css/required_star.css",
            "jhon_custom_ui/static/css/expand_username_navbar.css",
            "jhon_custom_ui/static/css/breadcrumb_wrap.css",
            "jhon_custom_ui/static/css/hide_popover_menu.scss",

            # "jhon_custom_ui/static/src/js/just_loader.js",

            # "jhon_custom_ui/static/src/js/user_menu_patch.js",

            # "jhon_custom_ui/static/flexible_field/flexible_field_template.xml",
            # "jhon_custom_ui/static/flexible_field/flexible_field.js",
        ]
    }
    # only loaded in demonstration mode
#     'demo': [
#         'demo/demo.xml',
#     ],
}

