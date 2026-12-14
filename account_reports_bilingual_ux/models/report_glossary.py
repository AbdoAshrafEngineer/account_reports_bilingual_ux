import re

from odoo import api, models
from odoo.tools.translate import xml_translate

# English -> Arabic. Accounting terms as used in Saudi financial statements (SOCPA / IFRS).
GLOSSARY = {
    'Name': 'الاسم', 'Account': 'الحساب', 'Accounts': 'الحسابات', 'Code': 'الرمز',
    'Description': 'البيان', 'Label': 'البيان', 'Debit': 'مدين', 'Credit': 'دائن',
    'Balance': 'الرصيد', 'Initial Balance': 'الرصيد الافتتاحي', 'Opening Balance': 'الرصيد الافتتاحي',
    'End Balance': 'الرصيد الختامي', 'Ending Balance': 'الرصيد الختامي', 'Closing Balance': 'الرصيد الختامي',
    'Date': 'التاريخ', 'JRNL': 'اليومية', 'Journal': 'اليومية', 'Journals': 'دفاتر اليومية',
    'Journals:': 'دفاتر اليومية', 'Partner': 'الشريك', 'Partners': 'الشركاء', 'Ref': 'المرجع',
    'Reference': 'المرجع', 'Move': 'القيد', 'Entry': 'القيد', 'Entries': 'القيود',
    'Entry Label': 'بيان القيد', 'Currency': 'العملة', 'Amount Currency': 'المبلغ بالعملة',
    'Amount': 'المبلغ', 'Period': 'الفترة', 'Date:': 'التاريخ', 'Target Moves': 'القيود المستهدفة',
    'All Posted Entries': 'جميع القيود المرحّلة', 'All Entries': 'جميع القيود',
    'Display Account': 'عرض الحسابات', 'With movements': 'الحسابات ذات الحركة',
    'All accounts': 'جميع الحسابات', 'With balance is not equal to 0': 'الحسابات ذات الرصيد',
    'Sorted By': 'مرتبة حسب', 'Total': 'الإجمالي', 'Totals': 'الإجماليات', 'Net': 'الصافي',
    'Tax': 'الضريبة', 'Taxes': 'الضرائب', 'Base': 'المبلغ الخاضع', 'Base Amount': 'المبلغ الخاضع',
    'Tax Amount': 'مبلغ الضريبة', 'Sale': 'المبيعات', 'Sales': 'المبيعات', 'Purchase': 'المشتريات',
    'Purchases': 'المشتريات', 'Not due': 'غير مستحق', 'Not Due': 'غير مستحق', 'Older': 'أقدم',
    'Variance': 'الفرق', 'Variation': 'الفرق', '%': '%', 'Var. %': 'نسبة التغير',
    'Net Profit': 'صافي الربح', 'Net Loss': 'صافي الخسارة', 'Profit': 'الربح', 'Loss': 'الخسارة',
    'Income': 'الإيرادات', 'Revenue': 'الإيرادات', 'Expense': 'المصروفات', 'Liabilities and Equity': 'الالتزامات وحقوق الملكية',
    'Capital and Reserves': 'رأس المال والاحتياطيات', 'Previous Years Unallocated Earnings': 'أرباح السنوات السابقة غير الموزعة',
    'Current Year Unallocated Earnings': 'أرباح السنة الحالية غير الموزعة', 'Other Income': 'إيرادات أخرى',
    'Cost of Revenue': 'تكلفة الإيرادات', 'Depreciation': 'الاستهلاك', 'Gross Profit': 'مجمل الربح', 'Operating Income': 'الدخل التشغيلي', 'Expenses': 'المصروفات',
    'Assets': 'الأصول', 'Liabilities': 'الالتزامات', 'Equity': 'حقوق الملكية',
    'Liability': 'الالتزامات', 'Profit (Loss) to report': 'الربح (الخسارة) المرحّل',
    'Contents': 'المحتويات', 'Key Figures': 'المؤشرات الرئيسية', 'Approval': 'الاعتماد',
    'Result for the period': 'نتيجة الفترة', 'Total assets': 'إجمالي الأصول', 'Notes': 'الإيضاحات',
    'Cash at the beginning of the period': 'النقد في بداية الفترة',
    'Cash at the end of the period': 'النقد في نهاية الفترة',
    'Operating activities': 'الأنشطة التشغيلية', 'Investing activities': 'الأنشطة الاستثمارية',
    'Financing activities': 'الأنشطة التمويلية', 'Net change in cash': 'صافي التغير في النقد',
    'Receivable Accounts': 'حسابات المدينين', 'Payable Accounts': 'حسابات الدائنين',
    'Receivable and Payable Accounts': 'حسابات المدينين والدائنين', 'Start Date': 'تاريخ البداية',
    'Period Length (days)': 'طول الفترة (أيام)', 'Partner\'s': 'الشريك', 'Company': 'الشركة',
    'Companies': 'الشركات', 'Prepared by': 'أعدّه', 'Reviewed by': 'راجعه', 'Approved by': 'اعتمده',
    'Signature': 'التوقيع', 'Page': 'صفحة', 'of': 'من', 'Printed by': 'طُبع بواسطة',
    'Printed on': 'تاريخ الطباعة', 'VAT': 'الرقم الضريبي', 'CR': 'السجل التجاري',
    'Filters': 'عوامل التصفية', 'Comparison': 'المقارنة', 'Sequence': 'التسلسل',
    'Communication': 'البيان', 'Matching Number': 'رقم المطابقة', 'Due Date': 'تاريخ الاستحقاق',
    'Invoices': 'الفواتير', 'Payments': 'المدفوعات', 'Opening': 'الافتتاحي',
}

