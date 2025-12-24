{
    'name': 'Inovice payment term recurring',
    'version': '16.0.1',
    'author': 'Digitz',
    'category': 'CRM',
    'website': 'https://digitztech.com/',
    'summary': 'CRM Custom task for Users',
    'depends': ['account'],
    'data': [
        'views/payment_term.xml',
        'data/cron.xml',
        'data/email_template.xml',
    ],
    'application': True,
    'installable': True,

}