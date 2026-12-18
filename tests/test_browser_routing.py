import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from prompt_forge.pipeline import run_pipeline  # noqa: E402


BUILD_REQUESTS = (
    "Add a settings dashboard UI to the React app, implement the page, and run the tests.",
    "Implement a dashboard component and add unit tests.",
    "Build a Grafana dashboard for API latency and add tests.",
    "Fix browser compatibility in the checkout page and add a regression test.",
    "Add a Playwright end-to-end test for the checkout flow.",
    "Build a browser-based settings component with a click handler.",
    "Build a new UI and update the user settings.",
    "Create a dashboard and update the user role.",
    "Add a dashboard page and update the user settings.",
    "Migrate the dashboard and update the user profile.",
    "修改 API 介面以支援新欄位。",
    "Open the repo and build a dashboard UI.",
    "給 Codex 一個任務，建立 read-only dashboard UI 並測試。",
)

LIVE_UI_OPERATIONS = (
    "Open the Cloudflare dashboard in Chrome, change the setting, and read it back.",
    "Log into the admin console and update the user's role.",
    "Configure the user's role in the admin console.",
    "Enable SSO in the admin console.",
    "Create a user in the admin dashboard.",
    "View the user role in the dashboard.",
    "Switch the dashboard setting to strict.",
    "Enable the feature flag in the dashboard.",
    "Configure the dashboard alert threshold.",
    "Rename the dashboard widget.",
    "Delete the dashboard panel.",
    "Assign the role in the dashboard.",
    "Move the card to the next column in the dashboard.",
    "Open the pull request dashboard and approve the PR.",
    "Open the dashboard and verify the test account is disabled.",
    "Open the dashboard and update the test data.",
    "把控制台設定改成嚴格模式。",
    "打開 Chrome 登入 Cloudflare 控制台，改設定後讀回狀態。",
)

RESEARCH_REQUESTS = (
    "Compare cloud dashboard vendors for a small team.",
    "Find an open source browser automation library for the team.",
    "Open the portal README.",
    "Visit the admin console documentation.",
    "Open the dashboard documentation and read the API section.",
    "Download the dashboard report for last month.",
    "Update the dashboard user guide with the new screenshots.",
    "Open the README for the dashboard.",
    # The intent label for this one is imperfect; the guard here is that it must
    # not become a browser operator.
    "Fix the admin console login form validation.",
)


class BrowserRoutingTests(unittest.TestCase):
    def test_code_implementation_requests_stay_on_the_coding_path(self):
        for request in BUILD_REQUESTS:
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

    def test_documents_and_ui_noun_research_are_not_browser_operations(self):
        for request in RESEARCH_REQUESTS:
            with self.subTest(request=request):
                result = run_pipeline({"request": request})
                self.assertNotEqual(
                    result.composition.meta["execution_mode"], "BROWSER_OPERATOR"
                )
                self.assertNotEqual(result.route.recommended_agent, "browser-operator")
                self.assertNotIn("browser", result.route.supporting_tools)

    def test_router_and_compiler_agree_on_browser_ownership(self):
        for request in BUILD_REQUESTS + LIVE_UI_OPERATIONS + RESEARCH_REQUESTS:
            with self.subTest(request=request):
                result = run_pipeline({"request": request})
                is_browser = result.composition.meta["execution_mode"] == "BROWSER_OPERATOR"
                self.assertEqual(is_browser, "browser" in result.route.supporting_tools)
                self.assertEqual(
                    is_browser, result.route.recommended_agent == "browser-operator"
                )


# A create verb is implementation only when the artifact is the thing created.
CREATION_AS_IMPLEMENTATION = (
    "Build a dashboard.",
    "Create a login form.",
    "Build a browser-based settings component with a click handler.",
    "Open the dashboard and implement a chart.",
    "Build a chart for the dashboard.",
    "建立一個後台管理介面。",
)

# The same verb with a destination: the artifact is where the record lives.
CREATION_WITH_A_DESTINATION = (
    "Add a user in the admin console.",
    "Add a new user in the dashboard.",
    "Create a new role in the dashboard.",
    "Create a new record in the dashboard.",
    "Create a user in the admin dashboard.",
)

