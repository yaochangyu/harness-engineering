# CodeGraph

repo 根目錄有 `.codegraph/` 索引時，理解/定位程式碼優先用 CodeGraph，取代 grep/find 或逐檔 Read：

- **MCP tool**（有裝時優先）：`codegraph_explore` 一次回傳相關符號的完整原始碼（含行號）與彼此的呼叫路徑，
  含 grep 抓不到的 dynamic-dispatch 呼叫鏈。查詢字串可直接帶檔名或符號名，取得該符號目前的行號原始碼。
  若工具列在 deferred 清單但還沒載入，先用 tool search 依名稱載入。
- **Shell**（一定可用）：`codegraph explore "<符號名或問題描述>"`，輸出跟 MCP tool 相同。

沒有 `.codegraph/` 目錄就整段跳過——要不要對某個 repo 建索引是使用者的決定，不要自作主張跑 `codegraph init`。

以上內容原文照抄自 `codegraph install` 官方寫入 agent instructions 檔（CLAUDE.md / AGENTS.md / GEMINI.md）的
`<!-- CODEGRAPH_START -->…<!-- CODEGRAPH_END -->` 區塊（來源：`@colbymchenry/codegraph` 套件
`dist/installer/instructions-template.js`）。官方刻意把這段寫進 instructions 檔本體、且刻意保持簡短，
是因為 Task-tool 派生的 subagent 只會拿到 project instructions 檔內容，拿不到 MCP 的 `initialize`
instructions——官方實測這段區塊存在與否，subagent 主動用 codegraph 的比例是 9/9 vs 1/9。
改動這段文字前請留意這個限制。

## `codegraph install` / `codegraph upgrade --refresh` 之後

這兩個指令會改寫 agent 的全域指令檔（例如 `~/.claude/CLAUDE.md`、`~/.gemini/GEMINI.md`）。做完後：

1. 執行 `uv run ~/.claude/harness/check_harness.py`，確認 harness 的引用還在。
2. 引用不見就重跑 `uv run ~/.claude/harness/install.py`，會補回引用並保留檔案裡的其他內容。
3. 工具加進去的區塊會留在使用者自己的檔案，不會寫進本 repo；內容和本檔重複時可以刪掉。
