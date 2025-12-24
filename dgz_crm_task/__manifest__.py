{
    'name': 'CRM TASK',
    'version': '16.0.1',
    'author': 'Digitz',
    'category': 'CRM',
    'website': 'https://digitztech.com/',
    'summary': 'CRM Custom task for Users',
    'depends': ['crm'],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'data/email_template.xml',
        'data/cron.xml',
        'views/task.xml',
        'views/custom_task.xml',
        'wizard/task_wizard.xml',
    ],
    'application': True,
    'installable': True,

}