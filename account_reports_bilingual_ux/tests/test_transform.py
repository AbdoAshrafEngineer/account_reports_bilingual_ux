from lxml import html as lxml_html

from odoo.tests import BaseCase, tagged

from ..lib.transform import parse_amount, transform

PAIRS = {
    'name': ('Name', 'الاسم'), 'balance': ('Balance', 'الرصيد'), 'debit': ('Debit', 'مدين'),
    'code': ('Code', 'الرمز'), 'period': ('Period', 'الفترة'), 'profit and loss': ('Profit and Loss', 'الأرباح والخسائر'),
    'income': ('Income', 'الإيرادات'),
}
NAMES = {'sales account': ('Sales Account', 'حساب المبيعات'), '500100 sales account': ('500100 Sales Account', '500100 حساب المبيعات')}


def options(**overrides):
    values = {
        'bilingual': True, 'rtl': False, 'negative_style': 'parentheses', 'hide_zero': False,
        'lookup': lambda t: PAIRS.get(t.strip().rstrip(':').strip().casefold()),
        'names': lambda t: NAMES.get(t.strip().casefold()) or PAIRS.get(t.strip().casefold()),
        'title': lambda t: ('Statement of Profit or Loss', 'قائمة الربح أو الخسارة') if 'profit' in t.casefold() else None,
        'decimal_point': '.', 'thousands_sep': ',', 'excel': False,
    }
    values.update(overrides)
    return values


REPORT = """<!DOCTYPE html><html><body><div class="article"><div class="page o_om_report">
<h2>Profit and Loss</h2>
<div id="informations"><div class="col"><strong>Period:</strong><div>01/01/2026 - 30/11/2026</div></div></div>
<table><thead><tr><th>Name</th><th class="text-end">Balance</th></tr></thead><tbody>
<tr><td><span style="color: white;">..</span><span style="font-weight: bold;">Income</span></td>
    <td class="text-end"><span><span class="oe_currency_value">1,000.00</span> SR</span></td></tr>
<tr><td><span style="color: white;">....</span><span>500100 Sales Account</span></td>
    <td class="text-end"><span><span class="oe_currency_value">-1,250.50</span> SR</span></td></tr>
<tr><td><span style="color: white;">....</span><span>500200 Other</span></td>
    <td class="text-end"><span><span class="oe_currency_value">0.00</span> SR</span></td></tr>
</tbody></table></div></div>
<div class="footer"><div dir="rtl" lang="ar"> طريق الملك فهد، الرياض 12271 <br/>السعودية </div></div>
</body></html>"""


