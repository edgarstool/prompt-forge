import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from prompt_forge.pipeline import run_pipeline  # noqa: E402


CODING_WITH_UI_NOUNS = (
    "Add a settings dashboard UI to the React app, implement the page, and run the tests.",
    "Implement a dashboard component and add unit tests.",
    "Build a Grafana dashboard for API latency and add tests.",
    "Fix browser compatibility in the checkout page and add a regression test.",
    "Add a Playwright end-to-end test for the checkout flow.",
    "給 Codex 一個任務，建立 read-only dashboard UI 並測試。",
)

LIVE_UI_OPERATIONS = (
    "Open the Cloudflare dashboard in Chrome, change the setting, and read it back.",
    "Log into the admin console and update the user's role.",
    "打開 Chrome 登入 Cloudflare 控制台，改設定後讀回狀態。",
)


class BrowserRoutingTests(unittest.TestCase):
    def test_code_implementation_requests_stay_on_the_coding_path(self):
        for request in CODING_WITH_UI_NOUNS:
            with self.subTest(request=request):
                result = run_pipeline({"request": request})
                self.assertEqual(result.composition.meta["execution_mode"], "BUILD")
                self.assertEqual(result.route.recommended_agent, "codex")
                self.assertNotIn("browser", result.route.supporting_tools)
                self.assertNotIn(
                    "Use the authenticated browser/operator surface",
                    result.composition.sections["Execution Task"],
                )
                self.assertTrue(result.evaluation.passed)

    def test_live_ui_operations_still_route_to_browser_operator(self):
        for request in LIVE_UI_OPERATIONS:
            with self.subTest(request=request):
                result = run_pipeline({"request": request})
                self.assertEqual(result.composition.meta["execution_mode"], "BROWSER_OPERATOR")
                self.assertEqual(result.route.recommended_agent, "browser-operator")
                self.assertIn("browser", result.route.supporting_tools)
                self.assertIn(
                    "Read the affected UI state back",
                    result.composition.sections["Execution Task"],
                )
                self.assertTrue(result.evaluation.passed)

    def test_dashboard_research_is_not_a_browser_operation(self):
        for request in (
            "Compare cloud dashboard vendors for a small team.",
            "Find an open source browser automation library for the team.",
        ):
            with self.subTest(request=request):
                result = run_pipeline({"request": request})
                self.assertEqual(result.composition.meta["execution_mode"], "RESEARCH")
                self.assertEqual(result.route.recommended_agent, "chatgpt")
                self.assertNotIn("browser", result.route.supporting_tools)


if __name__ == "__main__":
    unittest.main()