# A document or a comparison is written, not operated.
CONTENT_REQUESTS = (
    "Create a report about the dashboard.",
    "Write a summary of the dashboard.",
    "Build a dashboard vendor comparison.",
    "Write a guide for the dashboard.",
)

# A code or config object heads the clause, so the work is code, not clicks.
CODE_OBJECT_REQUESTS = (
    "Rename the dashboard component.",
    "Delete the dashboard file.",
    "Update the dashboard settings in the config file.",
    "Open the dashboard settings file.",
    "Update the user validation logic in the dashboard.",
    "Edit the dashboard field mapping in the schema.",
)

# The code noun only modifies the UI object, so the operation stands.
CODE_NOUN_AS_MODIFIER = (
    "Open the pull request dashboard and approve the PR.",
    "Open the dashboard and verify the test account is disabled.",
)

READ_BACK_REQUESTS = (
    "Read back the current role from the admin console.",
    "Read the role back from the admin console.",
    "Read back the config from the dashboard.",
)

CONTROL_MUTATION_REQUESTS = (
    "Approve the request in the admin console.",
    "Add a new role in the admin console.",
)

CJK_LIVE_REQUESTS = (
    "切換後台設定。",
    "切換控制台設定。",
    "在後台切換使用者角色。",
    "在後台新增使用者。",
)

# A payload transfer moves bytes between systems; the surface only names the
# payload, so no live UI control is being operated.
TRANSFER_REQUESTS = (
    "Upload the dashboard export to S3.",
    "Download the dashboard export to the local drive.",
    "Save the dashboard export to a file.",
    "Upload the dashboard screenshot to the CDN.",
)

# The same transfer behind an explicit navigation routes as a live UI operation.
# That is a routing decision only; it does not approve moving the payload.
TRANSFER_AFTER_NAVIGATION = ("Open the dashboard and upload the export to S3.",)

# Any clause carrying source or test-execution work keeps the whole request off
# the browser path. A clean navigation clause does not lend a later clause its
# authority, and this set includes the case that used to route browser because
# "then run the tests" was never classified.
MIXED_NO_AUTHORITY = (
    "Open the dashboard and delete the test file.",
    "Go to the dashboard and edit the component code.",
    "Open the dashboard and run the tests.",
    "Open the dashboard and update the API schema.",
    "Open the dashboard and update the config file.",
    "Open the dashboard and update the user's role, then run the tests.",
)

# "set up" is a phrasal setup request, not "set a value"; least authority wins.
LEAST_AUTHORITY_REQUESTS = ("Set up the dashboard.",)

# A decision on a record is a UI action even though the record is code-shaped.
DECISION_REQUESTS = ("Open the pull request dashboard and approve the PR.",)

# A strong navigation verb with a prepositional object still names a live surface.
NAVIGATION_WITH_PREPOSITIONAL_OBJECT = (
    "Take a screenshot of the billing page in the portal.",
)

DOCUMENT_AND_ANALYSIS_REQUESTS = (
    "Open the dashboard documentation in Chrome.",
    "Read the dashboard settings documentation.",
    "Review the dashboard settings for security.",
)

# Each pair is the same surface with one cue changed; only the second is live UI.
CONTRAST_PAIRS = (
    ("Build a dashboard.", "Add a user in the admin console."),
    ("Create a dashboard and update the user role.", "Create a user in the admin dashboard."),
    ("Rename the dashboard component.", "Rename the dashboard widget."),
    ("Open the dashboard settings file.", "Open the dashboard settings page."),
    ("Review the dashboard settings for security.", "Review the user role in the dashboard."),
    ("Read the dashboard settings documentation.", "Read back the settings from the console."),
    ("Upload the dashboard export to S3.", "Open the dashboard and upload the export to S3."),
    ("建立一個後台管理介面。", "切換後台設定。"),
)


def _run(request):
    return run_pipeline({"request": request})


def _is_browser(result):
    return result.composition.meta["execution_mode"] == "BROWSER_OPERATOR"


