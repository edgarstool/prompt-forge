"""Detect work that operates a live web UI rather than implementing one.

Bounded contract. Browser authority is granted only for a high-confidence live
UI action; anything ambiguous stays on the normal intent path, so a browser
operator is never handed authority on a guess.

The decision reduces to four rules:

1. A UI surface must be named ("dashboard", "admin console", "browser", 後台).
   Without a surface there is no browser operation, whatever else is present.
2. Documents and analysis are not operations. A document noun (docs, guide,
   report, summary, comparison) means the request reads or writes text, and a
   judgement noun (security, audit, comparison) without a mutation means the
   request asks for an opinion.
3. Code and config objects are built, not clicked. A code noun that heads the
   clause of an action (component, file, config, schema, validation, API) keeps
   the request on the code path. A code noun that only modifies a surface or a
   control ("pull request dashboard", "test account") locates the UI object and
   does not.
4. The action must take the surface or control as its object. Strong verbs
   ("open", "click", "screenshot") may target a surface or a control; weak verbs
   ("view", "check", "review") need a control, because a surface alone is as
   likely to be the subject of a judgement. A create verb counts as
   implementation only when the artifact is the thing created, not a location
   ("build a dashboard" is code; "add a user in the dashboard" is an operation).

Chinese has no word spacing and often puts the object before the verb, so CJK
actions are matched by adjacency: a verb and a surface or control token within a
short window on either side.
"""

from __future__ import annotations

import re

# --- surfaces ---------------------------------------------------------------

_SURFACE_EN = (
    r"(?:browser|chromium|chrome|playwright|puppeteer|selenium|web\s*ui|ui|"
    r"dashboards?|admin\s+(?:console|panel)|(?:control|management)\s+panel|"
    r"portal|console)"
)
_SURFACE_ZH = r"(?:瀏覽器|網頁介面|使用者介面|前端介面|控制台|後台)"
_SURFACE = r"(?:\b" + _SURFACE_EN + r"\b|" + _SURFACE_ZH + r")"

# --- objects ----------------------------------------------------------------

_UI_CONTROL_EN = (
    r"(?:settings?|fields?|forms?|buttons?|menus?|dialogs?|panels?|widgets?|"
    r"cards?|columns?|tabs?|toggles?|checkboxes?|dropdowns?|inputs?|filters?|"
    r"records?|users?|roles?|permissions?|values?|thresholds?|alerts?|flags?|"
    r"accounts?|profiles?|members?|requests?|access|pages?|screens?|views?|"
    r"changes?|dashboards?)"
)
_UI_CONTROL_ZH = (
    r"(?:設定|欄位|按鈕|選單|角色|權限|使用者|數值|閾值|面板|卡片|旗標|開關|"
    r"帳號|密碼|頁面|清單|紀錄)"
)
_UI_CONTROL = r"(?:\b" + _UI_CONTROL_EN + r"\b|" + _UI_CONTROL_ZH + r")"

_CODE_OBJECT_EN = (
    r"(?:components?|handlers?|functions?|classes?|modules?|tests?|test\s+data|"
    r"validation|api|schema|endpoint|repository|repo|codebase|code|source|"
    r"config(?:\s+file)?|files?|pull\s+request|pr)"
)
_CODE_OBJECT_ZH = r"(?:程式碼|設定檔|原始碼|元件|模組|測試)"
_CODE_OBJECT = r"(?:\b" + _CODE_OBJECT_EN + r"\b|" + _CODE_OBJECT_ZH + r")"

# A source artifact is code work by itself. Bare "tests"/"test data" are not:
# "update the test data" names a record inside a surface, while "run the tests"
# is execution, which the verb below catches.
_SOURCE_OBJECT_EN = (
    r"(?:components?|handlers?|functions?|classes?|modules?|validation|api|schema|"
    r"endpoint|repository|repo|codebase|code|source|config(?:\s+file)?|files?|"
    r"pull\s+request|pr)"
)
_SOURCE_OBJECT = r"(?:\b" + _SOURCE_OBJECT_EN + r"\b|" + _CODE_OBJECT_ZH + r")"

# Verbs that execute or build code and test work. Bare "test"/"tests" are
# excluded: as nouns they name an object, and only the verb form matters.
_EXEC_ACTION = r"\b(?:run|runs|running|execute|lint|compile|install|pytest)\b|(?:跑|執行)(?:測試|test)"

