from odoo import fields, models


class AccountCommonReport(models.TransientModel):
    _inherit = 'account.common.report'

    rux_hide_zero_lines = fields.Boolean(
        string="Hide Zero Lines",
        help="Leave out the lines whose amounts are all zero.")

    def check_report(self):
        action = super().check_report()
        # the option travels with the report data, so it also applies when the PDF is
        # printed again from the report URL or converted to Excel
        if isinstance(action, dict) and isinstance(action.get('data'), dict):
            form = action['data'].get('form')
            if isinstance(form, dict):
                form['rux_hide_zero_lines'] = self.rux_hide_zero_lines
        return action
