"""Post-processing of the rendered HTML of the Odoo Mates accounting reports.

Works on the output of the templates rather than on the templates themselves, so the
reports keep following the updates of Odoo Mates. Pure functions of (html, options) so
it is tested without a database.

options (dict):
    bilingual       bool   English and Arabic headers, titles and an Arabic description column
    rtl             bool   the report is rendered in a right-to-left language
    negative_style  str    'parentheses', 'minus' or 'red'
    hide_zero       bool   remove the body rows whose amounts are all zero
    lookup          callable(text) -> (en, ar) or None, for headers, titles and labels
    names           callable(text) -> (en, ar) or None, for the line labels (accounts...)
    decimal_point   str    of the language the report is rendered in
    thousands_sep   str
"""
import re

from lxml import html as lxml_html

MINUS_CHARS = '-−‒–'
# a figure: optional currency text, digits with separators, optional currency text
_NUMBER_RE = re.compile(r'\d')
_AMOUNT_RE = re.compile(r'\(?\s*[-\u2212\u2012\u2013]?\s*\d[\d.,\s]*\s*[-\u2212\u2012\u2013]?\s*%?\s*\)?')
_CODE_RE = re.compile(r'^\s*(\d[\d.\-]{2,})\s+(\S.*)$', re.S)
_DOTS_RE = re.compile(r'^[.\s]+$')
LABEL_HEADERS = {
    'name', 'account', 'partner', 'description', 'label', 'tax', 'section', 'journal',
    'الاسم', 'الحساب', 'الشريك', 'الوصف', 'البيان', 'الضريبة', 'اليومية',
}
CODE_HEADERS = {'code', 'رمز', 'الرمز', 'كود'}
REPORT_CLASSES = ('o_om_report',)


def _norm(text):
    return re.sub(r'\s+', ' ', (text or '').replace('\xa0', ' ')).strip().rstrip(':').strip().casefold()


def _classes(el):
    return (el.get('class') or '').split()


def _add_class(el, *names):
    classes = _classes(el)
    for name in names:
        if name not in classes:
            classes.append(name)
    el.set('class', ' '.join(classes))


def _text(el):
    return re.sub(r'\s+', ' ', el.text_content().replace('\xa0', ' ')).strip()


def _text_nodes(el):
    """(element, 'text'|'tail') of the text nodes inside el, in document order (el's tail excluded)."""
    nodes = []
    if el.text:
        nodes.append((el, 'text'))
    for child in el:
        nodes.extend(_text_nodes(child))
        if child.tail:
            nodes.append((child, 'tail'))
    return nodes


def parse_amount(text, decimal_point='.', thousands_sep=','):
    """The number in a formatted amount ('-1,234.50 SR', '(1,234.50 ر.س)', '1,234.50-', '3.3 %'), or None
    for anything else (dates, references, text)."""
    if not text or not _NUMBER_RE.search(text):
        return None
    raw = text.replace('\xa0', ' ').replace('\u202f', ' ').strip()
    negative = raw.startswith('(') and raw.endswith(')')
    tokens = raw.strip('()').split()
    figures, others = [], []
    for token in tokens:
        if _NUMBER_RE.search(token):
            figures.append(token)
        elif token.strip(MINUS_CHARS):
            others.append(token)
        else:
            negative = True  # a minus sign on its own: "- 1,250.00"
    # one figure, and at most a currency or a percent sign around it
    if len(figures) != 1 or sum(len(o) for o in others) > 6:
        return None
    figure = figures[0]
    keep = '.,%/:' + MINUS_CHARS
    core = ''.join(c for c in figure if c.isdigit() or c in keep)
    glued = len(figure) - len(core)  # a currency symbol stuck to the number: "-$500.00", "SR1,250"
    if glued + sum(len(o) for o in others) > 6 or any(c in core for c in '/:') \
            or not _AMOUNT_RE.fullmatch(core):
        return None
    if any(c in core for c in MINUS_CHARS):
        negative = True
    digits = ''.join(c for c in core if c.isdigit() or c in (decimal_point, thousands_sep))
    if thousands_sep and thousands_sep != decimal_point:
        digits = digits.replace(thousands_sep, '')
    if decimal_point != '.':
        digits = digits.replace(decimal_point, '.')
    if digits.count('.') > 1 or not digits.strip('.'):
        return None
    try:
        value = float(digits)
    except ValueError:
        return None
    return -value if negative else value


