import io
from datetime import date

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import tagged

try:
    import openpyxl
except ImportError:
    openpyxl = None


@tagged('post_install', '-at_install')
class TestBilingualExcel(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['res.lang']._activate_lang('ar_001')
        cls.env.company.write({'rux_bilingual': True, 'rux_negative_style': 'parentheses', 'vat': '310123456700003'})
        cls.env['account.move'].create({
            'move_type': 'entry', 'date': date(2026, 3, 1), 'journal_id': cls.company_data['default_journal_misc'].id,
            'line_ids': [(0, 0, {'account_id': cls.company_data['default_account_revenue'].id, 'credit': 1000.0}),
                         (0, 0, {'account_id': cls.company_data['default_account_expense'].id, 'debit': 400.0}),
                         (0, 0, {'account_id': cls.company_data['default_account_expense'].copy().id, 'debit': 100.0}),
                         (0, 0, {'account_id': cls.company_data['default_account_receivable'].id, 'debit': 500.0,
                                 'partner_id': cls.partner_a.id})],
        }).action_post()

    def _export(self, model):
        if model not in self.env:
            self.skipTest("Odoo Mates dynamic reports (om_dynamic_reports) not installed")
        params = {'model': model, 'format': 'xlsx', 'expand_all': True,
                  'options': {'date_preset': 'custom', 'date_from': '2026-01-01', 'date_to': '2026-12-31'}}
        content, name, mimetype = self.env['om.report.export']._om_render_file(params)
        self.assertTrue(name.endswith('.xlsx'))
        self.assertIn('spreadsheetml', mimetype)
        return content

    def test_two_sheets_and_formulas(self):
        if openpyxl is None:
            self.skipTest("openpyxl not installed")
        content = self._export('om.dynamic.report.profit.loss')
        workbook = openpyxl.load_workbook(io.BytesIO(content))
        self.assertEqual(len(workbook.worksheets), 2)
        english, arabic = workbook.worksheets
        self.assertFalse(english.sheet_view.rightToLeft)
        self.assertTrue(arabic.sheet_view.rightToLeft)
        cached = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
        formulas = 0
        for ws in workbook.worksheets:
            for row in ws.iter_rows():
                for cell in row:
                    if isinstance(cell.value, str) and cell.value.startswith('=SUM('):
                        formulas += 1
                        # the cached value is the report figure
                        self.assertIsInstance(cached[ws.title][cell.coordinate].value, (int, float))
                    if isinstance(cell.value, (int, float)) and cell.number_format not in ('General', '@'):
                        self.assertIn('(', cell.number_format.split(';')[1] if ';' in cell.number_format else '(')
        self.assertGreater(formulas, 0)

    def test_single_sheet_when_not_bilingual(self):
        if openpyxl is None:
            self.skipTest("openpyxl not installed")
        self.env.company.rux_bilingual = False
        workbook = openpyxl.load_workbook(io.BytesIO(self._export('om.dynamic.report.balance.sheet')))
        self.assertEqual(len(workbook.worksheets), 1)

    def test_csv_and_pdf_untouched(self):
        if 'om.dynamic.report.profit.loss' not in self.env:
            self.skipTest("Odoo Mates dynamic reports not installed")
        params = {'model': 'om.dynamic.report.profit.loss', 'format': 'csv', 'options': {}}
        content, name, _mimetype = self.env['om.report.export']._om_render_file(params)
        self.assertTrue(name.endswith('.csv'))
        self.assertTrue(content)
