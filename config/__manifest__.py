# -*- coding: utf-8 -*-
{
    'name': "Config",
    'summary': "Configuration screens (menus only)",
    'description': """
Configuration user interface for the ERP.

Contains only the Config app and its menus (master data such as countries,
regions, departments, companies, and the Users screen from User Management).
All models, data and authorization records live in the General module, so
uninstalling this module only removes the Config screens; HCM, Sales and the
rest of the system keep working.
    """,
    'author': "KSI Solusi",
    'website': "https://www.ksisolusi.com",
    'category': 'Technical',
    'version': '0.1',
    'depends': ['general'],
    'data': [
        'views/menus.xml',
    ],
    'application': True,
    'license': 'LGPL-3',
}
