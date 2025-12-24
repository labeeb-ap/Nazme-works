{
    'name': 'admin_mail',
    'depends': ['sale', 'mail', 'crm', 'base', 'crm','web'],
    'data': [
        # 'reports/report_action.xml',
        # 'reports/salesperson_pdf_report.xml',
        'views/cron_function.xml',
        'data/admin_template.xml',
    ],

}
