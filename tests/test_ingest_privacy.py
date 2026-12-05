import tempfile
import unittest
from datetime import date
from pathlib import Path

from helpers import EXAMPLE_CSV

from churn_autopsy.ingest import InputError, auto_map, load_accounts, parse_accounts, parse_date, parse_money
from churn_autopsy.privacy import account_label, assign_labels, mask_account_name, redact


class IngestTests(unittest.TestCase):
    def test_example_loads_with_auto_mapping(self):
        accounts, mapping = load_accounts(EXAMPLE_CSV)
        self.assertEqual(len(accounts), 40)
        self.assertEqual(mapping.columns["exit_survey"], ["exit_reason"])
        self.assertEqual(mapping.columns["usage"], ["logins_30d"])
        first = accounts[0]
        self.assertEqual(first.mrr, 1180.0)
        self.assertEqual(first.signup_date, date(2024, 2, 12))
        self.assertAlmostEqual(first.tenure_months, 31.6)

    def test_explicit_mapping_and_concatenation(self):
        text = "Org,Why,T1,T2,ARR\nX,too expensive,crash,outage,12000\n"
        accounts, mapping = parse_accounts(
            text, {"account_id": ["Org"], "exit_survey": ["Why"], "tickets": ["T1", "T2"]}
        )
        self.assertEqual(accounts[0].texts["tickets"], "crash | outage")
        self.assertEqual(accounts[0].mrr, 1000.0)  # ARR / 12

    def test_unknown_column_raises(self):
        with self.assertRaises(InputError):
            parse_accounts("a,b\n1,2\n", {"exit_survey": ["Nope"]})

    def test_no_text_columns_raises(self):
        with self.assertRaises(InputError):
            parse_accounts("id,mrr\n1,2\n")

    def test_semicolon_delimiter(self):
        accounts, _ = parse_accounts("id;reason;mrr\n7;budget cuts;99\n")
        self.assertEqual(accounts[0].texts["exit_survey"], "budget cuts")

    def test_parsers(self):
        self.assertEqual(parse_money("$1,240.50"), 1240.5)
        self.assertEqual(parse_money("n/a"), 0.0)
        self.assertEqual(parse_date("03/04/2026"), date(2026, 3, 4))
        self.assertEqual(parse_date("2026-03-04T10:00:00Z"), date(2026, 3, 4))
        self.assertIsNone(parse_date("someday"))

    def test_auto_map_case_insensitive(self):
        m = auto_map(["Customer ID", "Cancellation Reason", "MRR"])
        self.assertEqual(m.columns["account_id"], ["Customer ID"])
        self.assertEqual(m.columns["exit_survey"], ["Cancellation Reason"])

    def test_missing_file(self):
        with self.assertRaises(InputError):
            load_accounts(Path(tempfile.gettempdir()) / "definitely-missing-churn.csv")


class PrivacyTests(unittest.TestCase):
    def test_labels_are_stable_and_unique(self):
        self.assertEqual(account_label("CUS-1"), account_label("CUS-1"))
        self.assertNotEqual(account_label("CUS-1", salt="a"), account_label("CUS-1", salt="b"))
        labels = assign_labels([f"id{i}" for i in range(2000)])
        self.assertEqual(len(set(labels.values())), 2000)

    def test_redact_pii(self):
        out = redact("Our champion Priya left. Mail jo@x.example or +1 (415) 555-0134 on 2026-03-04. Paid $1,240.")
        self.assertNotIn("Priya", out)
        self.assertNotIn("jo@x.example", out)
        self.assertNotIn("555", out)
        self.assertIn("2026-03-04", out)
        self.assertIn("$1,240", out)

    def test_redact_names_list(self):
        self.assertEqual(redact("ask dana whitfield", ["Dana Whitfield"]), "ask [name]")

    def test_mask_account_name(self):
        self.assertEqual(mask_account_name("Acme Co loved it", "Acme Co"), "[account] loved it")


if __name__ == "__main__":
    unittest.main()
