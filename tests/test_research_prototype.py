import unittest

from research_prototype import describe_synthetic_case


class ResearchPrototypeTests(unittest.TestCase):
    def test_describes_only_built_in_synthetic_examples(self) -> None:
        description = describe_synthetic_case("SYNTHETIC-001")

        self.assertIn("synthetic example only", description)
        self.assertIn("No risk estimate", description)
        self.assertIn("not an approved model input set", description)

    def test_rejects_unknown_case_without_displaying_user_data(self) -> None:
        self.assertEqual(
            describe_synthetic_case("patient@example.com"),
            "Choose one of the built-in synthetic examples.",
        )


if __name__ == "__main__":
    unittest.main()
