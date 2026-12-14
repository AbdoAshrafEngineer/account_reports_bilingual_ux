import datetime

from odoo.tests import BaseCase, tagged

from ..lib.hijri import format_hijri, to_hijri


@tagged('post_install', '-at_install')
class TestHijri(BaseCase):

    def test_umm_al_qura_dates(self):
        # official Umm al-Qura dates
        self.assertEqual(to_hijri(datetime.date(2026, 12, 14)), (1448, 7, 5))
        self.assertEqual(to_hijri(datetime.date(2026, 1, 1)), (1447, 7, 12))
        self.assertEqual(to_hijri(datetime.date(2025, 3, 1)), (1446, 9, 1))  # 1 Ramadan 1446

    def test_inputs(self):
        self.assertEqual(to_hijri('2026-12-14'), (1448, 7, 5))
        self.assertEqual(to_hijri(datetime.datetime(2026, 12, 14, 23, 0)), (1448, 7, 5))
        self.assertEqual(format_hijri(False), '')

    def test_format(self):
        self.assertEqual(format_hijri(datetime.date(2026, 12, 14), 'en'), '5 Rajab 1448 AH')
        self.assertEqual(format_hijri(datetime.date(2026, 12, 14), 'ar'), '5 رجب 1448 هـ')

    def test_outside_the_table(self):
        # the tabular calendar takes over after 2077
        year, month, day = to_hijri(datetime.date(2090, 6, 1))
        self.assertEqual(year, 1513)
        self.assertTrue(1 <= month <= 12 and 1 <= day <= 30)
