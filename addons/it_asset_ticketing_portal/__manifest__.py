{
    'name': 'IT Asset Ticketing Portal API',
    'version': '18.0.1.0.0',
    'summary': 'Public JSON API for IT helpdesk tickets',
    'category': 'IT',
    'author': 'Azvan',
    'license': 'LGPL-3',
    'depends': ['it_asset'],
    'data': [
        'data/mail_template.xml',
        'views/ticket_views.xml',
        'views/ticket_category_views.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
}
