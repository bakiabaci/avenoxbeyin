"""Regression test for table cells with 1Password/token prices and uppercase K/M price units."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'template/.claude/scripts'))
from beyin_v3_secrets import redact, secret_field


INNOCENT = (
    '| Şifre | 1Password |',
    "| Şifre | 1Password'da |",
    "| Şifre | 1Password’da |",
    '| Token | $15.00/milyon |',
    '| Token | $3.00/1M |',
    '| Token | $0.50/1K |',
    '| **Token** | $15.00/milyon |',
    'Token (fiyat): €3.00/1M',
    'Token (fiyat): $3.00/1M',
    'Token (fiyat): $0.50/1K',
    'Token (fiyat): ₺150.00/1M',
)

REDACTED = (
    ('| Şifre | 1PasswordSecret |', '1PasswordSecret'),
    ('| Şifre | MySecret123 |', 'MySecret123'),
    ('| Şifre | Password2026 |', 'Password2026'),
    ('| Şifre | $15.00/milyon |', '$15.00/milyon'),
    ('| api_token | $15.00/milyon |', '$15.00/milyon'),
    ('Token (fiyat): tok_1234567890', 'tok_1234567890'),
    ('Token (fiyat): $3.00/aB12cD', '$3.00/aB12cD'),
    ('Şifre (fiyat): $3.00/1M', '$3.00/1M'),
)


class SecretsTableAndPriceUnitTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='beyin-secrets-table-price-')
        self.addCleanup(self.tmp.cleanup)
        self.state = Path(self.tmp.name)

    def test_innocent_table_cells_and_price_units_stay_text(self):
        for text in INNOCENT:
            with self.subTest(text=text):
                self.assertEqual(redact(text, self.state), (text, 0))
                self.assertIsNone(secret_field({'note': text}, self.state, 'note'))

    def test_credentials_and_non_token_labels_keep_masking(self):
        for text, secret in REDACTED:
            with self.subTest(text=text):
                shown, count = redact(text, self.state)
                self.assertGreaterEqual(count, 1, shown)
                self.assertNotIn(secret, shown)


if __name__ == '__main__':
    unittest.main()
