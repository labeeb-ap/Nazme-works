{
    'name': 'Sales Commission Management',
    'version': '16.0.1.0.0',
    'summary': 'Manage sales targets and commissions for salespersons',
    'category': 'Sales',
    'author': 'Shibili',
    'depends': ['base', 'sale', 'account'],
    'data': [
        'data/data.xml',
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/sale_commision.xml',
        'views/menu.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
