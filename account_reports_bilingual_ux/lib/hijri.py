"""Gregorian to Hijri dates, for display only (the data always stays Gregorian).

Uses the Umm al-Qura calendar (the official calendar of Saudi Arabia) from 1924 to 2077,
and the tabular Islamic calendar outside that range."""
import datetime
import math
from bisect import bisect

from .ummalqura import HIJRI_OFFSET, MONTH_STARTS

MONTHS_AR = (
    'محرم', 'صفر', 'ربيع الأول', 'ربيع الآخر', 'جمادى الأولى', 'جمادى الآخرة',
    'رجب', 'شعبان', 'رمضان', 'شوال', 'ذو القعدة', 'ذو الحجة',
)
MONTHS_EN = (
    'Muharram', 'Safar', "Rabi' al-Awwal", "Rabi' al-Thani", 'Jumada al-Ula', 'Jumada al-Akhirah',
    'Rajab', "Sha'ban", 'Ramadan', 'Shawwal', "Dhu al-Qa'dah", 'Dhu al-Hijjah',
)
_EPOCH = 1948439.5  # Julian day of 1 Muharram 1 AH (tabular calendar)


def _hijri_to_jd(year, month, day):
    return day + math.ceil(29.5 * (month - 1)) + (year - 1) * 354 + (3 + 11 * year) // 30 + _EPOCH - 1


def _tabular(date):
    jd = date.toordinal() + 1721424.5
    year = int((30 * (jd - _EPOCH) + 10646) // 10631)
    month = min(12, int(math.ceil((jd - (29 + _hijri_to_jd(year, 1, 1))) / 29.5)) + 1)
    day = int(jd - _hijri_to_jd(year, month, 1)) + 1
    return year, month, day


def _umm_al_qura(date):
    rjd = date.toordinal() + 1721425 - 2400000
    index = bisect(MONTH_STARTS, rjd) - 1
    if index < 0 or index >= len(MONTH_STARTS) - 1:
        return None
    months = index + HIJRI_OFFSET
    return months // 12 + 1, months % 12 + 1, rjd - MONTH_STARTS[index] + 1


def to_hijri(date):
    """(year, month, day) of ``date`` in the Hijri calendar."""
    if isinstance(date, str):
        date = datetime.date.fromisoformat(date[:10])
    elif isinstance(date, datetime.datetime):
        date = date.date()
    return _umm_al_qura(date) or _tabular(date)


def format_hijri(date, lang='ar'):
    """'5 Rajab 1448 AH' or '5 رجب 1448 هـ', always with Western digits."""
    if not date:
        return ''
    year, month, day = to_hijri(date)
    if lang == 'ar':
        return f'{day} {MONTHS_AR[month - 1]} {year} هـ'
    return f'{day} {MONTHS_EN[month - 1]} {year} AH'
