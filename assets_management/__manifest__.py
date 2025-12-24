{
    'name': 'Assets Management',
    'author': 'Digitz/Aswin',
    'summary': 'Manage assets in a Organization',

    'depends': ['mail','base','hr','sale','website_sale'],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'data/check_in.xml',
        'data/check_out.xml',
        'data/ir_cron_data.xml',
        'data/sequence.xml',
        'data/email_template.xml',
        'views/product_category.xml',
        'views/asset_location.xml',
        'views/asset_assigned.xml',
        'views/products_management.xml',
        'views/mail_template.xml',
        'views/menu.xml',
    ],
}
