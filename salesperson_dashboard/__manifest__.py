# -*- coding: utf-8 -*-
{
    'name': 'Salesperson Dashboard',
    'version': '1.0',
    'summary': 'Custom dashboard showing salesperson sales data',
    'sequence': -100,
    'description': """Dashboard to show confirmed sales order data by salesperson""",
    'category': 'Sales',
    'depends': ['sale_management', 'web','dgz_nazme'],
    'data': [
        'security/security.xml',
        'views/dashboard.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'salesperson_dashboard/static/src/css/dashboard.css',
            'salesperson_dashboard/static/src/js/salesperson_dashboard.js',
            'salesperson_dashboard/static/src/xml/salesperson_dashboard.xml',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
