# -*- coding: utf-8 -*-
{
    'name': "Project Task",
    'version': '16.0.1',
    'author': 'Digitz',
    'summary': "",
    'depends': ['base', 'mail', 'project', 'hr_timesheet', 'account', 'sale_management', 'hr_attendance',
                'hr_holidays'],
    'data': [
        'security/ir.model.access.csv',
        'views/project.xml',
        # 'views/project_project.xml'
    ],
    'instalable': True,
    'application': True,
    'assets': {'web.assets_backend': [
        'project_task/static/src/xml/systray.xml',
        'project_task/static/src/css/nav.scss',
        'project_task/static/src/js/systray.js',

    ]
    },
}
