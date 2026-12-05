import unittest
from datetime import date

from helpers import TAX, acct

from churn_autopsy.classify import classify, is_negated, snippet_for


class ClassifyTests(unittest.TestCase):
    def test_pricing_primary_with_verbatim_evidence(self):
        c = classify(acct("Honestly it was too expensive after the renewal."), TAX)
        self.assertEqual(c.primary, "pricing")
        ev = [e for e in c.evidence if e.cause == "pricing"]
        self.assertEqual(ev[0].phrase, "too expensive")
        self.assertEqual(ev[0].snippet, "Honestly it was too expensive after the renewal.")

    def test_longest_phrase_wins_no_double_count(self):
        c = classify(acct("too expensive"), TAX)
        self.assertEqual(len([e for e in c.evidence if e.cause == "pricing"]), 1)
        self.assertEqual(c.scores["pricing"], 3.0)

    def test_pre_negation_ignored_and_reported(self):
        c = classify(acct("We never had any bugs. We moved because the champion left."), TAX)
        self.assertEqual(c.primary, "champion_left")
        self.assertEqual(c.scores.get("bugs", 0), 0)
        self.assertTrue(any(e.cause == "bugs" and e.negated for e in c.ignored))

    def test_post_negation(self):
        c = classify(acct("Price was not the issue. The missing Salesforce integration was."), TAX)
        self.assertEqual(c.scores["pricing"], 0)
        self.assertEqual(c.primary, "missing_feature")

    def test_negation_does_not_cross_clause(self):
        # "No," is its own clause; the pricing phrase must still count.
        c = classify(acct("No, honestly it was too expensive."), TAX)
        self.assertEqual(c.primary, "pricing")

    def test_absence_phrase_is_not_negated(self):
        c = classify(acct("No SSO, and our security team requires it."), TAX)
        self.assertEqual(c.primary, "missing_feature")

    def test_competitor_name_capture(self):
        c = classify(acct("We switched to PlanHive. Honestly the support was great."), TAX)
        self.assertEqual(c.primary, "competitor")
        self.assertEqual(c.competitor, "PlanHive")
        self.assertEqual(c.scores.get("support", 0), 0)

    def test_known_competitor_list(self):
        from churn_autopsy.taxonomy import load_taxonomy

        tax = load_taxonomy(None, ["Acme Boards"])
        c = classify(acct("Leadership decided acme boards fits better"), tax)
        self.assertEqual(c.competitor, "Acme Boards")
        self.assertEqual(c.primary, "competitor")

    def test_never_activated_usage_signal(self):
        a = acct("", signup_date=date(2026, 1, 1), last_login=date(2026, 1, 5), cancel_date=date(2026, 3, 1))
        c = classify(a, TAX)
        self.assertEqual(c.primary, "onboarding")
        self.assertTrue(c.signals[0].startswith("Last login was 4 day(s) after signup"))

    def test_idle_usage_signal(self):
        a = acct("", signup_date=date(2025, 1, 1), last_login=date(2026, 1, 1), cancel_date=date(2026, 4, 1))
        c = classify(a, TAX)
        self.assertEqual(c.primary, "low_usage")

    def test_unknown_when_no_signal(self):
        c = classify(acct("See attached."), TAX)
        self.assertEqual(c.primary, "unknown")
        self.assertEqual(c.confidence, 0.0)
        self.assertEqual(c.confidence_label, "none")

    def test_contributing_and_confidence(self):
        c = classify(acct("Too expensive, and the app kept crashing during outages."), TAX)
        self.assertEqual(c.primary, "bugs")
        self.assertIn("pricing", c.contributing)
        self.assertTrue(0 < c.confidence < 1)

    def test_stated_vs_inferred_note(self):
        a = acct("Too expensive.", tickets="crashed again | outage | data loss | stopped working")
        c = classify(a, TAX)
        self.assertEqual(c.stated_cause, "pricing")
        self.assertNotEqual(c.primary, "pricing")
        self.assertTrue(any("Stated reason" in n for n in c.notes))

    def test_exit_survey_outweighs_ticket_noise(self):
        c = classify(acct("budget cuts", tickets="outage"), TAX)
        self.assertEqual(c.primary, "budget")
        self.assertIn("bugs", c.contributing)

    def test_tie_breaks_to_stated_cause(self):
        from churn_autopsy.taxonomy import parse_taxonomy

        raw = dict(TAX.raw, field_weights={"exit_survey": 1, "tickets": 1, "csm_notes": 1})
        tax = parse_taxonomy(raw)
        # pricing comes first in taxonomy order, but budget is what the customer stated.
        c = classify(acct("budget cuts", tickets="overpriced"), tax)
        self.assertEqual(c.scores["budget"], c.scores["pricing"])
        self.assertEqual(c.primary, "budget")

    def test_deterministic(self):
        a = acct("Too expensive and buggy, we switched to Gantry.", tickets="crash", notes="champion left")
        first = classify(a, TAX)
        for _ in range(5):
            again = classify(a, TAX)
            self.assertEqual(first.scores, again.scores)
            self.assertEqual(first.primary, again.primary)

    def test_curly_apostrophes(self):
        c = classify(acct("We weren’t using it anymore."), TAX)
        self.assertEqual(c.primary, "low_usage")

    def test_snippet_trims_long_sentences(self):
        text = "word " * 100 + "too expensive " + "word " * 100
        start = text.index("too expensive")
        snip = snippet_for(text, start, start + 13, max_len=60)
        self.assertIn("too expensive", snip)
        self.assertTrue(snip.startswith("…") and snip.endswith("…"))

    def test_is_negated_window(self):
        text = "not at all, really, the price"
        self.assertFalse(is_negated(text, text.index("price"), len(text), TAX))


if __name__ == "__main__":
    unittest.main()
