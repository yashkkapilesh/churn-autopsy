import copy
import json
import unittest

from helpers import TAX

from churn_autopsy.taxonomy import TaxonomyError, compile_phrase, default_taxonomy_text, parse_taxonomy


class TaxonomyTests(unittest.TestCase):
    def test_default_has_required_causes(self):
        ids = [c.id for c in TAX.causes]
        for cid in (
            "pricing",
            "missing_feature",
            "bugs",
            "onboarding",
            "competitor",
            "budget",
            "champion_left",
            "support",
            "project_ended",
            "low_usage",
            "unknown",
        ):
            self.assertIn(cid, ids)
        for c in TAX.causes:
            self.assertTrue(c.actions, c.id)
            self.assertTrue(c.epitaph, c.id)

    def test_phrase_wildcard_and_boundaries(self):
        p = compile_phrase("expens*")
        self.assertTrue(p.search("Way too EXPENSIVE"))
        self.assertFalse(compile_phrase("api").search("rapid"))
        self.assertTrue(compile_phrase("in-house").search("built in house"))
        self.assertTrue(compile_phrase("can't afford").search("we can’t afford"))

    def test_validation_errors(self):
        base = json.loads(default_taxonomy_text())
        bad = copy.deepcopy(base)
        bad["causes"][0]["id"] = "Bad Id"
        with self.assertRaises(TaxonomyError):
            parse_taxonomy(bad)
        bad = copy.deepcopy(base)
        bad["causes"][0]["rules"][0]["weight"] = 99
        with self.assertRaises(TaxonomyError):
            parse_taxonomy(bad)
        bad = copy.deepcopy(base)
        bad["unknown_cause"] = "nope"
        with self.assertRaises(TaxonomyError):
            parse_taxonomy(bad)
        bad = copy.deepcopy(base)
        bad["causes"].append(copy.deepcopy(bad["causes"][0]))
        with self.assertRaises(TaxonomyError):
            parse_taxonomy(bad)

    def test_custom_cause_is_pluggable(self):
        data = json.loads(default_taxonomy_text())
        data["causes"].insert(
            0,
            {
                "id": "payment_failed",
                "label": "Involuntary (payment failed)",
                "preventable": "preventable",
                "actions": ["Fix dunning"],
                "rules": [{"phrase": "card declined", "weight": 3}],
            },
        )
        tax = parse_taxonomy(data)
        from helpers import acct

        from churn_autopsy.classify import classify

        self.assertEqual(classify(acct("Card declined twice"), tax).primary, "payment_failed")


class ExampleSyncTests(unittest.TestCase):
    def test_packaged_example_matches_examples_dir(self):
        from helpers import ROOT

        public = ROOT / "examples" / "plotline-churn.csv"
        if not public.exists():
            self.skipTest("examples/ not present")
        packaged = ROOT / "src" / "churn_autopsy" / "data" / "example_churn.csv"
        self.assertEqual(public.read_bytes(), packaged.read_bytes())


if __name__ == "__main__":
    unittest.main()