# Statement titles: (Odoo Mates title) -> (IFRS title, Arabic)
IFRS_TITLES = {
    'Balance Sheet': ('Statement of Financial Position', 'قائمة المركز المالي'),
    'Profit and Loss': ('Statement of Profit or Loss', 'قائمة الربح أو الخسارة'),
    'Profit and Loss Statement': ('Statement of Profit or Loss', 'قائمة الربح أو الخسارة'),
    'Cash Flow Statement': ('Statement of Cash Flows', 'قائمة التدفقات النقدية'),
    'Cash Flow': ('Statement of Cash Flows', 'قائمة التدفقات النقدية'),
}
TITLES = {
    'Balance Sheet': 'الميزانية العمومية', 'Profit and Loss': 'الأرباح والخسائر',
    'Cash Flow Statement': 'قائمة التدفقات النقدية', 'Trial Balance': 'ميزان المراجعة',
    'General Ledger': 'دفتر الأستاذ العام', 'Partner Ledger': 'دفتر أستاذ الشركاء',
    'Aged Partner Balance': 'أعمار الذمم', 'Aged Receivable': 'أعمار الذمم المدينة',
    'Aged Payable': 'أعمار الذمم الدائنة', 'Tax Report': 'تقرير الضريبة',
    'Tax Report by Tax Grid': 'تقرير الضريبة حسب الخانات', 'Journals Audit': 'تدقيق دفاتر اليومية',
    'Annual Report': 'التقرير السنوي', 'Financial Report': 'التقرير المالي',
    'Day Book': 'دفتر اليومية العامة', 'Cash Book': 'دفتر النقدية', 'Bank Book': 'دفتر البنك',
}


def norm(text):
    return re.sub(r'\s+', ' ', (text or '').replace('\xa0', ' ')).strip().rstrip(':').strip().casefold()


