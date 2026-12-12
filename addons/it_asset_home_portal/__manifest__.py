{
    'name': 'IT Asset Home Portal',
    'version': '18.0.1.1.0',
    'summary': 'Authenticated self-service portal for IT asset forms',
    'category': 'IT',
    'author': 'Azvan',
    'license': 'LGPL-3',
    'depends': ['it_asset'],
    'data': [
        'views/login_templates.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'it_asset_home_portal/static/src/scss/login_home.scss',
        ],
    },
    'installable': True,
    'application': False,
}
