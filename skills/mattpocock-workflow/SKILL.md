---
name: mattpocock-workflow
description: 端到端軟體工程工作流（HARNESS 工作流程 v2）。結合 /grill-with-docs 對齊、/to-spec、/to-tickets 拆單、/implement-spec 開發與 /code-review 審查。
---

# Matt Pocock Skills × Harness 本地規範 端到端工作流

當使用者下達 `/mattpocock-workflow` 指令，或要求進行高階軟體工程重構與多步驟開發時，載入本技能。

> [!IMPORTANT]
> 完整 SOP 的權威來源在 `HARNESS/rules/workflow-v2.md`。**本檔只做觸發入口與速查索引，不重複維護步驟細節**——
> 執行前務必先讀該檔，勿只憑下方摘要動作，避免兩處文件內容 drift。

## 速查

1. **分流** — 依第 1 節判斷直接做、工單流程或計畫書
2. **對齊** — 需求不清楚時 `/grill-with-docs` → `/to-spec` → `/to-tickets`
3. **工單** — 寫測試（紅燈）→ 審測試 → `/implement-spec` 開發 → `/code-review`
4. **收尾** — 完整測試通過、併回、關單

角色分工、模型、決策與 Orca 操作，見 `HARNESS/rules/workflow-v2.md`。
