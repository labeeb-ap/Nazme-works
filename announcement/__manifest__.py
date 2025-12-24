{
    'name': 'Announcement',
    'author': "Aswin",
    'summary': 'Announcement',
    'depends': ['base', 'web','sale_management'],
    'data': [
        'views/sale_order.xml',
    ],
    'assets': {
            'web.assets_backend': [
                'announcement/static/src/js/announcement.js',
            ],
        },
}