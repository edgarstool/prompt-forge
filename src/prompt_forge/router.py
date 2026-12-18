"""Agent / tool routing."""

from __future__ import annotations

from .codebase_router import resolve_codebase
from .schema import IntentResult, RiskResult, RouteResult, UserRequest
from .surface import looks_like_browser_operation, looks_like_ui_implementation

# Default agent map for local validation. Not a product lock-in.
_AGENT_BY_TYPE = {
    "research": "chatgpt",
    "coding": "codex",
    "local-files": "hermes-local",
    "cloud-saas": "codex",
    "agent-workflow": "hermes",
    "deterministic-tool": "local-script",
}

_TOOLS_BY_TYPE = {
    "research": ["web-search"],
    "coding": ["github", "git"],
    "local-files": ["filesystem"],
    "cloud-saas": ["docs", "cli"],
    "agent-workflow": ["mcp", "workflow-notes"],
    "deterministic-tool": ["python", "powershell"],
}

# A browser session carries UI capability and nothing that can write source. The
# intent's own tools stay only when they are read-only observers.
_BROWSER_TOOLS = ("browser", "ui-read-back")
_READ_ONLY_TOOLS = frozenset({"web-search"})

def route_request(
    req: UserRequest,
    intent: IntentResult,
    risk: RiskResult,
) -> RouteResult:
    task_type = intent.task_type
    agent = _AGENT_BY_TYPE.get(task_type, "chatgpt")
    tools = list(_TOOLS_BY_TYPE.get(task_type, []))
    assumptions: list[str] = []
    rationale: list[str] = [f"intent={task_type}", f"risk={risk.level}"]

    # Route by capability before brand. Authenticated/cross-page UI work should
    # land on a browser operator rather than a coding agent by default.
    if looks_like_browser_operation(req.request, task_type):
        agent = "browser-operator"
        # Never hand a browser session the tools that write source or run repo
        # operations: a UI route is capability-specific, not additive.
        tools = list(
            dict.fromkeys([t for t in tools if t in _READ_ONLY_TOOLS] + list(_BROWSER_TOOLS))
        )
        rationale.append("capability=browser-operator")
        assumptions.append(
            "The task depends on browser/UI state; use an authorized browser operator and read the affected state back after mutation."
        )
    elif looks_like_ui_implementation(req.request):
        agent = "codex"
        tools = ["git", "github"]
        rationale.append("capability=ui-implementation")
        assumptions.append(
            "Building a UI artifact is code work; use a coding agent rather than a browser operator."
        )
        assumptions.append(
            "Verify the repository identity, branch, working copy and write authority before coding."
        )

    # An explicit preferred executor remains a user preference, provided no
    # stronger secret-safety boundary below requires deterministic local work.
    if req.preferred_agent:
        agent = req.preferred_agent
        rationale.append(f"preferred_agent_override={req.preferred_agent}")
        assumptions.append(
            f"User preferred agent `{req.preferred_agent}`; routing honors preference."
        )

    if risk.forbid_external_secret_exfil:
        agent = "local-script"
        tools = ["python", "powershell", "schema-validator"]
        rationale.append("secret-safe-local-only")
        assumptions.append(
            "Secret values must stay on local deterministic tooling; do not send raw secrets to external LLMs."
        )

    if task_type == "coding" and agent != "browser-operator":
        assumptions.append("Verify the repository identity, branch, working copy and write authority before coding.")
        if risk.requires_isolation:
            tools = list(dict.fromkeys(tools + ["git-branch"]))
            assumptions.append("Work on a feature branch; do not commit unrelated dirty files.")

    if task_type == "local-files":
        assumptions.append("Target folder is accessible on the local machine.")
        assumptions.append("Prefer inventory + classification before any destructive move.")

    if task_type == "research":
        assumptions.append("Fresh web sources are required; cite dates and limits.")

    # Read-only provisional source shortlist, not a canonical/production decision.
    codebase = resolve_codebase(req.request)
    state = codebase["status"]
    if state == "CANDIDATE":
        candidate = codebase["primary_repo"]
        if not risk.forbid_external_secret_exfil:
            tools = list(dict.fromkeys(tools + ["github-code-search"]))
        assumptions.append(
            f"Provisional codebase candidate: {candidate}; verify with YouTrack, "
            "GitHub branch/PR and live runtime before modification."
        )
        rationale.append("codebase=provisional-candidate")
    elif state == "AMBIGUOUS":
        names = ", ".join(x["repo"] for x in codebase["candidates"])
        assumptions.append(
            f"AMBIGUOUS codebase: {names}; do not pick a repository for writes "
            "until canonical owner is verified."
        )
        rationale.append("codebase=ambiguous")
    elif state in {"BLOCKED", "REVIEW_REQUIRED"}:
        assumptions.append(
            f"Codebase routing {state}: {codebase['reason']}; no automated local-model "
            "execution or unverified destructive change."
        )
        rationale.append(f"codebase={state.lower()}")

    # confidence blends intent confidence with risk certainty
    confidence = round(min(0.95, intent.confidence * (0.9 if risk.level == "high" else 1.0)), 2)

    return RouteResult(
        task_type=task_type,
        recommended_agent=agent,
        supporting_tools=tools,
        confidence=confidence,
        assumptions=assumptions,
        rationale=rationale,
        codebase=codebase,
    )
