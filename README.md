# Prompt Forge

### 手機一鍵貼上

`python -m prompt_forge run --request "改善 Hermes 登入速度" --one-paste`

整段輸出可直接貼入代理對話框。CLI 預設報告不變。編譯通過時，MCP 與 JSON 呼叫端可優先取 `composition.meta.one_paste` 作為手機委派文字。僅傳入可分享的目標、背景和限制，原文會包含在指令中。唯讀與研究任務限制寫入。這個選項只產生指令，不會派送或執行。

> Turn vague ideas into executable task contracts.
>
> 把模糊的想法，鍛造成可以交給 AI / Agent / Tool 執行、驗收與回傳證據的任務契約。

Prompt Forge 是 EDGAR PromptOS 的 executable compiler / router。它不是 Prompt 收藏夾，也不是另一份世界狀態資料庫；它負責把 request + relevant context + policy 編譯成最小但足夠的 bounded executable prompt / handoff，並用固定 evaluator 檢查品質。

## PromptOS、Prompt Forge、Skills、State

- **EDGAR-OS** owns continuity, context, policy, state and evidence.
- **PromptOS** defines prompt governance / task-contract semantics.
- **Prompt Forge** compiles intent and routes the task into an executable contract.
- **Skills** provide reusable methods; they are loaded only when relevant.
- **SSoT / repo / provider / live runtime** provide authoritative mutable state.
- **Agents / tools** execute and return evidence.

因此：

- PromptOS ≠ Prompt 收藏庫。
- PromptOS ≠ Prompt Forge。
- Prompt Forge = **compiler + router**，不是巨型 method library。
- Prompt Forge 不擁有 Current State；它只攜帶本次任務需要的 state/evidence projection。
- Agent 不擁有 EDGAR-OS continuity；Agent 借用本次任務需要的 context。
- 更大的 Agent Platform 才負責 team selection、tool attachment、long-running orchestration、evidence collection 與 durable state write-back execution。

詳見 [`docs/PROMPTOS-ARCHITECTURE.md`](docs/PROMPTOS-ARCHITECTURE.md)。

## v0.2 Compiler / Router semantics

2026-09-01 起，Prompt Forge 的 deterministic pipeline 在既有 intent / risk / route / context policy 上增加 semantic compiler：

```text
human request
→ intent
→ risk / permission
→ executor / tool route
→ context freshness policy
→ semantic compile + execution-mode decision
→ task-contract composition
→ evaluation
```

Compiler 先判斷「這次是否真的需要產生 handoff prompt」，避免為了 Prompt 而製造 Prompt。

支援的 execution modes：

- `DIRECT`
- `EXECUTION_HANDOFF`
- `RESEARCH`
- `BUILD`
- `DEBUG`
- `BROWSER_OPERATOR`
- `MAINTENANCE`
- `SCHEDULED_RUN`
- `STRATEGIC`

核心 semantic slots 保持分離：

- Goal
- Authority
- Evidence
- Constraint
- Policy
- Preference
- Method
- Unknown

Mutable state 可標記：

- `VERIFIED_CURRENT`
- `DATED_OBSERVATION`
- `HISTORICAL`
- `INFERRED`
- `UNKNOWN`
- `CONFLICTED`

這些分類的目的不是增加格式，而是避免把記憶、推測、偏好與可驗證事實混成同一層。

## Task Contract

輸出的 contract 依任務複雜度縮放。核心概念是 **strong perimeter, flexible interior**：明確定義 outcome / scope / acceptance / evidence，但讓 executor 在邊界內自行選擇合理實作方法。

常用欄位：

- Goal / Outcome
- Known Facts / Evidence
- Authority & Context
- Scope
- Constraints / Permissions
- Assumptions / Unknowns
- Selected Executor / Tools
- Execution Freedom / Method
- Context Freshness Requirements
- Execution Task
- Validation / Acceptance Criteria
- Deliverables
- Stop Conditions
- Evidence to Return
- State Transition / Write-back Target

Prompt Forge 不要求每份輸出都塞滿所有欄位。**Complexity belongs in the compiler; only necessary complexity belongs in the compiled task.**

## 產品原則

- **Mainline first.** 先讓真正想要的 outcome 變成可驗證狀態。
- **Wide judgment, narrow execution.** 判斷可以寬，交付給 executor 的工作要收斂。
- **Plausibility is not correctness.** 看起來合理不算完成。
- **Configured ≠ deployed ≠ usable ≠ persistent.** 驗證真正 consumption boundary。
- **Evidence over claims.** plan、command、config edit、agent statement 都不是 completion proof。
- **Unknown stays unknown.** 不把記憶、重述或 inference 偷升格成 current truth。
- **Prefer direct execution when possible.** 能直接安全完成，就不要多製造一層 prompt/handoff。
- **Prefer existing capability and reversible execution.** 不為了架構漂亮新增不必要系統。
- **Ask the human only at real human-only boundaries.** 偏好、secret、付款、身份／authority、不可逆破壞或真正缺失的阻塞事實。
- **Skills are reusable methods.** 重複 workflow lesson 應升成 Skill，而不是膨脹 mother prompt。
- **No parallel SSoT.** Prompt Forge 編譯 state，不取代 state authority。

## 目前能力狀態

