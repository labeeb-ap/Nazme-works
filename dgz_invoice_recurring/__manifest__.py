{
    'name': 'Inovice recurring',
    'version': '16.0.1',
    'author': 'Digitz',
    'category': 'CRM',
    'website': 'https://digitztech.com/',
    'summary': 'CRM Custom task for Users',
    'depends': ['account'],
    'data': [
        'views/inovice_recurring.xml',
        'data/recurring_cron.xml',
        'data/recurring_mail.xml',
    ],
    'application': True,
    'installable': True,

}