_DOC_OBJECT_EN = (
    r"(?:readme|docs?|documentation|guide|manual|report|summary|comparison|"
    r"analysis|plan|proposal|spec|changelog|release\s+notes)"
)
_DOC_OBJECT_ZH = r"(?:說明|文件|指南|報告|摘要|比較|分析|規格|手冊)"
_DOC_OBJECT = r"(?:\b" + _DOC_OBJECT_EN + r"\b|" + _DOC_OBJECT_ZH + r")"

# A judgement noun: asks for an opinion rather than a state change.
_ANALYSIS = (
    r"\b(?:security|audit|analysis|compare|comparison|vendor|evaluation)\b|"
    r"安全|稽核|分析|比較|評估"
)

# --- actions ----------------------------------------------------------------

# Verbs that only make sense against a live surface or control.
_NAV_STRONG_EN = (
    r"(?:open(?![\s-]+source)|navigate(?:\s+to)?|go\s+to|visit|"
    r"log(?:s|ged|ging)?\s+(?:in|into)|sign(?:s|ed|ing)?\s+in|"
    r"click|tap|hover|drag|screenshot|capture|scrape)"
)
_NAV_STRONG_ZH = r"(?:開啟|打開|登入|點選|點擊|截圖)"

# Look-at verbs: they take an abstract object as readily as a control.
_NAV_WEAK_EN = r"(?:view|inspect|check|review|read|look\s+at)"
_NAV_WEAK_ZH = r"(?:查看|檢視|檢查)"

_READ_BACK = r"\bread\b.{0,40}\bback\b|讀回"

# A decision on a record is a UI action even when the record is code-shaped:
# approving a pull request in a review queue is not editing source.
_DECISION_ACTION = r"(?:approve|reject|accept|decline|sign\s+off|核准|拒絕|簽核)"

_MUTATE_EN = (
    r"(?:create|add|switch|enable|disable|configure|rename|assign|approve|"
    r"reject|move|reset|save|apply|delete|remove|edit|change|update|set(?!\s+up)|"
    r"toggle|fill|submit|upload|download|press)"
)
_MUTATE_ZH = (
    r"(?:建立|新增|切換|切成|改成|改為|調成|設定|調整|啟用|停用|刪除|移除|"
    r"重新命名|指派|核准|移動|修改|更改)"
)
_MUTATE_ACTION = r"(?:\b" + _MUTATE_EN + r"\b|" + _MUTATE_ZH + r")"

_CREATE_VERB_EN = (
    r"(?:build|create|add|implement|migrate|develop|write|scaffold|refactor)"
)
_CREATE_VERB_ZH = r"(?:建立|新增|實作|實做|遷移|重構|撰寫)"
_CREATE_VERB = r"(?:\b" + _CREATE_VERB_EN + r"\b|" + _CREATE_VERB_ZH + r")"

_ARTIFACT = (
    r"(?:\bui\b|\bweb\s*ui\b|\bdashboards?\b|\bpages?\b|\bscreens?\b|\bviews?\b|"
    r"\binterfaces?\b|\bcomponents?\b|\bforms?\b|\bapps?\b|\bapplications?\b|"
    r"\bcharts?\b|\bgraphs?\b|\btables?\b|\bwidgets?\b|\bpanels?\b|"
    r"\bfrontend\b|介面|控制台|後台|前端)"
)

# --- compiled matchers ------------------------------------------------------

_ARTICLE = r"(?:(?:the|a|an|this|that|my|your|our|its)\s+)?"
_WORD = r"(?:[\w.'’-]+\s+)"
_TARGET = _ARTICLE + _WORD + r"{0,2}?"

# A mutation acts on its surface or control only when that noun ends the object
# phrase. A content word right after it means the surface is modifying a payload
# ("the dashboard export", "the dashboard file"), so the mutation moves bytes
# between systems instead of touching a live control. This is a closed
# grammatical class, not a domain word list: prepositions, conjunctions,
# determiners, auxiliaries.
_FUNCTION_WORDS = (
    "a|an|the|to|in|on|at|from|for|with|into|onto|upon|as|and|then|but|or|nor|"
    "that|which|whose|when|while|if|so|of|per|via|by|about|across|through|"
    "after|before|during|under|over|off|down|up|out|is|are|was|were|be|been|"
    "being|has|have|had|do|does|did|will|would|shall|should|can|could|may|"
    "might|must|not|it|its|them|their|this|these|those|there|here|than|because|"
    "unless|until|since|between|among|within|without|against|along|around|"
    "behind|below|beside|beyond|despite|except|inside|outside|towards?|whereas|"
    "whether"
)
_PHRASE_END = (
    r"(?=(?:\s*(?:[^A-Za-z\s]|$))|\s*(?:" + _FUNCTION_WORDS + r")(?![A-Za-z]))"
)

