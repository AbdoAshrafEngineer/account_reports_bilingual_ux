"""Excel file of an Odoo Mates dynamic report in the bilingual theme.

One sheet in English (left to right) and one in Arabic (right to left), a branded header block,
amounts as numbers with negatives in parentheses, the group and total rows as SUM formulas of
their lines wherever the report figure is that sum (the cached value is the report figure, so
the file reads right before Excel recalculates), outline levels, frozen header and filters."""
import io

import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell

from odoo import fields

from .hijri import format_hijri

NUMERIC = ('monetary', 'float', 'int', 'percent', 'ratio', 'days')
DETAIL_KINDS = ('detail', 'opening', 'closing')


def _hidden(column, line):
    return column.get('detail_only') and line.get('kind') not in DETAIL_KINDS


def _tint(hex_color, ratio):
    """hex_color mixed with white (ratio of white)."""
    hex_color = (hex_color or '#0E5C63').lstrip('#')
    if len(hex_color) != 6:
        hex_color = '0E5C63'
    rgb = [int(hex_color[i:i + 2], 16) for i in (0, 2, 4)]
    return '#' + ''.join('%02X' % round(c + (255 - c) * ratio) for c in rgb)


def _children(lines, index):
    """Indexes of the direct children of lines[index] (the following lines one level deeper)."""
    level = lines[index].get('level', 0)
    found = []
    for i in range(index + 1, len(lines)):
        other = lines[i].get('level', 0)
        if other <= level:
            break
        if other == level + 1:
            found.append(i)
    return found


