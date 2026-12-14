import logging

from odoo import api, models

from ..lib.xlsx_theme import build_xlsx_bilingual
from .ir_actions_report import rux_active

_logger = logging.getLogger(__name__)


class OmReportExport(models.AbstractModel):
    _inherit = 'om.report.export'

    @api.model
    def _om_render_file(self, params):
        """The Excel file in the bilingual theme: an English sheet and an Arabic one."""
        if params.get('format') != 'xlsx' or not rux_active():
            return super()._om_render_file(params)
        company = self.env.company
        report = self.env['om.report']._om_get_report_model(params.get('model'))
        options = report._om_normalize_options(params.get('options'))
        export = self._om_export(params)
        exports = [(export['title'] or 'Report', export, False)]
        ar_lang = self.env['rux.report.glossary']._arabic_lang()
        if company.rux_bilingual and ar_lang:
            ar_export = self.with_context(lang=ar_lang)._om_export(params)
            exports = [('English', export, False), ('عربي', ar_export, True)]
        elif self.env['res.lang']._lang_get(self.env.lang or 'en_US').direction == 'rtl':
            exports = [(export['title'] or 'تقرير', export, True)]
        content = build_xlsx_bilingual(company, exports, {
            'negative_style': company.rux_negative_style or 'parentheses',
            'date_to': options.get('date_to'),
            'header_groups': self._om_header_groups,
            'local_datetime': self._om_local_datetime,
        })
        return content, self._om_filename(export, 'xlsx'), \
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
