{
    'name': 'Naazme_website',
    'author': 'Digitz/Vishnu',
    'website': 'www.odoo.com',
    'summary': 'Odoo 16 Devolopment',
    'depends': ['web', 'website','website_sale','sale'],
    'data': [
        'security/ir.model.access.csv',

        # 'views/quotation_template_inherit.xml',
        'views/homepage.xml',
        'views/about.xml',
        'views/cart_inherit.xml',
        'views/contact.xml',
        'views/header_footer.xml',
        'views/product_details.xml',
        'views/products.xml',
        'views/shop.xml',
        'views/reseller.xml',
        'views/sign_in.xml',
        'views/terms.xml',
        'views/register.xml',
        'views/blog.xml',
        'views/blog_dtl.xml',
        'views/banner.xml',

        # 'views/pdf_inherit.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'website_naazme/static/css/animate.css',
            'website_naazme/static/css/style.css',
            'website_naazme/static/js/wow.js',
            'website_naazme/static/js/test.js',
            'website_naazme/static/js/tests.js',
            'website_naazme/static/js/banner.js',
        ],
    },

}