| 能力 | 狀態 |
| --- | --- |
| Local deterministic pipeline (`run_pipeline`) | ✅ 可用 |
| Semantic compiler / execution-mode router | ✅ 可用（v0.2 dev） |
| Task-contract composer + evaluator | ✅ 可用 |
| HTTP service (`127.0.0.1:8787`) | ✅ prototype，本機 |
| EDGAR-OS HTTP caller (`prompt_forge.edgar_os`) | ✅ 可用 |
| STDIO MCP adapter (`prompt-forge-mcp`) | ✅ 可用，本機 STDIO |
| GitHub Actions regression suite | ✅ PR / master CI |
| External MCP endpoint (public HTTP/SSE/Streamable HTTP) | ❌ 未建立 |
| Production deployment | ❌ 未建立 |
| Public authentication / hostname | ❌ 未建立 |
| Full long-running Agent Platform | ❌ 不屬於目前 Prompt Forge runtime |

這代表 compiler/router、local HTTP 與 STDIO MCP 接線已有 executable implementation；**不代表 Prompt Forge 已是 public production service**。

## Codebase 候選路由（EDG2-73）

執行 `python -m prompt_forge route-codebase --request "修 Hermes 的 LINE approval 卡片"`，取得可檢查來源的候選 Repo；MCP 可用 `prompt_forge_codebase`，既有編譯結果包含 `route.codebase`。僅推薦候選，不能替代 YouTrack／GitHub／live 驗證，也不自動改碼或部署。

詳細契約與測試情境：[`docs/CODEBASE-ROUTING.md`](docs/CODEBASE-ROUTING.md)。

## Hermes 有界 Codebase 驗收（EDG2-73）

- **日常查 Repo**：`python -m prompt_forge.hermes_bounded --request "改 EDGAR 控制中心"`，模糊結果直接回傳，不啟動模型。
- **僅在驗收需要時**：加上 `--agent-canary --timeout 3`，使用既有 Hermes Gateway 的獨立 Session；逾時要求中止該 Session，必須讀回 Gateway 執行證據才算確認停止。
- 本功能是自願使用的有界執行入口，**尚未更改所有 Hermes Session 的預設逾時語義**。

詳細用法和真機收據：[`docs/BOUNDED-HERMES-CODEBASE.md`](docs/BOUNDED-HERMES-CODEBASE.md)。

## 驗證

PR / `master` 會跑完整 unittest suite。v0.2 compiler/router regression cases 包含：

- Codex coding handoff → `BUILD`
- authenticated live dashboard/UI operation → `BROWSER_OPERATOR`
- dashboard/UI implementation or research (no live UI action) → `BUILD` / `RESEARCH`, not `BROWSER_OPERATOR`; opening a UI's README or docs is reading, not operating it
- 瀏覽器路由刻意保守：請求只要混有程式碼、文件或分析訊號，就留在 `BUILD` / `RESEARCH`，不會取得 live browser 授權
- 混合請求逐句分類：任何一句涉及原始碼、元件、檔案、設定或跑測試，整份請求都不會取得瀏覽器權限；一句乾淨的導覽不會把另一句的改碼或跑測試帶進瀏覽器 session
- 瀏覽器路由只帶 UI 能力（`browser`、`ui-read-back`，加上唯讀的 `web-search`），不帶 `git` / `github` / `git-branch` 等可寫入原始碼的工具
- 例外兩種：對紀錄做核准／拒絕（`approve the PR` 這類 UI 決策，不是改原始碼），以及明確要求讀回（read-back）；read-back 只取得較窄的唯讀權限
- 語意無法可靠切分時一律取最小權限：寧可留在 `BUILD` / `RESEARCH` 或轉人工，不同時發給兩套權限
- recurring agent task → `SCHEDULED_RUN`
- simple factual question → `DIRECT` / no handoff
- semantic-slot separation + truth-state preservation
- 舊 pipeline cases、HTTP service、EDGAR-OS caller、MCP STDIO regression

## 本地快速開始（Windows PowerShell）

```powershell
cd V:\projects\prompt-forge
$env:PYTHONPATH = "$PWD\src"

# 安裝 project + MCP dependency
python -m pip install -e .

# 各階段輸入輸出契約
python -m prompt_forge io

# 跑案例 / evaluator
python -m prompt_forge eval

# 單次 compile + 顯示 task contract
python -m prompt_forge run --request "給 Codex 一個任務，把登入 callback bug 修好並驗證。" --show-prompt

# 完整 regression suite
python -m unittest discover -s tests -v

# 本機 HTTP caller
python -m prompt_forge.edgar_os "幫我修好這個 repo，測試完開 PR。"

# STDIO MCP adapter
prompt-forge-mcp
# 或
python -m prompt_forge.mcp_server
```

## 目錄

```text
prompt-forge/
├─ docs/                 # PromptOS boundary / local/API/MCP docs
├─ src/prompt_forge/     # compiler + deterministic pipeline + HTTP/MCP
├─ prompts/              # prompt/template notes
├─ routers/              # routing notes
├─ evaluators/           # evaluation notes
├─ examples/cases/       # regression examples
├─ tests/                # unittest
├─ adapters/             # external-source adapter notes
├─ .github/workflows/    # CI
└─ scripts/
```

## 專案角色

- **產品擁有者：** 王世鈞（Edgar）／德德
- **協作原則：** models / agents / tools are replaceable collaborators; EDGAR-OS retains continuity and authority boundaries.

## Version

Current development package version: `0.2.0.dev0`.

這是 development version 對齊，不等於正式 release/tag。

## License

尚未定案。正式發布前再選擇合適授權方式。
