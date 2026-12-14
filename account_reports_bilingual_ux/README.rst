=============================================================
Bilingual Enterprise-Style Reports for Odoo Mates Accounting
=============================================================

Arabic / English, audit-ready accounting reports for the Odoo Mates accounting suite on
Odoo 20 Community.

Features
========

PDF reports (Balance Sheet, Profit and Loss, Cash Flow, Trial Balance, General Ledger,
Partner Ledger, Aged Balances, Tax Report, Journal Audit, Annual Report):

* bilingual letterhead (English, logo, Arabic) with VAT and CR numbers
* titles and column headers in English and Arabic, an Arabic description column
* IFRS / SOCPA titles, account code column, negatives in parentheses
* variance and % on comparisons, net profit line, optional zero-line hiding
* Gregorian and Hijri (Umm al-Qura) dates, Prepared / Reviewed / Approved block
* footer: printed by and at, VAT and CR, filters, page X of Y
* company colours from Settings > Document Layout, embedded Tajawal font
* right-to-left fixes, and an Arabic-only layout when the bilingual layout is off

On-screen dynamic reports: compact filter bar, readable tables on tablets and phones,
right-to-left fixes, Western digits in dates, negatives in parentheses.

Excel: English and Arabic (right-to-left) sheets, branded header, parentheses number
format, section and total rows as SUM formulas.

How it works
============

* ``report/report_layout.xml``: the page (letterhead, signatures, footer) that replaces
  ``web.internal_layout`` in the Odoo Mates templates (``report/report_templates.xml``).
* ``lib/transform.py``: rewrites the rendered html of the reports (bilingual labels, Arabic
  and code columns, negatives, zero lines, right-to-left fixes). Working on the output keeps
  the reports in step with the updates of Odoo Mates.
* ``models/report_glossary.py``: the English / Arabic pairs: a curated accounting glossary,
  the translations of the Odoo Mates templates, the names of the accounts, taxes, journals.
* ``lib/hijri.py`` and ``lib/ummalqura.py``: Umm al-Qura calendar (data of the hijridate
  package, MIT).
* ``lib/xlsx_theme.py``: the Excel files of the dynamic reports.
* ``static/src/screen``: the on-screen theme and patches of the Odoo Mates report engine.

Notes
=====

* A bilingual report is rendered in English (left to right) for every user; the Arabic comes
  from the glossary and the translations.
* wkhtmltopdf must be the patched-qt build recommended by Odoo for the footer (page numbers)
  and for reports of several documents. Paper Muncher (``base_report_paper_muncher``) is
  supported as well.
* Arabic interfaces need ``rtlcss`` on the server.
* While the tests of other modules run, the html is left as Odoo Mates renders it, so their
  tests keep checking the plain reports.

Credits
=======

* Author: Abdelrahman Ashraf
* Font: Tajawal (SIL Open Font License 1.1)
* Umm al-Qura data: hijridate (MIT License)