_SURFACE_RE = re.compile(_SURFACE, flags=re.IGNORECASE)
_UI_CONTROL_RE = re.compile(_UI_CONTROL, flags=re.IGNORECASE)
_CODE_RE = re.compile(_CODE_OBJECT, flags=re.IGNORECASE)
_DOC_RE = re.compile(_DOC_OBJECT, flags=re.IGNORECASE)
_ANALYSIS_RE = re.compile(_ANALYSIS, flags=re.IGNORECASE)
_MUTATE_RE = re.compile(_MUTATE_ACTION, flags=re.IGNORECASE)
_ARTIFACT_RE = re.compile(_ARTIFACT, flags=re.IGNORECASE)
_CREATE_RE = re.compile(_CREATE_VERB, flags=re.IGNORECASE)

_NAV_STRONG_RE = re.compile(
    r"\b"
    + _NAV_STRONG_EN
    + r"\b\s+"
    + _TARGET.replace("{0,2}", "{0,4}")
    + r"(?:"
    + _SURFACE
    + "|"
    + _UI_CONTROL
    + ")",
    flags=re.IGNORECASE,
)
_NAV_WEAK_RE = re.compile(
    r"\b"
    + _NAV_WEAK_EN
    + r"\b\s+"
    + _TARGET.replace("{0,2}", "{0,4}")
    + r"(?:"
    + _UI_CONTROL
    + ")",
    flags=re.IGNORECASE,
)
_MUTATE_CONTROL_RE = re.compile(
    _MUTATE_ACTION + r"\s+" + _TARGET + r"(?:" + _UI_CONTROL + ")" + _PHRASE_END,
    flags=re.IGNORECASE,
)
_MUTATE_SURFACE_RE = re.compile(
    _MUTATE_ACTION
    + r"\s+"
    + _TARGET.replace("{0,2}", "{0,4}")
    + r"(?:"
    + _SURFACE
    + ")"
    + _PHRASE_END,
    flags=re.IGNORECASE,
)
_READ_BACK_RE = re.compile(_READ_BACK, flags=re.IGNORECASE)
_DECISION_RE = re.compile(_DECISION_ACTION, flags=re.IGNORECASE)
_SOURCE_RE = re.compile(_SOURCE_OBJECT, flags=re.IGNORECASE)
_EXEC_RE = re.compile(_EXEC_ACTION, flags=re.IGNORECASE)
_NAV_ANY_RE = re.compile(
    r"\b(?:" + _NAV_STRONG_EN + r"|" + _NAV_WEAK_EN + r")\b|"
    + _NAV_STRONG_ZH + r"|" + _NAV_WEAK_ZH,
    flags=re.IGNORECASE,
)

_CJK_VERB_RE = re.compile(
    r"(?:" + _MUTATE_ZH + r"|" + _NAV_STRONG_ZH + r"|" + _NAV_WEAK_ZH + r")"
)
_WEAK_ZH_RE = re.compile(_NAV_WEAK_ZH)

# Chinese adjacency windows, in characters.
_ZH_WINDOW = 14
_CLAUSE_EDGE = re.compile(r"\b(?:and|then)\b|[,;，。]")


def _search(pattern: re.Pattern[str], text: str) -> bool:
    return pattern.search(text) is not None


def _clause_start(text: str, pos: int) -> int:
    start = 0
    for edge in _CLAUSE_EDGE.finditer(text[:pos]):
        start = edge.end()
    return start


def _creates_ui_artifact(text: str) -> bool:
    """True when a create verb's direct object is the UI artifact itself.

    A locative or a content noun between verb and artifact ("a user in the
    dashboard", "a report about the dashboard") means the artifact is where
    something happens, not what is being built. A navigation verb earlier in the
    same clause ("open the repo and build a dashboard") still leaves the artifact
    as the thing built, because the clause split keeps them separate.
    """
    for create in _CREATE_RE.finditer(text):
        if _NAV_ANY_RE.search(text[_clause_start(text, create.start()):create.start()]):
            continue
        tail = text[create.end():create.end() + 50]
        artifact = _ARTIFACT_RE.search(tail)
        if not artifact:
            continue
        if re.search(
            r"\b(?:in|on|about|of|for|inside)\b", tail[:artifact.start()], flags=re.IGNORECASE
        ):
            continue
        if _DOC_RE.search(tail[artifact.end():artifact.end() + 30]):
            continue
        return True
    return False


