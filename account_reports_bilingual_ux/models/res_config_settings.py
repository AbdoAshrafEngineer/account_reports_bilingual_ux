from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    rux_bilingual = fields.Boolean(related='company_id.rux_bilingual', readonly=False)
    rux_arabic_name = fields.Char(related='company_id.rux_arabic_name', readonly=False)
    rux_arabic_address = fields.Char(related='company_id.rux_arabic_address', readonly=False)
    rux_cr_number = fields.Char(related='company_id.rux_cr_number', readonly=False)
    rux_negative_style = fields.Selection(related='company_id.rux_negative_style', readonly=False)
    rux_hijri = fields.Boolean(related='company_id.rux_hijri', readonly=False)
    rux_ifrs_labels = fields.Boolean(related='company_id.rux_ifrs_labels', readonly=False)
    rux_signatures = fields.Boolean(related='company_id.rux_signatures', readonly=False)
    rux_prepared_by = fields.Char(related='company_id.rux_prepared_by', readonly=False)
    rux_reviewed_by = fields.Char(related='company_id.rux_reviewed_by', readonly=False)
    rux_approved_by = fields.Char(related='company_id.rux_approved_by', readonly=False)