def _is_numeric_cell(cell):
    return 'text-end' in _classes(cell) or 'text-right' in _classes(cell)


def _restyle_negative(cell, style):
    """Show a negative amount as (1,250.00), -1,250.00 or -1,250.00 in red."""
    _add_class(cell, 'rux-neg')
    if style == 'red':
        _add_class(cell, 'rux-neg-red')
    if style != 'parentheses':
        return
    for node, attr in _text_nodes(cell):
        value = getattr(node, attr)
        char = next((c for c in MINUS_CHARS if c in value), None)
        if char:
            setattr(node, attr, value.replace(char, '', 1))
            # parentheses around the whole figure, currency included
            cell.text = '(' + (cell.text or '').lstrip()
            if len(cell):
                cell[-1].tail = (cell[-1].tail or '').rstrip() + ')'
            else:
                cell.text = cell.text.rstrip() + ')'
            return


def _header_cells(table):
    rows = table.xpath('./thead/tr')
    return rows[-1].xpath('./th|./td') if rows else []


def _body_rows(table):
    rows = table.xpath('./tbody/tr')
    if not rows and not table.xpath('./thead'):
        rows = table.xpath('./tr')
    return rows


def _bilingual_label(el, pair, inline=False, excel=False):
    """Replace the content of el by the English and the Arabic text of pair."""
    en, ar = pair
    if not ar or _norm(en) == _norm(ar):
        return
    if excel:
        # one cell of text for Excel: "Debit / مدين"
        for child in list(el):
            el.remove(child)
        el.text = f'{en} / {ar}'
        _add_class(el, 'rux-bi')
        return
    for child in list(el):
        el.remove(child)
    el.text = None
    parts = [('rux-en', en, None)]
    if inline:
        parts.append(('rux-sep', '\u00b7', None))
    parts.append(('rux-ar', ar, 'rtl'))
    for css, text, direction in parts:
        span = lxml_html.Element('span')
        span.set('class', css)
        if direction:
            span.set('dir', direction)
            span.set('lang', 'ar')
        span.text = text
        el.append(span)
    _add_class(el, 'rux-bi')


