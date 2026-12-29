import sqlite3
import tempfile
import unittest
from io import StringIO
from pathlib import Path

from importer import ingest


class ImportTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "test.db"

    def load(self, text):
        return ingest(self.db, StringIO("event_id,service,state\n" + text))

    def test_replay(self):
        self.assertEqual(self.load("1,api,up\n1,api,up"), 1)
        self.assertEqual(self.load("1,api,up"), 0)

    def test_conflict_rolls_back_entire_batch(self):
        self.load("1,api,up")
        with self.assertRaises(ValueError):
            self.load("2,worker,up\n1,api,down")
        self.assertEqual(self.load("2,worker,up\n1,api,up"), 1)

    def test_malformed_input(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.load("1,api,unknown")
        with self.assertRaises(ValueError):
            self.load("1,,down")

    def test_bad_fields_identified(self):
        with self.assertRaisesRegex(ValueError, "Missing service at line 2"):
            self.load("1,,up")
        with self.assertRaisesRegex(ValueError, "Extra columns at line 2"):
            self.load("1,api,up,extra")
