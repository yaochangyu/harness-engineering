# harness-engineering

Claude Code 制度檔案庫（harness）。目的：把高階模型的判斷力外化成弱模型（Sonnet 等級）可執行的制度，讓每個 session 都因此變強。2026-07-03 由 Claude Fable 5 session 建立。

## 運作方式

- 制度檔全部放在 [`HARNESS/`](HARNESS/)，入口是 [`HARNESS/CLAUDE.md`](HARNESS/CLAUDE.md)（單一事實來源）。
- 指向此入口的各 AI Agent 提示詞檔案會被自動載入：
  - **Claude Code**：在 `~/.claude/CLAUDE.md` 加一行引用載入，保留原有內容。
  - **Antigravity**：在 `~/.gemini/GEMINI.md` 加一行引用載入，保留原有內容。
  - **OpenCode**：透過 `~/.config/opencode/AGENTS.md` 軟連結載入。
  - **Copilot CLI**：透過 `~/.github/copilot-instructions.md` 與 `~/.copilot/copilot-instructions.md` 軟連結載入。
- 入口採「精簡路由」設計：只保留永遠生效的核心規則與一張路由表，遇到特定情境（派工、git、.NET、多步驟實作……）才讀對應子檔，避免 context 肥大。

## 新增工具時怎麼說

你可以直接這樣說：

> 幫我把 XXX 工具補進 HARNESS，請更新對應章節，並標明 skill / CLI / 安裝指令 / 是否要先問全域或專案。

最理想格式：

```text
新增工具：XXX
來源 repo/文件：...
skill 安裝：...
CLI 安裝：...
是否要問範圍：要 / 不要
fallback：...
要更新的檔案：tools.md / web-automation.md / 其他
```

例如：

```text
新增工具：foo-cli
來源 repo：https://github.com/org/foo-cli
skill 安裝：npx skills add https://github.com/org/foo-cli -s foo-cli
CLI 安裝：npm install -g @org/foo-cli
是否要問範圍：要
fallback：沒有 skill 時改用 CLI
要更新的檔案：HARNESS/rules/tools.md
```

```text
新增工具：agent-browser
來源 repo：https://github.com/vercel-labs/agent-browser
skill 安裝：npx skills add https://github.com/vercel-labs/agent-browser -s agent-browser
CLI 安裝：npm install -g agent-browser
agent-browser install
是否要問範圍：要
fallback：沒有 skill 時改用 CLI
要更新的檔案：HARNESS/rules/web-automation.md
```

如果你只想我照規則自己判斷，也可以說：

> 幫我新增 XXX 工具，照現有 HARNESS 規則處理。

## 快速開始（新機器 / 重灌 / clone 之後）

最省事的方式：在 repo 目錄開 Claude Code，輸入 `/harness-install`。
安裝精靈（`skills/harness-install/`）會跑安裝腳本、訪談並填好個人環境配置
（`~/.claude/env.md`）、跑健康檢查、最後給你一分鐘導覽。

手動方式：

```bash
git clone <本 repo> fable-harness   # 位置隨意
cd fable-harness
uv run HARNESS/install.py
# 然後編輯 ~/.claude/env.md 填入實際值（範本會自動複製過去）
```

還沒 clone 的話，用 uv 直接跑 GitHub 上的腳本就好：

```bash
uv run https://raw.githubusercontent.com/yaochangyu/harness-engineering/main/HARNESS/install.py
```

預設會把官方 repo（`yaochangyu/harness-engineering`）clone 到目前目錄下的 `harness-engineering`，
再對該份執行安裝；想換來源或落點就加 `--repo` / `--target`。已經有本機 repo 的人維持上面的做法即可。

`install.py` 冪等、重跑安全（Python，跨平台），會自動：

