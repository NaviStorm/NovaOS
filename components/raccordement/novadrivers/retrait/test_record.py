#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Regression for the first 05C tip check, using the original export record."""
import json
import unittest

from verify_tip import HERE, check_export_record


class AttributeRecord(unittest.TestCase):
    def test_round_trip_and_changed_value(self):
        raw = (HERE / "export.json").read_bytes()
        observed = json.loads(raw)
        rows = [tuple(row) for row in observed["attributes"]]
        observed["attributes"] = rows
        check_export_record(observed, raw)
        path, key, value = rows[0]
        rows[0] = (path, key, value + "-changed")
        with self.assertRaisesRegex(ValueError, "archive and attributes"):
            check_export_record(observed, raw)


if __name__ == "__main__":
    unittest.main()
