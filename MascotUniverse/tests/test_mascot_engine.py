import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))
from mascot_engine import MascotEngine, verified_execution_message


class MascotEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = MascotEngine()

    def test_registers_six_unique_characters(self):
        self.assertEqual(len(self.engine.characters), 6)
        self.assertEqual(len({c.id for c in self.engine.characters}), 6)

    def test_specialist_routing(self):
        cases = {
            "Explain quaternions": "MathWise",
            "Create a 3D shape": "GeoFox",
            "Find this algorithm bug": "PatternPanda",
            "Give me a math challenge": "DragonMath",
            "Plan a science experiment": "SpaceCat",
            "Help me use KidTerm": "KT",
        }
        for request, expected in cases.items():
            with self.subTest(request=request):
                self.assertEqual(self.engine.route(request).character, expected)

    def test_preferred_character_is_respected(self):
        self.assertEqual(self.engine.route("Explain math", "GeoFox").character, "GeoFox")

    def test_build_actions_require_permission(self):
        plan = self.engine.route("Build and package my iPhone app")
        self.assertTrue(plan.permission_required)
        self.assertEqual(plan.execution_status, "not_started")

    def test_unknown_character_is_rejected(self):
        with self.assertRaises(ValueError):
            self.engine.route("hello", "Unknown")

    def test_no_unverified_success_claim(self):
        self.assertIn("not been verified", verified_execution_message({"status": "pending"}))
        self.assertIn("verified", verified_execution_message({"status": "success", "verified": True}))


if __name__ == "__main__":
    unittest.main()