1. 運行 AI CLI 工具選擇器，建立選擇之 CLI 工具（如 `opencode`、`antigravity` 等）的 symlink。
2. 將各 AI Agent 的系統提示詞關聯至 [HARNESS/CLAUDE.md](HARNESS/CLAUDE.md)：
   - **共用**：建立連結 `~/.claude/harness`，指向 repo 的 `HARNESS/`。
   - **Claude Code**：在 `~/.claude/CLAUDE.md` 加一段引用，保留原有內容。
   - **Antigravity**：在 `~/.gemini/GEMINI.md` 加一段引用，保留原有內容。
   - **OpenCode**：建立 `~/.config/opencode/AGENTS.md` 軟連結。
   - **Copilot CLI**：建立 `~/.github/copilot-instructions.md` 與 `~/.copilot/copilot-instructions.md` 軟連結。
3. 備份既有的提示詞實體檔案（若存在）。
4. 列出全域 skills 安裝清單（`HARNESS/skills-manifest.txt`），詢問是否安裝；同意才逐條安裝到全域。
5. 建立個人環境配置檔 `~/.claude/env.md`（若不存在時從 `env.example.md` 複製）。
6. 跑一次健康檢查。

## 個人配置與公開範圍

本 repo 是公開的，只放**通用制度**。個人與內網資訊分層如下：

| 層 | 位置 | 版控 |
|---|---|---|
| 制度層（派工、判準、模板、流程） | `HARNESS/` | ✅ 公開，內文用 `<GITLAB_HOST>` 等佔位符 |
| 個人環境層（內網位址、公司專案、工具路徑） | `~/.claude/env.md` | ❌ 不進版控 |
| 範本 | `HARNESS/env.example.md` | ✅ 公開 |

紅線：內網位址、公司名稱、憑證相關資訊不可寫進 repo 內任何檔案。

安裝任何 Claude 相關工具或升級 Claude Code 後，跑一次健康檢查確認 harness 仍生效：

```bash
uv run HARNESS/check_harness.py
```

## 目錄結構

```
skills/
└── harness-install/             # Claude Code 專案層級 skill：安裝精靈
    ├── SKILL.md
    └── CLI-TOOLS-GUIDE.md

HARNESS/
├── AI-INSTRUCTIONS-MAPPING.md
├── CLAUDE.md                    # 入口：核心規則＋路由表（被各 agent 引用）
├── README.md
├── check_harness.py             # 健康檢查：入口、汙染、缺檔（Python）
├── delegation-templates.md      # 何時派 subagent、五種任務的派工 prompt 模板
├── diagnosis.md                 # harness 三大問題診斷，所有制度檔的設計依據
├── entry_block.py               # 入口檔引用區塊與 ~/.claude/harness 連結（安裝、檢查、解除安裝共用）
├── env.example.md               # 個人環境配置範本（實際值填 ~/.claude/env.md，不進版控）
├── install.py                   # 安裝腳本（冪等，Python，跨平台）
├── install-skills.py            # 全域 skills 安裝腳本（讀 skills-manifest*.txt）
├── skills-manifest.txt          # 全域通用工具 skills 安裝清單
├── skills-manifest-workflow.txt # 全域工作流程 skills 安裝清單
├── judgment-rubrics.md          # 四套判準：完成/該問/換路/品質底線
├── maintenance-protocol.md      # 制度檔修改權限分級、備份、精簡門檻
├── plan-template.md             # 實作計畫範本
├── uninstall.py                 # 解除安裝：移除引用與 symlink、還原備份（Python）
├── select-cli-tools.py          # 互動式 AI CLI 工具選擇器（Python，跨平台）
├── rules/
│   ├── git.md                   # commit / MR / 憑證安全 / worktree / 發 MR-PR 前用 code-review-graph 產出變更影響報告
│   ├── workflow-v2.md           # 目前的工作流程：分流、對齊、工單、計畫書
│   ├── orca-cli-workers.md      # Orca 操作：開 worktree 與對話、指令樣板、等待回報、收尾
│   ├── model-routing.md         # 模型選擇：工單模型表、subagent 選型、換工具、升降級
│   ├── dotnet.md                # .NET / Cucumber 開發原則
│   ├── python.md                # Python 開發原則（uv）
│   ├── tools.md                 # rtk / ctx7 / ticket CLI / Workspace / 寫作 skills
│   ├── code-search.md           # 程式碼分析／搜尋工具：依範圍選擇，單一專案三種工具皆可並用、跨專案用 codebase-memory-mcp＋graphify（避免 grep）
│   ├── codegraph.md             # CodeGraph 用法與入口引用修復
│   └── omc.md                   # oh-my-claudecode (OMC) 多代理協作層
└── backup/                      # 舊版備份，僅存在本機（.gitignore 排除）
```

