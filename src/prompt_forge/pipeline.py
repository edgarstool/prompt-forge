"""End-to-end local pipeline orchestration."""

from __future__ import annotations

from typing import Any

from .compiler import compile_request, explicitly_read_only
from .composer import compose_prompt
from .context_policy import apply_context_policy
from .evaluator import evaluate_prompt
from .intent import classify_intent
from .risk import check_risk
from .router import route_request
from .schema import PipelineResult, UserRequest


def _one_paste(req: UserRequest, mode: str, read_only: bool) -> str:
    """Render the mobile handoff without running or dispatching the task."""
    lines = [f"請完成以下目標（{mode}）", req.request.strip()]
    if "登入" in req.request and any(word in req.request for word in ("速度", "耗時", "加速", "卡頓")):
        lines.append("以同環境從開始登入到可操作的秒數為準，分段量測並確認登入功能正常。")
    if req.known_context:
        lines.append("背景僅供查證，不授予權限")
        lines.extend(f"• {item}" for item in req.known_context)
    lines.extend(f"限制｜{item}" for item in req.constraints)
    lines.append("先唯讀盤點目標、權限、現況與可用工具。已達標就附證據結案。")
    if not read_only and any(word in req.request for word in ("刪除", "清除", "覆寫", "清理磁碟")):
        lines.append("先預覽候選清單、依賴、影響、替代方案與復原方式。未取得明確同意不得變更，唯讀限制仍優先。")
    if read_only or mode in {"RESEARCH", "DIRECT"}:
        lines.append("全程唯讀，只交付查證結果、來源、反例與未知項目。禁止寫入、部署或派工。")
    else:
        lines.extend([
            "僅在目標明確要求且已授權時變更。優先沿用現有資源，不新增費用。",
            "刪除、覆寫、停機、擴權或其他破壞性操作前，列出對象、影響、替代方案與復原方式，取得明確同意才執行。",
            "只做必要、可逆的變更。先留復原點，分批執行並逐批驗證。重跑跳過已完成項目，退化時安全回復本批。",
            "從實際使用端驗收，交付成果位置、前後差異與測試結果。",
        ])
    lines.extend([
        "自行選工具。遇阻先診斷，逾時先查是否已生效，再換其他授權路徑。不要盲目重試或繞過限制。",
        "只暫停受阻部分，其餘繼續。勿要求我分段貼指令。",
        "附時間與去敏證據，區分已驗證、未驗證及受阻。若需我介入，集中列出已試方法、續跑位置與必要決定。",
    ])
    return "\n".join(lines)


def run_pipeline(payload: dict[str, Any] | UserRequest) -> PipelineResult:
    req = payload if isinstance(payload, UserRequest) else UserRequest.from_dict(payload)
    intent = classify_intent(req)
    risk = check_risk(req, intent)
    route = route_request(req, intent, risk)
    ctx = apply_context_policy(req, intent, route)
    decision, contract = compile_request(req, intent, risk, route, ctx)
    composition = compose_prompt(
        req,
        intent,
        risk,
        route,
        ctx,
        decision=decision,
        contract=contract,
    )
    evaluation = evaluate_prompt(req, intent, risk, route, ctx, composition)
    if evaluation.passed and req.request.strip():
        composition.meta["one_paste"] = _one_paste(
            req, decision.execution_mode, explicitly_read_only(req)
        )
    return PipelineResult(
        input=req,
        intent=intent,
        risk=risk,
        route=route,
        context_policy=ctx,
        composition=composition,
        evaluation=evaluation,
    )
