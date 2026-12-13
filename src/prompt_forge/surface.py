"""Detect work that operates a live web UI rather than implementing one."""

from __future__ import annotations

import re

# A surface that can be either operated or implemented.
_SURFACE_PATTERNS = (
    r"\b(?:browser|chromium|chrome|playwright|puppeteer|selenium)\b",
    r"\bweb\s*ui\b",
    r"\bui\b",
    r"\bdashboards?\b",
    r"\badmin\s+(?:console|panel)\b",
    r"\b(?:control|management)\s+panel\b",
    r"\bportal\b",
    r"瀏覽器",
    r"網頁介面",
    r"介面",
    r"控制台|後台",
)

# An action that only makes sense against a rendered UI.
_ACTION_PATTERNS = (
    r"\bopen\b(?![\s-]+source\b)",
    r"\b(?:navigate(?:\s+to)?|go\s+to|visit|log(?:s|ged|ging)?\s*(?:in|into)|sign(?:s|ed|ing)?\s*in|click|tap|press|toggle|fill|submit|upload|download|screenshot|capture|scrape|operate)\b",
    r"\bread\s+(?:it|the\s+[\w-]+)\s+back\b",
    r"\bread\s+back\b",
    r"\bverify\s+.{0,48}\b(?:in|on)\s+(?:the\s+)?(?:ui|browser|dashboard|console|portal)\b",
    r"\b(?:change|update|set|edit|delete)\b.{0,48}\b(?:setting|field|toggle|record|user|role|permission|value)\b",
    r"開啟|打開|登入|點選|點擊|填寫|切換|截圖|讀回|操作|修改|更改",
)

# Source-code work can mention a UI noun without needing a browser operator.
_IMPLEMENTATION_PATTERNS = (
    r"\b(?:implement|refactor|component|function|class|module|unit\s*tests?|regression\s*tests?|test\s*suite|tests?|testing|repository|repo|codebase|code|pull\s*request|\bpr\b|compatibility|frontend|backend)\b",
    r"實作|實做|重構|元件|程式碼|專案|單元測試|回歸測試|相容",
)

_BROWSER_TOOL_PATTERNS = (
    r"\b(?:browser|chrome|chromium|playwright|puppeteer|selenium)\b",
    r"瀏覽器",
)


def _contains(text: str, patterns: tuple[str, ...]) -> bool:
    return any(re.search(pattern, text, flags=re.IGNORECASE) for pattern in patterns)


def looks_like_browser_operation(text: str, task_type: str | None = None) -> bool:
    """Return True only when the request drives an existing web UI.

    A dashboard/UI noun alone is not enough, because building or testing one is
    a coding task. Require an operator action, and keep source-implementation
    requests on the coding path unless they name browser tooling explicitly.
    """
    if not _contains(text, _SURFACE_PATTERNS):
        return False
    if not _contains(text, _ACTION_PATTERNS):
        return False
    if (
        task_type == "coding"
        and _contains(text, _IMPLEMENTATION_PATTERNS)
        and not _contains(text, _BROWSER_TOOL_PATTERNS)
    ):
        return False
    return True
