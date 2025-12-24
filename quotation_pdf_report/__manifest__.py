{
    'name': 'dgz_quotation_template',
    'author': 'Digitz/Shibili',
    'website': 'www.odoo.com',
    'summary': 'Odoo 16 Devolopment',
    'depends': ['sale', 'sale_management', 'purchase', 'stock', 'mrp'],
    'data': [
        'views/sale_order_line_inherit.xml',
        'views/extra_information.xml',
        'views/Quotation_invoice_report_action.xml',
        'views/report_quotation_sales_template.xml',
    ],

}
