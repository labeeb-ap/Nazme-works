# -*- coding: utf-8 -*-
{
    'name': "customwebsite",
    'summary': """
        Short (1 phrase/line) summary of the module's purpose, used as
        subtitle on modules listing or apps.openerp.com""",
    'description': """
        Long description of module's purpose
    """,
    'author': "My Company",
    'website': "https://www.yourcompany.com",
    'category': 'Uncategorized',
    'version': '0.1',
    'depends': ['base','website','website_sale','stock','hr','sale_management','naazme_access'],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'views/res_user.xml',
        'views/agency_registration.xml',
        'views/templates.xml',
        "views/custom_navbar.xml",
        "views/product.xml",
        "views/menu.xml",
    ],
}
