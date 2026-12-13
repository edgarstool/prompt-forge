"""Detect work that operates a live web UI rather than implementing one."""

from __future__ import annotations

import re

# A surface that can be either operated or implemented.
_SURFACE = (
    r"\b(?:browser|chromium|chrome|playwright|puppeteer|selenium)\b",
    r"\bweb\s*ui\b",
    r"\bui\b",
    r"\bdashboards?\b",
    r"\badmin\s+(?:console|panel)\b",
    r"\b(?:control|management)\s+panel\b",
    r"\bportal\b",
    r"\bconsole\b",
    r"瀏覽器",
    r"網頁介面",
    r"使用者介面",
    r"前端介面",
    r"控制台",
    r"後台",
)

# A document is a thing you open or read, not a UI you operate.
_DOC_OBJECT = (
    r"(?:readme|docs?|documentation|guide|manual|report|spec|changelog|"
    r"release\s+notes|說明|文件|指南|報告|規格|手冊)"
)

# Things a person changes on a rendered screen.
_UI_OBJECT = (
    r"(?:settings?|fields?|forms?|buttons?|menus?|dialogs?|panels?|widgets?|"
    r"cards?|columns?|tabs?|toggles?|checkboxes?|dropdowns?|inputs?|filters?|"
    r"records?|users?|roles?|permissions?|values?|thresholds?|alerts?|flags?|"
    r"accounts?|profiles?|members?|plans?|invoices?|pages?|screens?|views?|"
    r"changes?|dashboards?|設定|欄位|按鈕|選單|角色|權限|使用者|數值|閾值|"
    r"面板|卡片|旗標|開關|帳號|密碼|郵件)"
)

# Things that live in source code, not on a screen.
_IMPL_OBJECT = (
    r"(?:components?|handlers?|functions?|classes?|modules?|tests?|test\s+data|"
    r"validation|api|schema|endpoint|repository|repo|codebase|"
    r"pull\s+request|\bpr\b|file)"
)

# Actions that only make sense against a rendered UI.
_NAV_ACTION = (
    r"(?:open(?![\s-]+source\b)|navigate(?:\s+to)?|go\s+to|visit|"
    r"log(?:s|ged|ging)?\s+in|log\s+into|sign(?:s|ed|ing)?\s+in|"
    r"click|tap|hover|drag|screenshot|capture|scrape|"
    r"開啟|打開|登入|點選|點擊|截圖|讀回)"
)

# Actions that mutate state; these need a concrete UI object to count.
_MUTATE_ACTION = (
    r"(?:create|switch|enable|disable|configure|rename|assign|approve|reject|move|"
    r"reset|save|apply|delete|remove|edit|change|update|set|toggle|fill|"
    r"submit|upload|download|press|建立|改成|改為|調成|設定|調整|啟用|停用|"
    r"刪除|新增|移除|重新命名|指派|核准|移動|修改|更改)"
)

# Creating a UI artifact is implementation, even if the same sentence also
# mentions changing settings on it.
_CREATE_VERB = (
    r"(?:build|create|add|implement|migrate|develop|write|scaffold|refactor|"
    r"建立|新增|實作|實做|遷移|重構|撰寫)"
)

_ARTIFACT = (
    r"(?:\bui\b|\bweb\s*ui\b|\bdashboards?\b|\bpages?\b|\bscreens?\b|\bviews?\b|"
    r"\binterfaces?\b|\bcomponents?\b|\bapps?\b|\bapplications?\b|\bfrontend\b|"
    r"介面|控制台|後台|前端)"
)

_SURFACE_RE = "|".join(_SURFACE)


def _search(text: str, pattern: str) -> bool:
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


def _creates_ui_artifact(text: str) -> bool:
    return _search(text, _CREATE_VERB + r".{0,40}" + _ARTIFACT)


def looks_like_ui_implementation(text: str) -> bool:
    """Return True when the request asks to build a UI artifact.

    This is deliberately independent of the upstream intent label: a sentence
    like "Create a dashboard and update the user role" is implementation work
    even when the classifier called it research. The create verb must open the
    request so a research question ("how to build a dashboard") stays research.
    """
    return re.search(
        r"^\s*(?:(?:please|can you|could you|would you)\s+)?"
        + _CREATE_VERB
        + r"\s*.{0,60}"
        + _ARTIFACT,
        text,
        flags=re.IGNORECASE,
    ) is not None


def looks_like_browser_operation(text: str, task_type: str | None = None) -> bool:
    """Return True only when the request drives an existing web UI.

    The decision is an action/object pair, not a keyword count: a UI surface
    must be present, a navigation action must target it, or a mutating action
    must target a concrete UI control. A surface noun used to qualify a
    document ("dashboard documentation") is not a UI, and code objects such as
    a click handler stay on the coding path.
    """
    if not _search(text, _SURFACE_RE):
        return False

    doc = re.search(r"(?:" + _SURFACE_RE + r")\s+(?:user\s+|api\s+)?" + _DOC_OBJECT + r"\b",
                    text, flags=re.IGNORECASE)
    if doc:
        masked = text[:doc.start()] + " " * (doc.end() - doc.start()) + text[doc.end():]
        if not _search(masked, _SURFACE_RE):
            return False
        text = masked

    for m in re.finditer(_NAV_ACTION, text, flags=re.IGNORECASE):
        after = text[m.end():m.end() + 60]
        if _search(after, _SURFACE_RE):
            if re.search(r"(?:" + _SURFACE_RE + r")\s+(?:component|file|code|test|source)",
                         after, flags=re.IGNORECASE):
                continue
            return True
        if _search(after, _UI_OBJECT):
            return True
        before = text[max(0, m.start() - 40):m.start()]
        if _search(before, _SURFACE_RE) and not _search(after[:30], _IMPL_OBJECT):
            return True

    if _creates_ui_artifact(text):
        return False

    for m in re.finditer(_MUTATE_ACTION, text, flags=re.IGNORECASE):
        if _search(text[m.end():m.end() + 60], _UI_OBJECT):
            return True
        before = text[max(0, m.start() - 40):m.start()]
        if _search(before, _UI_OBJECT):
            return True

    return False
