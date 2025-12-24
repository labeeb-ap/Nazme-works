{
    'name':'Digitz_tax_invoice_template',
    'author':'Digitz/Shibili',
    'website':'www.odoo.com',
    'summary':'Odoo 16 Devolopment',
     'depends':['sale','sale_management','purchase','stock','mrp'],
    'data':[
        'views/invoice_line_inherit.xml',
        'views/tax_invoice_report_action.xml',
        'views/tax_invoice_inherit.xml',
    ],

}