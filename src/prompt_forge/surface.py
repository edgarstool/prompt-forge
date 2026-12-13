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

# Actions that only make sense against a rendered UI, including inspection.
_NAV_ACTION = (
    r"(?:open(?![\s-]+source\b)|navigate(?:\s+to)?|go\s+to|visit|"
    r"log(?:s|ged|ging)?\s+in|log\s+into|sign(?:s|ed|ing)?\s+in|"
    r"click|tap|hover|drag|screenshot|capture|scrape|"
    r"view|inspect|check|review|read|look\s+at|"
    r"開啟|打開|登入|點選|點擊|截圖|讀回|查看|檢視|檢查)"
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
_TARGET_RE = _SURFACE_RE + "|" + _UI_OBJECT

# A navigation verb binds to the surface or control it names, allowing a short
# noun phrase ("the admin console", "the user role") before the target.
_NAV_TARGET = re.compile(
    _NAV_ACTION
    + r"\s+(?:(?:the|a|an|this|that|my|your|our|its)\s+)?(?:[\w.'’-]+\s+){0,2}?"
    + r"(?:" + _TARGET_RE + r")",
    flags=re.IGNORECASE,
)

# Mutation may name a control or just locate the change at a surface.
_MUTATE_CONTROL = re.compile(
    _MUTATE_ACTION + r"\s+(?:(?:the|a|an|this|that|my|your|our|its)\s+)?"
    r"(?:[\w.'’-]+\s+){0,2}?(?:" + _UI_OBJECT + r")",
    flags=re.IGNORECASE,
)
_MUTATE_SURFACE = re.compile(
    _MUTATE_ACTION + r"\s+(?:(?:the|a|an|this|that|my|your|our|its)\s+)?"
    r"(?:[\w.'’-]+\s+){0,4}?(?:" + _SURFACE_RE + r")",
    flags=re.IGNORECASE,
)

_DOC_BEFORE_SURFACE = re.compile(
    r"(?:" + _DOC_OBJECT + r")\s+(?:for|of|about)\s+(?:the\s+|a\s+)?(?:" + _SURFACE_RE + r")",
    flags=re.IGNORECASE,
)

_SURFACE_COMPOUND = re.compile(
    r"(?:" + _SURFACE_RE + r")\s+(?:component|file|code|test|source)",
    flags=re.IGNORECASE,
)


def _search(text: str, pattern: str) -> bool:
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


def _creates_ui_artifact(text: str) -> bool:
    # The artifact must be what is being created: stop at a locating phrase
    # such as "create a user in the admin dashboard".
    return re.search(
        _CREATE_VERB + r"\s+(?:(?!\bin\b|\bon\b|\bto\b|\bfor\b).){0,30}?" + _ARTIFACT,
        text,
        flags=re.IGNORECASE,
    ) is not None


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

    The decision is an action/object pair, not a keyword count: a navigation or
    inspection action must bind to the surface it names, a mutating action must
    target a concrete control, and a surface noun used to qualify a document is
    not a UI. Creating a UI artifact stays on the coding path.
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

    doc = _DOC_BEFORE_SURFACE.search(text)
    if doc:
        masked = text[:doc.start()] + " " * (doc.end() - doc.start()) + text[doc.end():]
        if not _search(masked, _SURFACE_RE):
            return False
        text = masked

    nav = _NAV_TARGET.search(text)
    if nav and not _SURFACE_COMPOUND.search(text[nav.start():nav.end() + 12]):
        return True

    if _creates_ui_artifact(text):
        return False

    mutate = _MUTATE_CONTROL.search(text)
    if mutate:
        return True
    mutate = _MUTATE_SURFACE.search(text)
    if mutate and not _SURFACE_COMPOUND.search(text[mutate.start():mutate.end() + 12]):
        return True

    # Chinese often puts the object before the verb ("把控制台設定改成…").
    for m in re.finditer(_MUTATE_ACTION, text, flags=re.IGNORECASE):
        if re.search(r"[\u4e00-\u9fff]", m.group(0)):
            before = text[max(0, m.start() - 30):m.start()]
            if _search(before, _UI_OBJECT) or _search(before, _SURFACE_RE):
                return True

    return False
