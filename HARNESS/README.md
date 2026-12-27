# harness-engineering：制度檔案庫

2026-07-03 由 Claude Fable 5 session 建立。目的：把高階模型的判斷力外化成
弱模型（Sonnet 等級）可執行的制度，讓之後每個 session 都因此變強。

入口：本目錄的 `CLAUDE.md`（單一事實來源）。`~/.claude/CLAUDE.md` 用一行引用載入它，
Claude Code 每個 session 自動載入後，依情境路由到本目錄其他檔案。

## 快速開始（新機器 / 重灌 / clone 下來之後）

最快：在 repo 根目錄開 Claude Code 輸入 `/harness-install`（安裝＋訪談填 env.md＋驗證）。

手動安裝：
```bash
git clone <本 repo> fable-harness   # 或直接複製資料夾，位置隨意
cd fable-harness
uv run HARNESS/install.py
```

還沒 clone 也可以直接跑，uv 會自己抓腳本：
```bash
uv run https://raw.githubusercontent.com/yaochangyu/harness-engineering/main/HARNESS/install.py
```
預設會把官方 repo（`yaochangyu/harness-engineering`）clone 到目前目錄下的 `harness-engineering`，
再對該份執行安裝；要換來源或落點就加 `--repo` / `--target`。已經有本機 repo 的人維持上面的做法即可。

`install.py` 會自動做這些事（冪等，重跑安全）：
1. 運行 AI CLI 工具選擇器。
2. 建立連結 `~/.claude/harness` → repo 目前的 `HARNESS/`，引用與路由都走這個連結。
3. 載入制度庫，原有內容會先備份：
   - **Claude Code、Antigravity**：在既有的 `~/.claude/CLAUDE.md`、`~/.gemini/GEMINI.md` 加一段引用，原有內容保留。
   - **Copilot、OpenCode**：不支援引用家目錄的檔案，仍用 symlink 取代。
   - **從舊版 symlink 升級**：舊版備份到 `HARNESS/backup/` 的原內容會放回入口檔。
4. `~/.claude/env.md` 不存在時從 `env.example.md` 複製一份。
5. 跑一次健康檢查。

**公開 repo 紅線**：內網位址、公司專案、憑證相關資訊一律只寫 `~/.claude/env.md`（不進版控），
制度檔內用 `<GITLAB_HOST>`、`<TICKET_CLI>`、`<WIKI_ROOT>` 這類佔位符。

手動等效步驟（安裝腳本不能用時才需要）：
1. `ln -s {實際位置} ~/.claude/harness`（Windows 用 `mklink /J`）。
2. 在 `~/.claude/CLAUDE.md` 加入以下內容；`~/.gemini/GEMINI.md` 的引用改寫成 `@[harness](~/.claude/harness/CLAUDE.md)`：
   ```
   <!-- harness:start -->
   @~/.claude/harness/CLAUDE.md
   <!-- harness:end -->
   ```
3. 驗證：`uv run HARNESS/check_harness.py` 全綠即完成。

## 檔案清單

