from odoo import fields, models

NEGATIVE_STYLES = [
    ('parentheses', "(1,250.00)"),
    ('minus', "-1,250.00"),
    ('red', "-1,250.00 in red"),
]


class ResCompany(models.Model):
    _inherit = 'res.company'

    rux_bilingual = fields.Boolean(
        string="Bilingual Reports", default=True,
        help="Print the accounting reports in English and Arabic: bilingual letterhead, titles and "
             "column headers, and an Arabic description column.")
    rux_arabic_name = fields.Char(string="Company Name in Arabic")
    rux_arabic_address = fields.Char(string="Address in Arabic")
    rux_cr_number = fields.Char(string="Commercial Registration (CR)")
    rux_negative_style = fields.Selection(
        NEGATIVE_STYLES, string="Negative Amounts", default='parentheses', required=True)
    rux_hijri = fields.Boolean(string="Show Hijri Dates", default=True)
    rux_ifrs_labels = fields.Boolean(
        string="IFRS Statement Titles", default=True,
        help="Statement of Financial Position, Statement of Profit or Loss, Statement of Cash Flows.")
    rux_signatures = fields.Boolean(string="Signature Block", default=True)
    rux_prepared_by = fields.Char(string="Prepared By")
    rux_reviewed_by = fields.Char(string="Reviewed By")
    rux_approved_by = fields.Char(string="Approved By")