@tagged('post_install', '-at_install')
class TestTransform(BaseCase):

    def _doc(self, **overrides):
        return lxml_html.document_fromstring(transform(REPORT, options(**overrides)))

    def test_parse_amount(self):
        self.assertEqual(parse_amount('-1,250.50 SR'), -1250.5)
        self.assertEqual(parse_amount('(1,250.50)'), -1250.5)
        self.assertEqual(parse_amount('SR 1,250.50'), 1250.5)
        self.assertEqual(parse_amount('1.250,50 €', ',', '.'), 1250.5)
        self.assertIsNone(parse_amount('Sales Account'))
        self.assertEqual(parse_amount('(12,570.00 SR)'), -12570.0)
        self.assertEqual(parse_amount('484,526.40 ر.س'), 484526.4)
        self.assertEqual(parse_amount('-$500.00'), -500.0)
        self.assertEqual(parse_amount('- 1,250.00 SR'), -1250.0)
        self.assertEqual(parse_amount('(4.1 %)'), -4.1)
        for text in ('01/01/2026', '2026-11-15', 'STJ/2026/12/0001', '12:30', 'INV/2026/00042'):
            self.assertIsNone(parse_amount(text), text)
        self.assertIsNone(parse_amount('01/01/2026 - 30/11/2026 and more text here'))

    def test_negative_in_parentheses(self):
        cell = self._doc().xpath('//tbody/tr[2]/td[contains(@class, "rux-num")]')[0]
        self.assertEqual(cell.text_content().strip(), '(1,250.50 SR)')
        self.assertIn('rux-neg', cell.get('class'))

    def test_negative_minus_and_red(self):
        cell = self._doc(negative_style='minus').xpath('//tbody/tr[2]/td[contains(@class, "rux-num")]')[0]
        self.assertEqual(cell.text_content().strip(), '-1,250.50 SR')
        cell = self._doc(negative_style='red').xpath('//tbody/tr[2]/td[contains(@class, "rux-num")]')[0]
        self.assertIn('rux-neg-red', cell.get('class'))
        self.assertIn('-1,250.50', cell.text_content())

    def test_bilingual_headers_title_and_labels(self):
        doc = self._doc()
        th = doc.xpath('//thead//th[contains(@class, "rux-bi")]')
        self.assertTrue(any(t.xpath('.//span[@class="rux-ar"]')[0].text == 'الرصيد' for t in th))
        title = doc.xpath('//h2')[0]
        self.assertEqual(title.xpath('.//span[@class="rux-en"]')[0].text, 'Statement of Profit or Loss')
        self.assertEqual(title.xpath('.//span[@class="rux-ar"]')[0].text, 'قائمة الربح أو الخسارة')
        self.assertIn('الفترة', doc.xpath('//*[@id="informations"]//strong')[0].text_content())

    def test_code_column_and_arabic_column(self):
        doc = self._doc()
        row = doc.xpath('//tbody/tr')[1]
        self.assertEqual(row.xpath('./td[@class="rux-code"]')[0].text, '500100')
        self.assertIn('Sales Account', row.xpath('./td')[1].text_content())
        self.assertNotIn('500100', row.xpath('./td')[1].text_content())
        self.assertEqual(row.xpath('./td[contains(@class, "rux-ar-col")]')[0].text, 'حساب المبيعات')
        # the white dots of the indentation became a level class
        self.assertFalse(doc.xpath('//span[contains(@style, "color: white")]'))
        self.assertTrue(doc.xpath('//td[contains(@class, "rux-lvl-2")]'))

    def test_hide_zero_lines(self):
        self.assertEqual(len(self._doc().xpath('//tbody/tr')), 3)
        self.assertEqual(len(self._doc(hide_zero=True).xpath('//tbody/tr')), 2)

    def test_not_bilingual(self):
        doc = self._doc(bilingual=False)
        self.assertFalse(doc.xpath('//*[contains(@class, "rux-ar-col")]'))
        self.assertFalse(doc.xpath('//*[contains(@class, "rux-bi")]'))
        self.assertTrue(doc.xpath('//td[contains(@class, "rux-num")]'))

    def test_arabic_report(self):
        """Printed in Arabic without the bilingual layout: the English labels left by Odoo Mates are translated."""
        doc = self._doc(bilingual=False, rtl=True)
        self.assertEqual(doc.xpath('//thead//th')[-1].text, 'الرصيد')
        self.assertIn('rux-rtl', doc.xpath('//*[contains(@class, "o_om_report")]')[0].get('class'))

    def test_digits_isolated_and_spaces_trimmed_in_arabic_text(self):
        doc = self._doc()
        block = doc.xpath('//div[@class="footer"]/div')[0]
        span = block.xpath('.//span[@class="rux-ltr"]')[0]
        self.assertEqual(span.text, '12271')
        self.assertEqual(span.get('dir'), 'ltr')
        self.assertEqual(block.text, 'طريق الملك فهد، الرياض ')
        self.assertFalse((span.tail or '').strip(' ') != (span.tail or '').strip())

    def test_excel_mode(self):
        doc = self._doc(excel=True, negative_style='minus')
        th = [t.text_content() for t in doc.xpath('//thead//th')]
        self.assertIn('Balance / الرصيد', th)
        self.assertIn('-1,250.50', doc.xpath('//tbody/tr[2]/td[contains(@class, "rux-num")]')[0].text_content())

    def test_untouched_html(self):
        html = '<html><body><p>Invoice -100.00</p></body></html>'
        self.assertEqual(transform(html, options()), html)