| 檔案 | 內容 | 誰讀、何時讀 |
|---|---|---|
| CLAUDE.md | 入口：核心規則＋路由表（被各 agent 引用） | 每個 session 自動載入 |
| diagnosis.md | harness 三大問題診斷＋修法（含待使用者決定事項） | 使用者；未來 session 想懂「為什麼這樣設計」時 |
| judgment-rubrics.md | 四套判準（完成/該問/換路/品質底線），各附正反例 | 主模型，拿不定主意時 |
| delegation-templates.md | 何時派 subagent、五種任務的派工 prompt 模板（搜尋/實作/重構/研究/審查） | 主模型，派 subagent 前 |
| maintenance-protocol.md | 制度檔的修改權限分級、備份、教訓格式、精簡門檻 | 任何要改制度檔的 session |
| rules/git.md | commit/MR/憑證安全/worktree/發 MR-PR 前用 code-review-graph 產出變更影響報告 | 做 git 操作時 |
| rules/workflow-v2.md | 目前的工作流程：分流判斷、對齊、工單（worktree／worktree 對話）、決策、計畫書 | 新功能、bug、需求對齊、工單或多步驟工作時 |
| rules/orca-cli-workers.md | Orca 操作：開 worktree／對話、指令樣板、派審查與仲裁子代理、等待回報、收尾 | 用 Orca 開 worktree 或派工 CLI worker 時 |
| rules/model-routing.md | 模型選擇：工單流程模型表、一般 subagent 選型、換工具、升降級 | 選模型、換型號、額度不足或模型做不好時 |
| rules/workflow.md | plan.md/.issues/tree.md 流程＋觸發條件 | 已由 workflow-v2.md 取代，路由表不再指向 |
| rules/dotnet.md | .NET/Cucumber 開發原則 | .NET 專案 |
| rules/python.md | Python 開發原則（虛擬環境用 uv） | 使用 Python 開發 / 寫腳本 |
| rules/tools.md | rtk/ctx7/ticket CLI/Workspace/LLM wiki/寫作 skills | 用到對應工具時 |
| rules/google-workspace.md | Google Workspace 操作與常用 skill | 需要 Gmail / Drive / Calendar / Slides / Sheets / Docs 時 |
| rules/notebooklm.md | Gemini Notebook / NotebookLM 選用原則 | 需要 NotebookLM 相關操作時 |
| rules/hackmd.md | HackMD 筆記管理（安裝、認證、常用指令） | 需要 HackMD 筆記操作時 |
| rules/code-search.md | 程式碼分析／搜尋工具依範圍選擇：單一專案三種工具皆可並用，跨專案／多 Repo 用 codebase-memory-mcp＋graphify，避免直接用 grep 的判斷準則 | 分析、搜尋既有程式碼時 |
| rules/codegraph.md | CodeGraph 用法，以及安裝／升級後入口引用不見時的修復步驟 | repo 有 `.codegraph/` 索引時 |
| rules/web-automation.md | 網頁自動化探索三工具（agent-browser/webwright/playwright）選擇、安裝、實踐驗證 | 需要自動化探索或操作網頁時 |
| rules/tools-install-check.md | 工具安裝前判斷通用慣例（4 步驟：查 skill/查 CLI/引導安裝/fallback），供 rules/tools.md 各章節引用 | rules/tools.md 內任何工具的「使用前判斷是否已安裝」步驟 |
| rules/preprocess.md | 文件 / PDF / Office / 圖片分析前處理（pdf-inspector / markitdown） | 任何文件型輸入進 AI 分析前 |
| env.example.md | 個人環境配置範本（實際值填在 `~/.claude/env.md`，不進版控） | 新機器安裝後填一次 |
| select-cli-tools.py | 互動式 AI CLI 工具選擇器（Python，跨平台） | install.py 自動執行 |
| skills-manifest.txt | 全域通用工具類 skills 安裝清單（`repo,skill`，一行一條） | install-skills.py 讀取通用工具清單 |
| skills-manifest-workflow.txt | 全域開發工作流程類 skills 安裝清單（`repo,skill`，一行一條） | install-skills.py 讀取工作流清單 |
| install-skills.py | 讀取通用與工作流清單，供使用者選取後跑 `npx skills add ... -g -y -a '*'` 逐條安裝到全域 | install.py 自動執行 |
| entry_block.py | 入口檔引用區塊與 `~/.claude/harness` 連結的加入、檢查、移除 | install、check_harness、uninstall 共用 |
| install.py | 安裝：運行 Python 選擇器、在各 AI Agent 入口檔載入制度庫（引用或 symlink）、建 env.md、詢問並安裝全域 skills、跑檢查 | clone/搬移後跑一次 |
| check_harness.py | 健康檢查：入口引用與 symlink、汙染、新增自動載入檔、缺檔 | 安裝任何 Claude 相關工具後跑一次 |
| uninstall.py | 解除安裝：移除引用與 symlink、還原備份 | 不需要 harness 時執行 |
| backup/ | 舊版 CLAUDE.md 等備份，**不可刪**；已從版控排除（.gitignore） | 需要還原時 |

## 搬移與還原

- 搬移本目錄時：在新位置重跑 `uv run HARNESS/install.py` 更新 `~/.claude/harness` 連結與各 Agent 的入口。
- 還原舊制度：`ln -sf /mnt/d/lab/github-copilot/.github/copilot-instructions.md ~/.claude/CLAUDE.md`，其餘 Agent 亦同理。
