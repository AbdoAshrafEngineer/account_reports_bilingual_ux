{
    'name': 'Bilingual Enterprise-Style Reports for Odoo Mates Accounting',
    'version': '20.0.1.0.2',
    'summary': 'Arabic/English letterhead, IFRS titles, parentheses negatives, Hijri dates, signatures, '
               'RTL fixes, compact filter bar and styled Excel for the Odoo Mates accounting reports',
    'description': """
Bilingual (Arabic / English), audit-ready look for the Odoo Mates accounting reports on Odoo 20
Community: PDF statements and ledgers, on-screen dynamic reports and Excel exports, with
right-to-left fixes for Arabic. See the module page for the details.
""",
    'category': 'Accounting/Accounting',
    'author': 'Abdelrahman Ashraf',
    'maintainer': 'Abdelrahman Ashraf',
    'website': 'https://github.com/AbdoAshrafEngineer',
    'license': 'LGPL-3',
    'depends': ['accounting_pdf_reports', 'om_report_engine'],
    'data': [
        'views/res_config_settings_views.xml',
        'views/report_wizard_views.xml',
        'report/report_layout.xml',
        'report/report_templates.xml',
    ],
    'assets': {
        'web.report_assets_common': [
            'account_reports_bilingual_ux/static/src/report/report_theme.scss',
        ],
        'web.assets_backend': [
            'account_reports_bilingual_ux/static/src/screen/screen_theme.scss',
            'account_reports_bilingual_ux/static/src/screen/format_patch.js',
        ],
    },
    'images': ['static/description/banner.png'],
    'installable': True,
    'application': False,
}
