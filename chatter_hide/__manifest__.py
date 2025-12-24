{
    'name': 'Hide Chatter',
    'author': 'Digitz/Shibili',
    'website': 'www.odoo.com',
    'summary': 'Odoo 16 Devolopment',
    'depends': ['sale', 'sale_management','base'],
    'assets': {
        'web.assets_backend': [
            'chatter_hide/static/src/js/form_view_button.js',
            'chatter_hide/static/src/xml/form_view_button.xml',
        ]
    }
}