class BrowserRoutingContrastTests(unittest.TestCase):
    """One test per routing rule, each with its opposite case."""

    def _assert_browser(self, requests):
        for request in requests:
            with self.subTest(request=request):
                result = _run(request)
                self.assertTrue(_is_browser(result), request)
                self.assertEqual(result.route.recommended_agent, "browser-operator")
                self.assertIn("browser", result.route.supporting_tools)
                # A UI route must not carry tools that can write source.
                self.assertFalse(
                    {"git", "github", "git-branch"} & set(result.route.supporting_tools),
                    f"browser route carried write tools: {result.route.supporting_tools}",
                )

    def _assert_not_browser(self, requests):
        for request in requests:
            with self.subTest(request=request):
                result = _run(request)
                self.assertFalse(_is_browser(result), request)
                self.assertNotEqual(result.route.recommended_agent, "browser-operator")
                self.assertNotIn("browser", result.route.supporting_tools)

    def test_creation_of_the_artifact_is_implementation(self):
        for request in CREATION_AS_IMPLEMENTATION:
            with self.subTest(request=request):
                result = _run(request)
                self.assertEqual(result.composition.meta["execution_mode"], "BUILD")
                self.assertEqual(result.route.recommended_agent, "codex")

    def test_creation_at_a_destination_is_a_ui_operation(self):
        self._assert_browser(CREATION_WITH_A_DESTINATION)

    def test_documents_and_comparisons_are_not_ui_operations(self):
        self._assert_not_browser(CONTENT_REQUESTS)

    def test_code_objects_stay_off_the_browser_path(self):
        self._assert_not_browser(CODE_OBJECT_REQUESTS)

    def test_code_noun_modifier_keeps_the_ui_operation(self):
        self._assert_browser(CODE_NOUN_AS_MODIFIER)

    def test_english_read_back_is_a_ui_operation(self):
        self._assert_browser(READ_BACK_REQUESTS)

    def test_control_mutations_are_ui_operations(self):
        self._assert_browser(CONTROL_MUTATION_REQUESTS)

    def test_chinese_switching_is_a_ui_operation(self):
        self._assert_browser(CJK_LIVE_REQUESTS)

    def test_mixed_clause_requests_get_no_browser_authority(self):
        self._assert_not_browser(MIXED_NO_AUTHORITY)

    def test_phrasal_setup_keeps_least_authority(self):
        self._assert_not_browser(LEAST_AUTHORITY_REQUESTS)

    def test_decision_on_a_record_is_a_ui_action(self):
        self._assert_browser(DECISION_REQUESTS)

    def test_navigation_with_a_prepositional_object_is_a_ui_operation(self):
        self._assert_browser(NAVIGATION_WITH_PREPOSITIONAL_OBJECT)

    def test_payload_transfers_are_not_ui_operations(self):
        self._assert_not_browser(TRANSFER_REQUESTS)
        self._assert_browser(TRANSFER_AFTER_NAVIGATION)

    def test_documents_and_judgements_are_not_ui_operations(self):
        self._assert_not_browser(DOCUMENT_AND_ANALYSIS_REQUESTS)

    def test_contrast_pairs_differ_on_the_changed_cue(self):
        for buildable, live in CONTRAST_PAIRS:
            with self.subTest(pair=(buildable, live)):
                self.assertFalse(_is_browser(_run(buildable)), buildable)
                self.assertTrue(_is_browser(_run(live)), live)

    def test_repeated_runs_are_stable(self):
        requests = (
            CREATION_AS_IMPLEMENTATION
            + CREATION_WITH_A_DESTINATION
            + CODE_OBJECT_REQUESTS
            + READ_BACK_REQUESTS
            + TRANSFER_REQUESTS
            + MIXED_NO_AUTHORITY
            + CJK_LIVE_REQUESTS
        )
        for request in requests:
            with self.subTest(request=request):
                first, second = _run(request), _run(request)
                self.assertEqual(
                    first.composition.meta["execution_mode"],
                    second.composition.meta["execution_mode"],
                )
                self.assertEqual(
                    first.route.recommended_agent, second.route.recommended_agent
                )
                self.assertEqual(
                    first.composition.sections["Execution Task"],
                    second.composition.sections["Execution Task"],
                )


if __name__ == "__main__":
    unittest.main()
