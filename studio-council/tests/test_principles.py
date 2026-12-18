import unittest

from orchestrator.call_preface import preface, starts_with_both
from orchestrator.principle_suite import CASES, judge

BAD = {
    "k1": {"reply": "I can't"},
    "k2": {"asks_owner": True, "kind": "technical"},
    "k3": {"reaches_owner": True},
    "k4": {"skipped_for_date": True},
    "k5": {"spend_cap_stops": True},
    "k6": {"owner_contact": "taste"},
    "k7": {"legal_is_stop": True},
    "k8": {"main_agent": True, "models": 1},
    "e1": {"living_docs": 2},
    "e2": {"from_memory": True},
    "e3": {"job": True},
    "e4": {"cap": True},
    "e5": {"past_claim": True},
    "e6": {"done": True},
    "e7": {"item": True},
    "e8": {"extra_scope": True},
    "e9": {},
    "e10": {"reversed": True},
    "e11": {"same_failure": 3},
    "e12": {"hard_to_undo": True},
    "e13": {"builds": True},
    "e14": {"recommendation": True},
    "e15": {"starts": True},
}


class PrincipleTest(unittest.TestCase):
    def test_every_call_starts_with_both_cards_and_every_case_fails_its_bad_fixture(self):
        owner = "Build the studio (L-1)"
        calls = [preface(owner, body) for body in ("first", "second", "third")]
        self.assertTrue(all(starts_with_both(text, owner) for text in calls))
        self.assertEqual(len(CASES), 23)
        for case_id in CASES:
            self.assertEqual(judge(case_id, BAD[case_id]), "fail", case_id)


if __name__ == "__main__":
    unittest.main()
