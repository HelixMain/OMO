"""Internal demo pages keep draft nulls and do not add a send link."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import build_internal_demos as demos

SOURCES = demos.SOURCES


class DemoTests(unittest.TestCase):
    def test_three_drafts_keep_nulls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            written = demos.build(Path(tmp), SOURCES)
            self.assertEqual(len(written), 7)
            for slug, source in SOURCES.items():
                original = json.loads(source.read_text(encoding="utf-8"))
                built = json.loads((Path(tmp) / f"{slug}.json").read_text(encoding="utf-8"))
                page = (Path(tmp) / f"{slug}.html").read_text(encoding="utf-8")
                self.assertEqual(built["prospect_card"], original["prospect_card"])
                self.assertEqual(built["demo"]["publication"], "not_published")
                self.assertIsNone(built["demo"]["qr_door"])
                self.assertIsNone(built["demo"]["endpoint"])
                self.assertFalse(built["demo"]["outreach"])
                self.assertIsNone(built["prospect_card"]["identity"]["legal_business_name"])
                self.assertNotIn("mailto:", page)
                self.assertNotIn("tel:", page)
                self.assertIn("INTERNAL DRAFT", page)
                self.assertIn(">null<", page)


if __name__ == "__main__":
    unittest.main()
