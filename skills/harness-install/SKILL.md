---
name: harness-install
description: 安裝並初始化本 repo 的 harness 制度庫（載入入口、個人環境配置 env.md、健康檢查、導覽）。使用者 clone 本 repo 後說「安裝」「初始化」「setup」「裝起來」，或第一次在本 repo 目錄開 session 時使用。
---

# harness-install：安裝精靈

目標：讓 clone 本 repo 的人一次完成安裝＋個人配置＋驗證，並知道怎麼開始用。
全程使用台灣用語的繁體中文。

## 步驟 1：選擇要 symlink 的 CLI/IDE

自動掃描發現可用的 AI 代理 CLI 工具（copilot、opencode、codex、antigravity、gemini、hermes、claude 等），列出已安裝和未安裝的狀態：

```
════════════════════════════════════════════
可用的 CLI / IDE 工具
════════════════════════════════════════════

✓ 已安裝：
  1. claude          → ~/.local/bin/claude
  2. codex           → ~/.nvm/versions/node/v22.20.0/bin/codex
  3. copilot         → ~/.nvm/versions/node/v22.20.0/bin/copilot
  4. gemini          → ~/.nvm/versions/node/v22.20.0/bin/gemini
  5. hermes          → ~/.local/bin/hermes
  6. opencode        → ~/.nvm/versions/node/v22.20.0/bin/opencode

選擇要 symlink 的工具：
  a = 全部已安裝
  1,2,3,... = 選擇特定工具編號
  (直接按 Enter 略過此步驟)
```

規則：
- 自動掃描 PATH、npm global、常見 npm 套件位置
- 支持 6+ 個 AI 代理工具，並可擴展
- 已安裝的工具才能選，未安裝的工具不顯示
- 使用者可選「全部已安裝」(a) 或輸入編號組合 (1,2,3)
- 使用者略過本步驟 → 跳過 CLI symlink，只做核心安裝

## 步驟 2：跑安裝腳本

先判斷目前目錄下有沒有 `HARNESS/install.py`（代表 repo 是否已落地本機）：

- **repo 已在本機**（`HARNESS/install.py` 存在，例如已手動 `git clone` 過）：
  ```bash
  uv run HARNESS/install.py
  ```
- **repo 還沒落地**（例如這顆 skill 是透過 `npx skills add ... -g` 全域安裝的，沒有先 clone repo）：
  改跑免 clone 的 bootstrap 版本，會自動 git clone（失敗則退化成下載 tarball）到目前目錄下的
  `harness-engineering/`，落地後再串接執行完整安裝流程：
  ```bash
  uv run https://raw.githubusercontent.com/yaochangyu/harness-engineering/main/HARNESS/install.py
  ```
  想換落點或來源可加 `--target=` / `--repo=`，細節見 `HARNESS/install.py` 開頭註解。

腳本是冪等的，會自動：
- 運行 AI CLI 工具選擇器（互動式選擇要 symlink 的工具）
- 備份既有的 `~/.claude/CLAUDE.md`
- 建立連結 `~/.claude/harness`，並在 `~/.claude/CLAUDE.md`、`~/.gemini/GEMINI.md` 加一段引用，原有內容保留；
  Copilot、OpenCode 不支援引用，仍建立 symlink
- 根據選擇在 `~/.claude/cli/` 建立 CLI 工具的 symlink
- 列出 `skills-manifest.txt` 的全域 skills 安裝清單，詢問是否安裝（y/N，預設不裝）；
  同意才逐條跑 `npx skills add ... -g -y -a '*'`，單條失敗不中斷，最後印成功/失敗統計
- 檢查 CodeGraph 是否已安裝（代碼知識圖工具）；若未安裝則詢問是否要裝
- `~/.claude/env.md` 不存在時從 `HARNESS/env.example.md` 複製範本
- 跑健康檢查

