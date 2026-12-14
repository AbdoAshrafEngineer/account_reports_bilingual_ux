from odoo import models


class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    def session_info(self):
        info = super().session_info()
        # how the on-screen reports show a negative amount
        info['rux_negative_style'] = self.env.company.rux_negative_style or 'parentheses'
        return info
