import unittest
from contextlib import redirect_stdout
from io import StringIO

from health import main, summarize


class HealthTests(unittest.TestCase):
    def test_counts_by_service(self):
        lines = ['{"service":"api","status":499}', '{"service":"api","status":500}',
                 '{"service":"worker","status":200}']
        result = summarize(iter(lines))
        self.assertEqual(result["services"]["api"], {"requests": 2, "server_errors": 1})
        self.assertEqual(result["services"]["worker"]["server_errors"], 0)

    def test_rejects_invalid_events(self):
        lines = ['null', '{}', 'bad', '{"service":"bad name","status":200}',
                 '{"service":"api","status":true}', '{"service":"api","status":600}']
        self.assertEqual(summarize(lines), {"invalid": 6, "services": {}})

    def test_exit_codes_and_redaction(self):
        good = '{"service":"api","status":200,"note":"do-not-echo"}'
        bad = '{"service":"api","status":503}'
        for rows, code in [([], 2), ([good], 0), ([bad], 1), ([bad, "broken"], 2)]:
            with self.subTest(rows=rows), redirect_stdout(StringIO()) as output:
                self.assertEqual(main(rows), code)
                self.assertNotIn("do-not-echo", output.getvalue())

    def test_unknown_service_and_boundaries(self):
        self.assertEqual(summarize(['{"service":"other","status":200}'])["invalid"], 1)
        result = summarize(['{"service":"other","status":599}'], {"other"})
        self.assertEqual(result["services"]["other"]["server_errors"], 1)