def looks_like_ui_implementation(text: str) -> bool:
    """True when the request builds a UI artifact rather than driving one.

    Independent of the upstream intent label, so "build a dashboard UI" from a
    research-labelled intent still reaches a coding agent.
    """
    return _creates_ui_artifact(text)


def _clause(text: str, pos: int) -> tuple[int, int]:
    """Bounds of the clause holding pos, so a later clause's nouns do not
    change what this action operates on."""
    start = _clause_start(text, pos)
    edge = _CLAUSE_EDGE.search(text, pos)
    return start, edge.start() if edge else len(text)


def _clause_has_code_head(
    text: str, start: int, end: int, pattern: re.Pattern[str] | None = None
) -> bool:
    """True when a code noun in the clause heads an object there.

    A code noun immediately followed by a surface or control noun is a modifier
    ("pull request dashboard", "test account"), and the UI object stays the
    object of the action.
    """
    for code in (pattern or _CODE_RE).finditer(text, start, end):
        after = text[code.end():code.end() + 16].lstrip()
        if _SURFACE_RE.match(after) or _UI_CONTROL_RE.match(after):
            continue
        return True
    return False


def _act_on_ui(text: str, patterns: tuple[re.Pattern[str], ...]) -> bool:
    """True when an action matches and its clause carries no code object."""
    for pattern in patterns:
        for action in pattern.finditer(text):
            if not _clause_has_code_head(text, *_clause(text, action.start())):
                return True
    return False


def _clause_spans(text: str) -> list[tuple[int, int]]:
    spans = []
    start = 0
    for edge in _CLAUSE_EDGE.finditer(text):
        spans.append((start, edge.start()))
        start = edge.end()
    spans.append((start, len(text)))
    return spans


def _code_blocks_authority(text: str) -> bool:
    """True when any clause makes this request code work rather than UI work.

    Every clause is classified before a route is chosen, so a clean navigation
    clause cannot carry a later clause's file, component, or test edit into a
    browser session. Two clause kinds stay compatible with browser routing:
    a decision on a record ("approve the PR" in a review queue is a UI action,
    not a source edit) and an explicit read-back, which only observes state.
    """
    for start, end in _clause_spans(text):
        clause = text[start:end]
        if _DECISION_RE.search(clause) or _READ_BACK_RE.search(clause):
            continue
        if _clause_has_code_head(text, start, end, _SOURCE_RE):
            return True
        # Executing or building test/code work is not a UI operation, even when
        # the object is only "the tests".
        if _EXEC_RE.search(clause) and _CODE_RE.search(clause):
            return True
    return False


def _cjk_operation(text: str) -> bool:
    """Chinese actions bind by adjacency rather than by word order."""
    for verb in _CJK_VERB_RE.finditer(text):
        window = text[max(0, verb.start() - _ZH_WINDOW):verb.end() + _ZH_WINDOW]
        if _search(_UI_CONTROL_RE, window):
            return True
        if _WEAK_ZH_RE.fullmatch(verb.group(0)):
            continue
        if _search(_SURFACE_RE, window):
            return True
    return False


def looks_like_browser_operation(text: str, task_type: str | None = None) -> bool:
    # Rule 1: a named surface is required.
    if not _search(_SURFACE_RE, text):
        return False

    # Rule 2: documents and judgements are not operations.
    if _search(_DOC_RE, text):
        return False
    if _search(_ANALYSIS_RE, text) and not _search(_MUTATE_RE, text):
        return False

    # An explicit read-back only observes state, so it keeps narrow read-only
    # permission even when the thing read back is code-shaped config.
    if _search(_READ_BACK_RE, text):
        return True

    # Building the artifact is code work even when the request also names a
    # surface to open; mixed requests keep the narrower authority.
    if _creates_ui_artifact(text):
        return False

    # Rule 3: classify every clause before granting authority. One clean
    # navigation clause must not carry another clause's file, component or test
    # work into a browser session.
    if _code_blocks_authority(text):
        return False

    # Rule 4: the action must take the surface or control as its object.
    if _act_on_ui(text, (_NAV_STRONG_RE, _NAV_WEAK_RE)):
        return True

    if _act_on_ui(text, (_MUTATE_CONTROL_RE, _MUTATE_SURFACE_RE)):
        return True

    return _cjk_operation(text)