各檔案的詳細用途與讀取時機，見 [`HARNESS/README.md`](HARNESS/README.md)。

## 工作流程 v2 與技能安裝

新功能、bug 和多步驟工作都走 [`HARNESS/rules/workflow-v2.md`](HARNESS/rules/workflow-v2.md)，入口 `CLAUDE.md` 會自動帶到，不用下指令。

### 1. 怎麼開始
* **一般情況**：直接說要做什麼。需求不清楚時，AI 會用 `/grill-with-docs` 問你，再用 `/to-spec`、`/to-tickets` 轉成規格與工單。
* **全自動**：開頭寫「全自動，不用問我」，由 AI 互相盤問、開單、實作並併回主分支，不會推送：
  ```
  全自動，不用問我。
  想法：<要做什麼>
  目標：<怎樣算完成>
  不做：<明確排除的範圍>
  ```

專案需要有工單系統（`/setup-matt-pocock-skills` 設定的本機檔案工單也算），沒有時改用計畫書。建議安裝 [Orca](https://github.com/stablyai/orca)；沒有時流程不變，工具改用 herdr，再不行用 git。每個專案第一次使用前，先執行一次 `/setup-matt-pocock-skills`。

### 2. 安裝所需的 skill
* **用安裝器（建議）**：讀取 [`HARNESS/skills-manifest-workflow.txt`](HARNESS/skills-manifest-workflow.txt)，列出缺少的項目，同意後安裝到全域。
  ```bash
  uv run HARNESS/install-skills.py
  ```
* **手動安裝**：以下裝到全域；只裝在目前專案時拿掉 `-g`。
  ```bash
  npx skills add https://github.com/mattpocock/skills -s setup-matt-pocock-skills -s grill-with-docs -s grilling -s domain-modeling -s to-spec -s to-tickets -s implement-spec -s tdd -s code-review -g -y -a '*'
  npx skills add https://github.com/DietrichGebert/ponytail -s ponytail -g -y -a '*'
  npx skills add https://github.com/stablyai/orca -s orca-cli -g -y -a '*'
  ```

### 3. 技能更新與刪除方式 (Update & Remove)

* **更新技能 (Update)**：更新已安裝之技能至遠端 Git 最新版本
  ```bash
  npx skills update
  ```

* **刪除/解除安裝技能 (Remove)**：
  * **刪除全域技能**：
    ```bash
    npx skills remove <skill_name> -g
    ```
  * **刪除專案本機技能**：
    ```bash
    npx skills remove <skill_name>
    ```

## 維護原則

- 要修改任何制度檔，先讀 `HARNESS/maintenance-protocol.md`。
- `CLAUDE.md` 超過 60 行即為警訊；新規則一律進 `rules/` 子檔並在路由表加一行。
- 搬移 repo 後重跑 `uv run HARNESS/install.py` 即可，會更新 `~/.claude/harness` 連結與各 Agent 的入口。
- 所有腳本均為 Python（`*.py`），支援 Windows/WSL/Linux，無外部依賴。

## 命令行工具

安裝後可直接使用：

```bash
harness-install    # 安裝並配置 harness
harness-check      # 執行健康檢查
harness-uninstall  # 解除安裝
```