def _write_sheet(workbook, sheet, export, company, options, rtl):
    primary = company.primary_color or '#0E5C63'
    secondary = company.secondary_color or '#C9A227'
    currency = export['currency']
    rounding = export.get('rounding')
    decimals = '' if rounding else '0' * (currency.decimal_places or 0)
    amount = '#,##0.%s' % decimals if decimals else '#,##0'
    symbol = currency.symbol or ''
    if rounding and rounding.get('suffix'):
        symbol = '%s %s' % (rounding['suffix'], symbol)
    style = options.get('negative_style', 'parentheses')
    if currency.position == 'before':
        positive = '"%s" %s' % (symbol, amount)
    else:
        positive = '%s "%s"' % (amount, symbol)
    if style == 'parentheses':
        money_format = '%s;(%s);"–"' % (positive, positive)
    elif style == 'red':
        money_format = '%s;[Red]-%s;"–"' % (positive, positive)
    else:
        money_format = '%s;-%s;"–"' % (positive, positive)
    number_format = '#,##0.00;(#,##0.00);"–"' if style == 'parentheses' else '#,##0.00;-#,##0.00;"–"'

    base = {'font_name': 'Arial' if rtl else 'Calibri', 'font_size': 10, 'valign': 'vcenter',
            'reading_order': 2 if rtl else 1}
    cache = {}

    def fmt(kind, row_style='line', level=0, digits=2):
        key = (kind, row_style, level, digits)
        if key not in cache:
            props = dict(base)
            props['num_format'] = {
                'monetary': money_format,
                'float': number_format if digits == 2 else ('#,##0.%s' % ('0' * digits) if digits else '#,##0'),
                'int': '#,##0', 'percent': '0.0" %";(0.0" %")', 'ratio': '0.00',
                'days': '0" d"', 'datetime': 'yyyy-mm-dd hh:mm', 'date': 'yyyy-mm-dd',
            }.get(kind, '@')
            if row_style == 'group':
                props.update(bold=True, bg_color=_tint(primary, 0.86 + min(level, 3) * 0.04))
            elif row_style == 'section':
                props.update(bold=True)
            elif row_style == 'total':
                props.update(bold=True, top=1, top_color=primary, bottom=6, bottom_color=primary,
                             bg_color=_tint(primary, 0.88))
            elif row_style in ('opening', 'closing'):
                props.update(italic=True, font_color='#666666')
            if kind == 'name':
                props['indent'] = min(level, 15)
            cache[key] = workbook.add_format(props)
        return cache[key]

    title = workbook.add_format({**base, 'bold': True, 'font_size': 16, 'font_color': primary})
    company_fmt = workbook.add_format({**base, 'bold': True, 'font_size': 11})
    muted = workbook.add_format({**base, 'font_color': '#6B7480'})
    label = workbook.add_format({**base, 'bold': True, 'font_color': '#4B5563'})
    rule = workbook.add_format({'bottom': 2, 'bottom_color': secondary})
    header_props = {**base, 'bold': True, 'bg_color': primary, 'font_color': '#FFFFFF', 'text_wrap': True}
    header = workbook.add_format(header_props)
    header_num = workbook.add_format({**header_props, 'align': 'right' if not rtl else 'left'})
    header_group = workbook.add_format({**header_props, 'align': 'center'})

    if rtl:
        sheet.right_to_left()
    columns = export['columns']
    last_col = len(columns)
    row = 0
    sheet.set_row(0, 24)
    sheet.write(row, 0, export['title'], title)
    row += 1
    name = (company.rux_arabic_name or company.name) if rtl else company.name
    sheet.write(row, 0, name, company_fmt)
    ids = []
    if company.vat:
        ids.append(('الرقم الضريبي %s' if rtl else 'VAT %s') % company.vat)
    if company.rux_cr_number:
        ids.append(('السجل التجاري %s' if rtl else 'CR %s') % company.rux_cr_number)
    row += 1
    if ids:
        sheet.write(row, 0, '  |  '.join(ids), muted)
        row += 1
    if export.get('subtitle'):
        sheet.write(row, 0, export['subtitle'], muted)
        row += 1
    if company.rux_hijri and options.get('date_to'):
        hijri = format_hijri(options['date_to'], 'ar' if rtl else 'en')
        sheet.write(row, 0, hijri, muted)
        row += 1
    for filter_name, value in export['filters']:
        sheet.write(row, 0, filter_name, label)
        sheet.write(row, 1, value, muted)
        row += 1
    for col in range(0, last_col + 1):
        sheet.write_blank(row, col, None, rule)
    row += 2

    groups = options['header_groups'](columns)
    if groups:
        sheet.write(row, 0, '', header_group)
        index = 1
        for group_label, span in groups:
            if span > 1:
                sheet.merge_range(row, index, row, index + span - 1, group_label, header_group)
            else:
                sheet.write(row, index, group_label, header_group)
            index += span
        row += 1
    header_row = row
    sheet.set_row(header_row, 30)
    sheet.write(header_row, 0, export['name_label'] or '', header)
    for index, column in enumerate(columns, start=1):
        sheet.write(header_row, index, column['label'], header_num if column['type'] in NUMERIC else header)
    row += 1

    widths = [max(len(export['name_label'] or ''), 40)] + [
        max(len(c['label']) + 2, 19 if c['type'] in NUMERIC else 14) for c in columns]
    lines = list(export['lines'])
    first_line_row = row
    row_of = {}

    def line_style(line):
        kind = line['kind']
        if kind == 'group' or (kind == 'leaf' and line.get('has_children')):
            return 'group'
        return kind if kind in ('opening', 'closing', 'section') else 'line'

    def write_value(r, col, column, line, value, cell_format, formula=None):
        cell_type = (line.get('types') or {}).get(column['key']) or column['type']
        if _hidden(column, line) or value in (None, False, ''):
            sheet.write_blank(r, col, None, cell_format)
        elif cell_type in NUMERIC:
            if cell_type == 'monetary' and rounding:
                value = round(value / rounding['factor'])
            if formula:
                sheet.write_formula(r, col, formula, cell_format, value)
            else:
                sheet.write_number(r, col, value, cell_format)
        elif column['type'] == 'datetime':
            sheet.write_datetime(r, col, options['local_datetime'](value), cell_format)
            widths[col] = max(widths[col], 17)
        elif column['type'] == 'date':
            sheet.write_datetime(r, col, fields.Date.to_date(value), cell_format)
            widths[col] = max(widths[col], 12)
        else:
            sheet.write_string(r, col, str(value), cell_format)
            widths[col] = max(widths[col], min(len(str(value)) + 2, 50))

    for i, line in enumerate(lines):
        row_of[i] = first_line_row + i
    for i, line in enumerate(lines):
        r = row_of[i]
        level = line.get('level', 0)
        st = line_style(line)
        sheet.write(r, 0, line['name'] or '', fmt('name', st, level))
        widths[0] = max(widths[0], min(len(line['name'] or '') + 2 * level + 2, 70))
        kids = _children(lines, i)
        for index, column in enumerate(columns, start=1):
            cell_type = (line.get('types') or {}).get(column['key']) or column['type']
            value = (line.get('values') or {}).get(column['key'])
            if column.get('blank_zero') and value == 0 and line['kind'] == 'detail':
                value = None
            formula = None
            if kids and cell_type in ('monetary', 'float', 'int') and isinstance(value, (int, float)) and not rounding:
                child_values = [(lines[k].get('values') or {}).get(column['key']) for k in kids]
                if all(isinstance(v, (int, float)) for v in child_values) and abs(sum(child_values) - value) < 0.005:
                    cells = [xl_rowcol_to_cell(row_of[k], index) for k in kids]
                    if kids == list(range(kids[0], kids[-1] + 1)):
                        formula = '=SUM(%s:%s)' % (cells[0], cells[-1])
                    elif len(cells) <= 60:
                        formula = '=SUM(%s)' % ','.join(cells)
            write_value(r, index, column, line, value, fmt(cell_type, st, level, column.get('digits', 2)), formula)
        sheet.set_row(r, None, None, {'level': min(level, 7)})
    row = first_line_row + len(lines)

    total = export.get('total')
    if total:
        top = [i for i, line in enumerate(lines) if line.get('level', 0) == min((l.get('level', 0) for l in lines), default=0)]
        sheet.write(row, 0, total['name'] or '', fmt('name', 'total'))
        for index, column in enumerate(columns, start=1):
            cell_type = (total.get('types') or {}).get(column['key']) or column['type']
            value = (total.get('values') or {}).get(column['key'])
            formula = None
            if top and cell_type in ('monetary', 'float', 'int') and isinstance(value, (int, float)) and not rounding:
                top_values = [(lines[k].get('values') or {}).get(column['key']) for k in top]
                if all(isinstance(v, (int, float)) for v in top_values) and abs(sum(top_values) - value) < 0.005:
                    cells = [xl_rowcol_to_cell(row_of[k], index) for k in top]
                    if top == list(range(top[0], top[-1] + 1)):
                        formula = '=SUM(%s:%s)' % (cells[0], cells[-1])
                    else:
                        formula = '=SUM(%s)' % ','.join(cells)
            write_value(row, index, column, total, value, fmt(cell_type, 'total', 0, column.get('digits', 2)), formula)
        row += 1

    for index, width in enumerate(widths):
        sheet.set_column(index, index, width)
    sheet.freeze_panes(header_row + 1, 1)
    if lines:
        sheet.autofilter(header_row, 0, row - 1, last_col)
    sheet.set_landscape()
    sheet.fit_to_pages(1, 0)
    sheet.repeat_rows(header_row)
    sheet.set_footer('&L%s&R&P / &N' % (company.name or '').replace('&', '&&'))


def build_xlsx_bilingual(company, exports, options):
    """exports: [(sheet name, export, rtl)]"""
    output = io.BytesIO()
    workbook = xlsxwriter.Workbook(output, {'in_memory': True, 'strings_to_numbers': False})
    for name, export, rtl in exports:
        sheet = workbook.add_worksheet(name[:31])
        _write_sheet(workbook, sheet, export, company, options, rtl)
    workbook.close()
    return output.getvalue()