若腳本失敗，把錯誤原文貼給使用者，不要腦補修法；
安裝腳本不能用時改走 `HARNESS/README.md` 的手動步驟。

### 步驟 2.1：安裝並配置 MCP（例如 Headroom）

若使用者要求額外增加 MCP 伺服器，先安裝對應 CLI，再把 MCP server **個別** 接到目標客戶端：

- **Headroom CLI 安裝**：優先 `uv tool install --python 3.13 "headroom-ai[all]"`；
  也可用 `pip install "headroom-ai[all]"`。
- **Headroom MCP 註冊**：`headroom mcp install`。
- **個別提醒**：Headroom MCP 是按 agent 各自安裝與啟用；Claude Code 與 opencode 要分開看。
  如果目前用的是 Claude Code，但 `~/.claude/settings.json` / `~/.claude/settings.local.json` 沒有 Headroom MCP，
  直接提醒使用者：「Claude Code 尚未安裝 Headroom MCP，請先安裝後重啟 Claude Code。」
- **opencode 手動配置**：確認 `~/.config/opencode/opencode.json` 的 `mcp.headroom` 已啟用：
  ```json
  {
    "headroom": {
      "type": "local",
      "command": ["headroom", "mcp", "serve"],
      "enabled": true
    }
  }
  ```
  若 `command -v headroom` 回傳的是絕對路徑，也可直接放進 `command` 陣列；配置後重啟 opencode。

## 步驟 3：訪談並填寫個人環境配置

讀 `~/.claude/env.md`。若仍是範本佔位符（含 `<GITLAB_HOST>` 等字樣），逐項詢問使用者：

| 問題 | 對應欄位 | 可略過 |
|---|---|---|
| 有自架 GitLab 或其他內網 git 主機嗎？位址是？ | `<GITLAB_HOST>` | ✅ |
| 用什麼 CLI 操作 ticket？使用說明在哪？ | `<TICKET_CLI>`、`<TICKET_CLI_DOC_URL>` | ✅ |
| 有工作專案對應表（CSV 等）嗎？路徑是？ | `<PROJECT_MAPPING_CSV_PATH>` | ✅ |
| 有本機知識庫（LLM wiki）嗎？路徑是？ | `<WIKI_ROOT>` | ✅ |
| 本機有什麼要提醒未來 session 的注意事項？ | 本機注意事項 | ✅ |

規則：
- 一次問完（用一則訊息列出所有問題），不要一題一題往返。
- 使用者略過的項目：整行刪除或標「（無）」，**不要留佔位符**。
- 填完寫回 `~/.claude/env.md`。這個檔不在版控內，內網／公司資訊只能寫在這裡。
- 若 env.md 已有實際值（沒有佔位符），跳過本步驟，只回報「env.md 已配置」。

## 步驟 4：驗證

```bash
uv run HARNESS/check_harness.py
```

- 全綠 → 繼續步驟 5。
- 有問題 → 照腳本印出的修復指令處理，修完重跑；連續兩輪修不好就停下來問使用者。
- 已知例外：若使用者自行安裝了會改 `~/.claude/CLAUDE.md` 的框架（如 OMC），
  行數警告可能持續存在，如實回報並讓使用者決定，不要自行刪除框架內容。

## 步驟 5：一分鐘導覽（安裝完成後回報）

用簡短篇幅告訴使用者：
1. 入口是 `~/.claude/CLAUDE.md`（引用本 repo 的 `HARNESS/CLAUDE.md`），每個 session 自動載入。
2. 核心機制是路由表：命中情境才讀對應子檔，不要一次全讀。
3. 紅線：內網位址、公司資訊、憑證只能寫 `~/.claude/env.md`，不可寫進 repo（公開的）。
4. 客製化入口：改制度檔前先讀 `HARNESS/maintenance-protocol.md`。
5. 之後任何 Claude 相關工具安裝／升級後，重跑 `uv run HARNESS/check_harness.py`。
