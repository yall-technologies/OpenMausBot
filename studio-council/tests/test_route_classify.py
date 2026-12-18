import unittest

from orchestrator.route_classify import classify

FIXTURES = [
    ("build a page", "page"),
    ("add an api route", "api_route"),
    ("write the db migration", "db_migration"),
    ("fix the bug", "bug_fix"),
    ("refactor the module", "refactor"),
    ("research the rule", "research"),
    ("edit the copy", "copy"),
    ("data report for barns", "data_report"),
    ("vision check the screen", "vision_check"),
    ("a small chore", "chore"),
    ("new idea for feed", "idea"),
    ("ui component button", "ui_component"),
    ("security policy", "policy"),
    ("test writing for gates", "test_writing"),
    ("another page header", "page"),
    ("migration for users", "db_migration"),
    ("bug fix the login", "bug_fix"),
    ("refactor names", "refactor"),
    ("research owners", "research"),
    ("copy the label", "copy"),
]


class RouteClassifyTest(unittest.TestCase):
    def test_labels_overrides_and_vision(self):
        right = sum(1 for text, kind in FIXTURES if classify(text)["task_kind"] == kind)
        self.assertGreaterEqual(right, 17)
        self.assertEqual(classify("touch the migration", said={"risk": "low"})["risk"], "high")
        self.assertTrue(classify("page", image=True)["needs_vision"])
        raised = classify("page", said={"size": "L", "risk": "high"})
        self.assertEqual(raised["size"], "L")
        self.assertEqual(raised["risk"], "high")


if __name__ == "__main__":
    unittest.main()
