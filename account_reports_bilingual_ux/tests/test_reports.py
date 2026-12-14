from datetime import date

from lxml import html as lxml_html

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import HttpCase, new_test_user, tagged

YEAR = dict(date_from=date(2026, 1, 1), date_to=date(2026, 12, 31))


@tagged('post_install', '-at_install')
class TestBilingualReports(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['res.lang']._activate_lang('ar_001')
        cls.env['ir.module.module']._load_module_terms(
            ['accounting_pdf_reports', 'account_reports_bilingual_ux'], ['ar_001'], overwrite=True)
        cls.company = cls.env.company
        cls.company.write({
            'vat': '310123456700003', 'rux_cr_number': '1010123456', 'rux_arabic_name': 'شركة الاختبار',
            'rux_prepared_by': 'Sara', 'rux_bilingual': True, 'rux_ifrs_labels': True, 'rux_negative_style': 'parentheses',
        })
        # an income, an expense bigger than the income (a loss), so there are negatives
        income = cls.company_data['default_account_revenue']
        expense = cls.company_data['default_account_expense']
        income.update_field_translations('name', {'en_US': 'Product Sales', 'ar_001': 'إيرادات المبيعات'})
        cls.env['account.move'].create({
            'move_type': 'entry', 'date': date(2026, 3, 1), 'journal_id': cls.company_data['default_journal_misc'].id,
            'line_ids': [(0, 0, {'account_id': income.id, 'credit': 1000.0}),
                         (0, 0, {'account_id': expense.id, 'debit': 1500.0}),
                         (0, 0, {'account_id': cls.company_data['default_account_receivable'].id, 'credit': 500.0,
                                 'partner_id': cls.partner_a.id})],
        }).action_post()
        cls.pl = cls.env.ref('accounting_pdf_reports.account_financial_report_profitandloss0', raise_if_not_found=False) \
            or cls.env['account.financial.report'].search([('parent_id', '=', False)], limit=1)
        cls.accountant = new_test_user(
            cls.env, login='rux_accountant', groups='base.group_user,account.group_account_user',
            company_id=cls.company.id, company_ids=[(6, 0, cls.company.ids)])
        cls.auditor = new_test_user(
            cls.env, login='rux_auditor', groups='base.group_user,account.group_account_readonly',
            company_id=cls.company.id, company_ids=[(6, 0, cls.company.ids)])

    def _html(self, model, vals, user=None, lang='en_US'):
        env = self.env(user=user or self.env.user, context=dict(self.env.context, lang=lang))
        wizard = env[model].with_context(active_model=model).create(vals)
        wizard = wizard.with_context(active_model=model, active_id=wizard.id, active_ids=wizard.ids)
        action = wizard.check_report()
        html, _ = env['ir.actions.report'].with_context(
            active_model=model, active_id=wizard.id, active_ids=wizard.ids,
        )._render_qweb_html(action['report_name'], wizard.ids, data=action['data'])
        return lxml_html.document_fromstring(html.decode() if isinstance(html, bytes) else html)

    def test_profit_and_loss(self):
        doc = self._html('accounting.report', dict(account_report_id=self.pl.id, **YEAR), user=self.accountant)
        # letterhead: both names, VAT and CR
        letterhead = doc.xpath('//div[hasclass("rux-letterhead")]')[0].text_content()
        for text in (self.company.name, 'شركة الاختبار', '310123456700003', '1010123456'):
            self.assertIn(text, letterhead)
        # IFRS title in English and Arabic
        title = doc.xpath('//h2[hasclass("rux-title")]')[0]
        self.assertIn('Statement of Profit or Loss', title.text_content())
        self.assertIn('قائمة الربح أو الخسارة', title.text_content())
        # the net result line: a loss, in parentheses
        net = doc.xpath('//tr[hasclass("rux-net")]')[0]
        self.assertIn('Net Loss', net.text_content())
        self.assertTrue(any(c.text_content().strip().startswith('(') for c in net.xpath('./td[hasclass("rux-num")]')))
        # the Arabic name of the account in the description column
        self.assertIn('إيرادات المبيعات', ' '.join(c.text_content() for c in doc.xpath('//td[hasclass("rux-ar-col")]')))
        # signatures and footer
        self.assertTrue(doc.xpath('//div[hasclass("rux-signatures")]'))
        self.assertIn('Sara', doc.xpath('//div[hasclass("rux-signatures")]')[0].text_content())
        self.assertTrue(doc.xpath('//div[hasclass("rux-footer")]//span[hasclass("topage")]'))

    def test_comparison_columns(self):
        doc = self._html('accounting.report', dict(
            account_report_id=self.pl.id, **YEAR, enable_filter=True, filter_cmp='filter_date',
            date_from_cmp=date(2025, 1, 1), date_to_cmp=date(2025, 12, 31), label_filter='2025'))
        headers = ' '.join(th.text_content() for th in doc.xpath('//thead//th'))
        self.assertIn('Variance', headers)
        self.assertIn('الفرق', headers)

    def test_all_reports_render_for_an_auditor(self):
        """Every Odoo Mates report renders in the bilingual layout for a read-only accountant."""
        reports = [
            ('account.balance.report', dict(YEAR)),
            ('account.report.general.ledger', dict(YEAR)),
            ('account.report.partner.ledger', dict(YEAR)),
            ('account.aged.trial.balance', dict(date_from=date(2026, 12, 31), result_selection='customer', period_length=30)),
            ('account.cash.flow.report', dict(YEAR)),
            ('account.tax.report.wizard', dict(YEAR)),
            ('account.annual.report', dict(YEAR, compare_previous_year=True, include_key_figures=True)),
        ]
        for model, vals in reports:
            with self.subTest(model=model):
                doc = self._html(model, vals, user=self.auditor)
                self.assertTrue(doc.xpath('//*[hasclass("rux-report")]'), model)
                self.assertTrue(doc.xpath('//div[hasclass("rux-footer")]'), model)
                self.assertTrue(doc.xpath('//*[hasclass("rux-bi")]'), model)

    def test_arabic_user_gets_the_same_bilingual_layout(self):
        doc = self._html('accounting.report', dict(account_report_id=self.pl.id, **YEAR), lang='ar_001')
        report = doc.xpath('//*[hasclass("rux-report")]')[0]
        self.assertEqual(report.get('dir'), 'ltr')
        self.assertIn('Statement of Profit or Loss', doc.xpath('//h2')[0].text_content())

    def test_arabic_only_report(self):
        self.company.rux_bilingual = False
        doc = self._html('account.balance.report', dict(YEAR), lang='ar_001')
        report = doc.xpath('//*[hasclass("rux-report")]')[0]
        self.assertIn('rux-rtl', report.get('class'))
        self.assertFalse(doc.xpath('//td[hasclass("rux-ar-col")]'))
        # the letterhead is in Arabic
        self.assertIn('شركة الاختبار', doc.xpath('//div[hasclass("rux-letterhead")]')[0].text_content())

    def test_hide_zero_lines(self):
        shown = self._html('account.balance.report', dict(YEAR))
        hidden = self._html('account.balance.report', dict(YEAR, rux_hide_zero_lines=True))
        self.assertLessEqual(len(hidden.xpath('//tbody/tr')), len(shown.xpath('//tbody/tr')))
        for row in hidden.xpath('//table//tbody/tr[not(hasclass("o_om_total"))]'):
            amounts = [c.text_content() for c in row.xpath('./td[hasclass("rux-num")]')]
            if amounts:
                self.assertFalse(all(a.strip().strip('()').split(' ')[0] in ('0.00', '-0.00') for a in amounts))

    def test_settings(self):
        settings = self.env['res.config.settings'].create({'rux_negative_style': 'red', 'rux_hijri': False})
        settings.execute()
        self.assertEqual(self.company.rux_negative_style, 'red')
        self.assertFalse(self.company.rux_hijri)


@tagged('post_install', '-at_install')
class TestBilingualPdf(HttpCase):
    """The full PDF chain: layout, report assets served over HTTP, transform, wkhtmltopdf."""

    def test_pdf_renders(self):
        env = self.env(context=dict(self.env.context, lang='en_US', force_report_rendering=True))
        wizard = env['account.balance.report'].with_context(active_model='account.balance.report').create(dict(YEAR))
        wizard = wizard.with_context(active_model='account.balance.report', active_id=wizard.id, active_ids=wizard.ids)
        action = wizard.check_report()
        pdf, kind = env['ir.actions.report'].with_context(
            force_report_rendering=True, active_model='account.balance.report',
            active_id=wizard.id, active_ids=wizard.ids,
        )._render_qweb_pdf(action['report_name'], wizard.ids, data=action['data'])
        self.assertEqual(kind, 'pdf')
        self.assertTrue(pdf.startswith(b'%PDF'))
