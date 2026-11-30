import base64
import binascii
import hashlib
import re
from datetime import datetime
from io import BytesIO

class KaspiValidationError(ValueError):
    pass

MAX_PDF = 2_000_000
ROW = re.compile(r'^\s*(\d{2}\.\d{2}\.(?:\d{4}|\d{2}))\s+([+−-])\s*((?:\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+)(?:[.,]\d{2})?)\s*(?:₸|KZT|тг\.?)\s+(.+?)\s*$', re.I)


def parse_lines(text):
    rows = []
    skipped = 0
    for line in text.splitlines():
        if not re.match(r'^\s*\d{2}\.\d{2}\.\d{2}', line):
            continue
        match = ROW.fullmatch(line)
        if not match:
            skipped += 1
            continue
        day, sign, amount, note = match.groups()
        try:
            day = datetime.strptime(day, '%d.%m.%Y' if len(day) == 10 else '%d.%m.%y').date().isoformat()
        except ValueError:
            skipped += 1
            continue
        amount = ''.join(amount.split()).replace(',', '.')
        if not re.fullmatch(r'\d{1,10}(?:\.\d{2})?', amount) or float(amount) <= 0 or float(amount) > 1_000_000_000:
            skipped += 1
            continue
        rows.append(dict(date=day, kind='income' if sign == '+' else 'expense',
                         amount=amount, note=note[:120]))
    return rows, skipped


def read_statement(encoded):
    if not isinstance(encoded, str) or len(encoded) > 2_666_668:
        raise KaspiValidationError('Choose a PDF up to 2 MB.')
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise KaspiValidationError('Invalid PDF upload.') from None
    if len(raw) > MAX_PDF or not raw.startswith(b'%PDF-'):
        raise KaspiValidationError('Choose a PDF up to 2 MB.')
    from pypdf import PdfReader
    try:
        pdf = PdfReader(BytesIO(raw))
        if pdf.is_encrypted or len(pdf.pages) > 40:
            raise ValueError
        text = '\n'.join(page.extract_text(extraction_mode='layout') or '' for page in pdf.pages)
    except Exception:
        raise KaspiValidationError('Could not read the PDF. Use an unlocked text statement of up to 40 pages.') from None
    rows, skipped = parse_lines(text)
    if not rows or len(rows) > 500:
        raise KaspiValidationError('No supported rows found, or the file has more than 500 operations.')
    return hashlib.sha256(raw).hexdigest(), rows, skipped
