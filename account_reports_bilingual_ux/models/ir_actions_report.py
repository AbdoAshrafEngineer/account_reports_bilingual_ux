import logging

import odoo.modules.module
from odoo import fields, models

from ..lib.hijri import format_hijri
from ..lib.transform import transform

_logger = logging.getLogger(__name__)

THEMED_MODULES = ('accounting_pdf_reports',)


def rux_active():
    """False while the tests of another module run: they check the plain Odoo Mates reports
    (texts, amounts read back from the html), which this module rewrites on purpose."""
    test = odoo.modules.module.current_test
    return test is None or type(test).__module__.startswith('odoo.addons.account_reports_bilingual_ux.')


class IrActionsReport(models.Model):
    _inherit = 'ir.actions.report'

    def _rux_is_themed(self, report):
        """The report uses the bilingual layout."""
        return report.report_name.split('.')[0] in THEMED_MODULES

    def _rux_rewrites(self, report):
        """The rendered html of the report is rewritten (bilingual, negatives, RTL fixes)."""
        return self._rux_is_themed(report) and rux_active()

    def _rux_company(self, data):
        form = (data or {}).get('form') or {}
        company = form.get('company_id')
        if isinstance(company, (list, tuple)) and company:
            company = company[0]
        if isinstance(company, int):
            return self.env['res.company'].browse(company).exists() or self.env.company
        return self.env.company

    def _get_rendering_context(self, report, docids, data):
        values = super()._get_rendering_context(report, docids, data)
        if self._rux_is_themed(report):
            company = self._rux_company(data)
            values.update(
                rux_company=company,
                rux_hijri=format_hijri,
                rux_date=lambda d: fields.Date.to_date(d).strftime('%d/%m/%Y') if d else '',
                rux_today=fields.Date.context_today(self),
                rux_printed_by=self.env.user.name,
                rux_form=(data or {}).get('form') or {},
                rux_rtl=self.env['res.lang']._lang_get(self.env.lang or 'en_US').direction == 'rtl',
            )
        return values

    def _rux_options(self, company, data):
        lang = self.env['res.lang']._lang_get(self.env.lang or 'en_US')
        lookup, names, title = self.env['rux.report.glossary']._build(company)
        form = (data or {}).get('form') or {}
        return {
            'bilingual': company.rux_bilingual,
            'rtl': lang.direction == 'rtl',
            # the html converted to Excel (om_excel_reports) is read back as numbers: keep the minus sign
            'negative_style': 'minus' if self.env.context.get('rux_for_excel') else (company.rux_negative_style or 'parentheses'),
            'excel': bool(self.env.context.get('rux_for_excel')),
            'hide_zero': bool(form.get('rux_hide_zero_lines')),
            'lookup': lookup,
            'names': names,
            'title': title,
            'decimal_point': lang.decimal_point or '.',
            'thousands_sep': lang.thousands_sep or '',
        }

    def _render_qweb_html(self, report_ref, docids, data=None):
        report = self._get_report(report_ref)
        if self._rux_rewrites(report) and self._rux_company(data).rux_bilingual:
            # a bilingual report is laid out left to right, English then Arabic, whatever the
            # language of the user: render it in English (left-to-right assets), the Arabic
            # comes from the glossary
            self = self.with_context(lang='en_US')
            if isinstance(data, dict) and isinstance(data.get('form'), dict):
                used = data['form'].get('used_context')
                if isinstance(used, dict):
                    data['form']['used_context'] = dict(used, lang='en_US')
        content, content_type = super()._render_qweb_html(report_ref, docids, data=data)
        if not self._rux_rewrites(report) or not content:
            return content, content_type
        text = content.decode() if isinstance(content, bytes) else content
        if 'o_om_report' not in text:
            return content, content_type
        options = self._rux_options(self._rux_company(data), data)
        text = transform(text, options)
        return (text.encode() if isinstance(content, bytes) else text), content_type

    def _render_excel(self, report_ref, res_ids=None, data=None):
        # om_excel_reports (optional): Excel built from the report html
        return super(IrActionsReport, self.with_context(rux_for_excel=True))._render_excel(
            report_ref, res_ids=res_ids, data=data)