def _indent_level(cell):
    """Level of a line indented with the '....' white spans of the Odoo Mates reports, removed."""
    level = 0
    for span in cell.xpath('.//span[contains(@style, "color: white") or contains(@style, "color:white")]'):
        if _DOTS_RE.match(span.text or ''):
            level = max(level, (span.text or '').count('.') // 2)
            parent = span.getparent()
            if span.tail:
                previous = span.getprevious()
                if previous is not None:
                    previous.tail = (previous.tail or '') + span.tail
                else:
                    parent.text = (parent.text or '') + span.tail
            parent.remove(span)
    return level


def _is_bold(row, cell):
    if 'o_om_total' in _classes(row):
        return True
    for el in [cell, *cell.iter()]:
        style = (el.get('style') or '').replace(' ', '')
        if 'font-weight:bold' in style or 'font-weight:600' in style or el.tag in ('strong', 'b'):
            return True
    return False


def _transform_table(table, options):
    lookup, names = options['lookup'], options['names']
    bilingual = options['bilingual']
    headers = _header_cells(table)
    rows = _body_rows(table)
    if not rows:
        return
    header_keys = [_norm(_text(th)) for th in headers]

    # ---- the label column and the codes in it
    label_idx = next((i for i, key in enumerate(header_keys) if key in LABEL_HEADERS), None)
    if label_idx is None and rows:
        # no known header: the first column of text
        width = len(headers) or max(len(r.xpath('./td|./th')) for r in rows)
        for i in range(width):
            cells = [r.xpath('./td|./th') for r in rows]
            texts = [_text(c[i]) for c in cells if len(c) > i]
            if texts and sum(1 for t in texts if t and parse_amount(t) is None) > len(texts) / 2:
                label_idx = i
                break
    has_code_col = any(key in CODE_HEADERS for key in header_keys)

    if label_idx is not None:
        cells_by_row = [r.xpath('./td|./th') for r in rows]
        label_cells = [c[label_idx] for c in cells_by_row if len(c) > label_idx]
        levels = {id(cell): _indent_level(cell) for cell in label_cells}
        coded = [cell for cell in label_cells if _CODE_RE.match(_text(cell))]
        split_codes = not has_code_col and len(coded) >= max(2, len(label_cells) // 3)

        arabic_cells = []
        for row, cells in zip(rows, cells_by_row):
            if len(cells) <= label_idx:
                arabic_cells.append(None)
                continue
            cell = cells[label_idx]
            span = int(cell.get('colspan') or 1)
            level = levels.get(id(cell), 0)
            if level:
                _add_class(cell, f'rux-lvl-{min(level, 6)}')
            code = None
            if split_codes:
                match = _CODE_RE.match(_text(cell))
                if match:
                    code = match.group(1)
                    for node, attr in _text_nodes(cell):
                        value = getattr(node, attr)
                        if code in value:
                            setattr(node, attr, value.replace(code, '', 1).lstrip())
                            break
                code_cell = lxml_html.fromstring('<td class="rux-code"></td>')
                code_cell.text = code or ''
                if span > 1 or (not code and _is_bold(row, cell) and level == 0):
                    # a section or a total spans the code column
                    cell.set('colspan', str(span + 1))
                else:
                    cell.addprevious(code_cell)
            label = _text(cell)
            pair = names(label) or lookup(label)
            if bilingual:
                ar_cell = lxml_html.fromstring('<td class="rux-ar-col" dir="rtl" lang="ar"></td>')
                if pair and pair[1] and pair[1] != label:
                    ar_cell.text = pair[1]
                    if options['rtl'] and pair[0]:
                        # rendered in Arabic: the label column gets the English
                        for child in list(cell):
                            cell.remove(child)
                        cell.text = pair[0]
                elif pair and options['rtl']:
                    ar_cell.text = label
                if level:
                    _add_class(ar_cell, f'rux-lvl-{min(level, 6)}')
                if _is_bold(row, cell):
                    _add_class(ar_cell, 'fw-bold')
                arabic_cells.append(ar_cell)
            else:
                arabic_cells.append(None)

        if split_codes and headers:
            th = lxml_html.fromstring('<th class="rux-code"></th>')
            th.text = 'Code'
            headers[label_idx].addprevious(th)
            pair = lookup('Code')
            if bilingual and pair:
                _bilingual_label(th, pair, excel=options.get('excel'))

        if bilingual and any(c is not None and c.text for c in arabic_cells):
            if headers:
                th = lxml_html.fromstring('<th class="rux-ar-col" dir="rtl" lang="ar"></th>')
                headers[-1].addnext(th)
                _bilingual_label(th, ('Description', 'البيان'), excel=options.get('excel'))
                # the other header rows (column groups) get an empty cell
                for extra in table.xpath('./thead/tr')[:-1]:
                    extra.append(lxml_html.fromstring('<th></th>'))
            for row, ar_cell in zip(rows, arabic_cells):
                if ar_cell is None:
                    ar_cell = lxml_html.fromstring('<td class="rux-ar-col"></td>')
                row.append(ar_cell)

    # ---- headers in English and Arabic
    if bilingual:
        for th in _header_cells(table):
            if 'rux-bi' in _classes(th):
                continue
            pair = lookup(_text(th))
            if pair:
                keep = _classes(th)
                _bilingual_label(th, pair, excel=options.get('excel'))
                th.set('class', ' '.join(keep + ['rux-bi']))

    # ---- figures: isolation of the numbers, negatives, zero lines
    for row in list(_body_rows(table)) + list(table.xpath('./tfoot/tr')):
        numeric = [c for c in row.xpath('./td|./th') if _is_numeric_cell(c)]
        values = []
        for cell in numeric:
            text = _text(cell)
            value = parse_amount(text, options['decimal_point'], options['thousands_sep'])
            if value is None:
                continue
            values.append(value)
            _add_class(cell, 'rux-num')
            if value < 0:
                _restyle_negative(cell, options['negative_style'])
        if (options['hide_zero'] and values and all(abs(v) < 0.005 for v in values)
                and 'o_om_total' not in _classes(row) and row.getparent().tag != 'tfoot'):
            row.getparent().remove(row)


def _transform_titles(root, options):
    lookup = options['lookup']
    for heading in root.xpath('.//h1|.//h2|.//h3|.//h4'):
        if 'rux-bi' in _classes(heading) or heading.xpath('ancestor::table'):
            continue
        pair = options['title'](_text(heading)) if heading.tag == 'h2' else lookup(_text(heading))
        if pair:
            _bilingual_label(heading, pair, excel=options.get('excel'))
            if heading.tag == 'h2':
                _add_class(heading, 'rux-title')
    # the labels of the key figures and other small captions
    for caption in root.xpath('.//*[contains(@class, "o_annual_kpi_label")]'):
        pair = lookup(_text(caption))
        if pair:
            _bilingual_label(caption, pair, inline=True, excel=options.get('excel'))
    # the labels of the period / target moves / journals block
    for strong in root.xpath('.//*[@id="informations" or contains(@class, "o_om_info")]//strong'):
        pair = lookup(_text(strong))
        if pair:
            _bilingual_label(strong, (pair[0], pair[1]), inline=True, excel=options.get('excel'))
    # the values of that block (All Posted Entries...)
    for value in root.xpath('.//*[@id="informations" or contains(@class, "o_om_info")]//div[not(*)]'):
        pair = lookup(_text(value))
        if pair:
            _bilingual_label(value, pair, inline=True, excel=options.get('excel'))


_ARABIC_RE = re.compile(r'[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]')
_DIGITS_RE = re.compile(r'\d[\d.,/:\-\u066B\u066C]*\d|\d')
_SKIP_TAGS = {'script', 'style', 'head', 'title'}


def _isolate_digits(root):
    """Wrap the digits inside Arabic text in <span dir="ltr">.

    Keeps 12271 or 1448 in the right place in right-to-left text, and works around
    QtWebKit (wkhtmltopdf), which shifts an Arabic line ending with digits out of its box."""
    for el in list(root.iter()):
        if not isinstance(el.tag, str) or el.tag in _SKIP_TAGS or 'rux-ltr' in _classes(el):
            continue
        for attr in ('text', 'tail'):
            value = getattr(el, attr)
            if not value or not _ARABIC_RE.search(value) or not _DIGITS_RE.search(value):
                continue
            if attr == 'tail' and el.getparent() is None:
                continue
            pieces = []
            last = 0
            for match in _DIGITS_RE.finditer(value):
                pieces.append(value[last:match.start()])
                pieces.append(match.group(0))
                last = match.end()
            pieces.append(value[last:])
            setattr(el, attr, pieces[0])
            spans = []
            for i in range(1, len(pieces), 2):
                span = lxml_html.Element('span')
                span.set('dir', 'ltr')
                span.set('class', 'rux-ltr')
                span.text = pieces[i]
                span.tail = pieces[i + 1]
                spans.append(span)
            if attr == 'text':
                for offset, span in enumerate(spans):
                    el.insert(offset, span)
            else:
                anchor = el
                for span in spans:
                    anchor.addnext(span)
                    anchor = span


_BLOCK_TAGS = {'div', 'p', 'td', 'th', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'span', 'strong', 'bdi'}


def _trim_rtl_whitespace(root):
    """Remove the spaces at the start and the end of the lines of right-to-left text.

    QtWebKit (wkhtmltopdf) lays out an Arabic line that starts or ends with a space (the
    indentation of the template) from the wrong edge, and cuts its beginning off."""
    containers = root.xpath('.//*[@dir="rtl" or @lang="ar"]')
    for container in containers:
        for el in container.iter():
            if not isinstance(el.tag, str):
                continue
            if el.tag in _BLOCK_TAGS and el.text:
                el.text = el.text.lstrip()
            children = list(el)
            for i, child in enumerate(children):
                following = children[i + 1] if i + 1 < len(children) else None
                if child.tag == 'br' and child.tail:
                    child.tail = child.tail.lstrip()
                if following is not None and following.tag == 'br':
                    if child.tail:
                        child.tail = child.tail.rstrip()
                    elif not child.tail and child.text and not len(child):
                        child.text = child.text.rstrip()
            if children and el.tag in _BLOCK_TAGS:
                last = children[-1]
                if last.tail:
                    last.tail = last.tail.rstrip()
                if children[0].tag == 'br' and el.text:
                    el.text = el.text.rstrip()
            elif el.tag in _BLOCK_TAGS and el.text:
                el.text = el.text.rstrip()
            if el.tag in _BLOCK_TAGS and el.text and len(el) and el[0].tag == 'br':
                el.text = el.text.rstrip()


def _translate_rtl(root, options):
    """A report printed in Arabic without the bilingual layout: the headers, titles and labels
    Odoo Mates left in English, in Arabic."""
    lookup, names, title = options['lookup'], options['names'], options['title']
    selectors = ('.//th', './/h2', './/h3', './/h4', './/strong',
                 './/*[@id="informations" or contains(@class, "o_om_info")]//div[not(*)]',
                 './/*[contains(@class, "o_annual_kpi_label")]')
    for selector in selectors:
        for el in root.xpath(selector):
            if len(el) and el.tag != 'th':
                continue
            text = _text(el)
            pair = (title(text) if el.tag == 'h2' else None) or lookup(text)
            if pair and pair[1] and _norm(text) in (_norm(pair[0]), _norm(pair[1])):
                for child in list(el):
                    el.remove(child)
                el.text = pair[1] + (':' if text.endswith(':') else '')
    for table in root.xpath('.//table'):
        for cell in table.xpath('./tbody/tr/td|./tr/td'):
            if len(cell.xpath('.//*')) > 2 or _is_numeric_cell(cell):
                continue
            text = _text(cell)
            pair = names(text)
            if pair and pair[1] and _norm(text) == _norm(pair[0]):
                for node, attr in _text_nodes(cell):
                    value = getattr(node, attr)
                    if value.strip():
                        setattr(node, attr, value.replace(value.strip(), pair[1], 1))
                        break


def transform(html, options):
    """The report html, restyled by options (see the module docstring)."""
    if not html or 'o_om_report' not in html:
        return html
    doctype = '<!DOCTYPE html>' if html.lstrip()[:15].lower().startswith('<!doctype') else None
    document = lxml_html.document_fromstring(html)
    reports = document.xpath('//*[contains(concat(" ", normalize-space(@class), " "), " o_om_report ")]')
    for report in reports:
        _add_class(report, 'rux-report')
        if options['bilingual']:
            _add_class(report, 'rux-bilingual')
            report.set('dir', 'ltr')
        elif options['rtl']:
            _add_class(report, 'rux-rtl')
            _translate_rtl(report, options)
        if options['negative_style'] == 'red':
            _add_class(report, 'rux-neg-red-on')
        if options['bilingual']:
            _transform_titles(report, options)
        for table in report.xpath('.//table'):
            if table.xpath('ancestor::table'):
                continue
            _transform_table(table, options)
    body = document.find('body')
    _isolate_digits(body if body is not None else document)
    _trim_rtl_whitespace(body if body is not None else document)
    out = lxml_html.tostring(document, encoding='unicode', method='html')
    return (doctype + '\n' + out) if doctype else out