class RuxReportGlossary(models.AbstractModel):
    _name = 'rux.report.glossary'
    _description = "Bilingual Report Glossary"

    @api.model
    def _arabic_lang(self):
        langs = self.env['res.lang'].search([('active', '=', True), ('code', '=like', 'ar%')]).mapped('code')
        return 'ar_001' if 'ar_001' in langs else (langs[0] if langs else False)

    @api.model
    @api.ormcache('lang', 'tuple(modules)')
    def _template_terms(self, lang, modules):
        """{english term: arabic term} of the report templates of modules, taken from their own
        translations (the terms of a template come in the same order in every language)."""
        pairs = {}
        views = self.env['ir.ui.view'].sudo().search([('type', '=', 'qweb'), ('key', '!=', False)])
        views = views.filtered(lambda v: v.key.split('.')[0] in modules)
        for view in views:
            en_terms, ar_terms = [], []
            xml_translate(lambda t: en_terms.append(t) or t, view.with_context(lang='en_US').arch_db or '')
            xml_translate(lambda t: ar_terms.append(t) or t, view.with_context(lang=lang).arch_db or '')
            if len(en_terms) != len(ar_terms):
                continue
            for en, ar in zip(en_terms, ar_terms):
                en_text = re.sub(r'<[^>]+>', '', en).strip()
                ar_text = re.sub(r'<[^>]+>', '', ar).strip()
                if en_text and ar_text and en_text != ar_text and len(en_text) < 80:
                    pairs.setdefault(en_text, ar_text)
        return pairs

    @api.model
    def _build(self, company):
        """(lookup, names, title) for the reports of company."""
        lang = self._arabic_lang()
        terms = {}

        def add(store, en, ar):
            if en and ar:
                store.setdefault(norm(en), (en, ar))
                store.setdefault(norm(ar), (en, ar))

        if lang:
            for en, ar in self._template_terms(lang, ('accounting_pdf_reports', 'web')).items():
                add(terms, en.rstrip(':').strip(), ar.rstrip(':').strip())
        for en, ar in GLOSSARY.items():  # ours win over the generic ones
            key = norm(en)
            terms[key] = (en.rstrip(':'), ar)
            terms[norm(ar)] = (en.rstrip(':'), ar)
        for en, ar in TITLES.items():
            add(terms, en, ar)

        names = {}
        if lang:
            Account = self.env['account.account'].sudo().with_company(company)
            accounts = Account.search([('company_ids', 'in', (company | company.parent_ids).ids)])
            ar_names = {a.id: a.name for a in accounts.with_context(lang=lang)}
            for account in accounts.with_context(lang='en_US'):
                en, ar = account.name, ar_names.get(account.id)
                if ar and ar != en:
                    add(names, en, ar)
                    if account.code:
                        add(names, f'{account.code} {en}', f'{account.code} {ar}')
            for model in ('account.financial.report', 'account.tax', 'account.journal'):
                if model not in self.env:
                    continue
                records = self.env[model].sudo().with_context(active_test=False).search([])
                ar_names = {r.id: r.display_name for r in records.with_context(lang=lang)}
                for record in records.with_context(lang='en_US'):
                    if ar_names.get(record.id) and ar_names[record.id] != record.display_name:
                        add(names, record.display_name, ar_names[record.id])

        ifrs = company.rux_ifrs_labels
        curated = {}
        for en, ar in {**GLOSSARY, **TITLES}.items():
            curated[norm(en)] = (en.rstrip(':'), ar)

        def lookup(text):
            return terms.get(norm(text))

        def name(text):
            # the accounting terms of the glossary first (section names: Income, Expenses...), then
            # the names of the accounts, taxes and journals, then the translations of the templates
            key = norm(text)
            return curated.get(key) or names.get(key) or terms.get(key)

        def title(text):
            key = norm(text)
            if ifrs:
                for en, pair in IFRS_TITLES.items():
                    if norm(en) == key or norm(TITLES.get(en, '')) == key:
                        return pair
            pair = names.get(key) or terms.get(key)
            if pair and ifrs:
                return IFRS_TITLES.get(pair[0], pair)
            return pair

        return lookup, name, title
