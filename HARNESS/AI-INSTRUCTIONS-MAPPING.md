# AI 代理指令檔完整位置對應表

基於實際檢查與 `HARNESS/install.py` 安裝機制。`HARNESS/…` 是相對於 harness-engineering repo 根目錄的路徑。

## 已確認的文件位置

### 源檔位置（Repo 層）

| AI 代理 | 源檔位置 | 說明 |
|--------|--------|------|
| **全部已支援代理** | `HARNESS/CLAUDE.md` | 單一事實來源，所有入口引用或 symlink 皆指向此檔 |

### Windows 用戶家目錄映射（由 `HARNESS/install.py` 建立）

| AI 代理 | 位置 | 指向 / 內容 | 類型 |
|--------|------|------|------|
| **共用連結** | `%USERPROFILE%\.claude\harness` | `HARNESS/` | SymLink / Junction |
| **Claude** | `%USERPROFILE%\.claude\CLAUDE.md` | `@~/.claude/harness/CLAUDE.md` | 引用區塊 |
| **Gemini / Antigravity** | `%USERPROFILE%\.gemini\GEMINI.md` | `@[harness](~/.claude/harness/CLAUDE.md)` | 引用區塊 |
| **Copilot** | `%USERPROFILE%\.github\copilot-instructions.md` | `HARNESS/CLAUDE.md` | SymLink（無權限時複製） |
| **Copilot** | `%USERPROFILE%\.copilot\copilot-instructions.md` | `HARNESS/CLAUDE.md` | SymLink（無權限時複製） |
| **OpenCode** | `%USERPROFILE%\.config\opencode\AGENTS.md` | `HARNESS/CLAUDE.md` | SymLink（無權限時複製） |

### WSL/Linux 用戶家目錄映射（由 `HARNESS/install.py` 建立）

| AI 代理 | 位置 | 指向 / 內容 | 類型 | 狀態 |
|--------|------|------|------|------|
| **共用連結** | `~/.claude/harness` | `HARNESS/` | 相對路徑 SymLink | ✅ 已建立 |
| **Claude** | `~/.claude/CLAUDE.md` | `@~/.claude/harness/CLAUDE.md` | 引用區塊 | ✅ 已建立 |
| **Gemini / Antigravity** | `~/.gemini/GEMINI.md` | `@[harness](~/.claude/harness/CLAUDE.md)` | 引用區塊 | ✅ 已建立 |
| **Copilot** | `~/.github/copilot-instructions.md` | `HARNESS/CLAUDE.md` | 相對路徑 SymLink | ✅ 已建立 |
| **Copilot** | `~/.copilot/copilot-instructions.md` | `HARNESS/CLAUDE.md` | 相對路徑 SymLink | ✅ 已建立 |
| **OpenCode** | `~/.config/opencode/AGENTS.md` | `HARNESS/CLAUDE.md` | 相對路徑 SymLink | ✅ 已建立 |
| **Hermes** | `~/.hermes/SOUL.md` | ⚠️ 源檔未找到 | SymLink | ❌ 待建立 |

## harness-engineering 完整結構

```
harness-engineering/
├── HARNESS/
│   ├── CLAUDE.md                          # ← Claude 主指令檔（引用與 symlink 目標）
│   ├── AI-INSTRUCTIONS-MAPPING.md         # 本檔：AI 代理指令檔位置對應表
│   ├── diagnosis.md                       # 問題診斷
│   ├── judgment-rubrics.md                # 判準表
│   ├── delegation-templates.md            # 派工範本
│   ├── maintenance-protocol.md            # 維護協議
│   ├── plan-template.md                   # 實作計畫範本
│   ├── env.example.md                     # 環境配置範本
│   ├── install.py                        # 安裝腳本
│   ├── install-skills.py                 # 全域 skills 安裝腳本
│   ├── skills-manifest.txt               # 全域 skills 安裝清單
│   ├── check_harness.py                  # 健康檢查
│   ├── entry_block.py                    # 入口引用區塊與 ~/.claude/harness 連結
│   ├── uninstall.py                      # 解除安裝
│   ├── select-cli-tools.py                # CLI 工具選擇器
│   ├── backup/                            # 備份目錄
│   └── rules/
│       ├── git.md                         # Git 操作規則
│       ├── workflow-v2.md                 # 工作流程
│       ├── dotnet.md                      # .NET 開發
│       ├── python.md                      # Python 開發（uv）
│       ├── tools.md                       # 工具使用
│       └── omc.md                         # OMC 多代理協作層
├── skills/
│   └── harness-install/
│       ├── SKILL.md                       # Skill 定義
│       └── CLI-TOOLS-GUIDE.md             # 使用指南
└── README.md                              # 專案說明

↓ Symlink 到

~/.claude/
├── CLAUDE.md → HARNESS/CLAUDE.md
├── cli/
│   ├── claude → ~/.local/bin/claude
│   ├── codex → ~/.nvm/versions/.../bin/codex
│   ├── copilot → ~/.nvm/versions/.../bin/copilot
│   ├── gemini → ~/.nvm/versions/.../bin/gemini
│   ├── hermes → ~/.local/bin/hermes
│   └── opencode → ~/.nvm/versions/.../bin/opencode
└── ...（其他目錄）
```

## 快速查詢表

### 查詢場景 1：「我要編輯 Copilot / OpenCode 的指令」

| 平台 | 入口位置 | 實際指向 |
|-----|--------|--------|
| Windows | `%USERPROFILE%\.copilot\copilot-instructions.md` | `HARNESS/CLAUDE.md` |
| WSL/Linux | `~/.copilot/copilot-instructions.md` | `HARNESS/CLAUDE.md` |
| 源檔位置 | `HARNESS/CLAUDE.md` | ← 直接編輯這個（Windows 無 symlink 權限時需重跑 `install.py` 同步） |

### 查詢場景 2：「我要編輯 Claude / Gemini 的制度檔」

| 平台 | 入口位置 | 實際指向 |
|-----|--------|--------|
| Windows | `%USERPROFILE%\.claude\CLAUDE.md` / `%USERPROFILE%\.gemini\GEMINI.md` | 透過 `%USERPROFILE%\.claude\harness` 載入 `HARNESS/CLAUDE.md` |
| WSL/Linux | `~/.claude/CLAUDE.md` / `~/.gemini/GEMINI.md` | 透過 `~/.claude/harness` 載入 `HARNESS/CLAUDE.md` |
| 源檔位置 | `HARNESS/CLAUDE.md` | ← 直接編輯這個 |

### 查詢場景 3：「我要用某個 AI CLI 工具」

| 工具 | 位置 |
|-----|-----|
| Copilot CLI | `~/.claude/cli/copilot` |
| OpenCode CLI | `~/.claude/cli/opencode` |
| Codex CLI | `~/.claude/cli/codex` |
| Gemini CLI | `~/.claude/cli/gemini` |
| Hermes CLI | `~/.claude/cli/hermes` |
| Claude CLI | `~/.claude/cli/claude` |

## 待建立/確認的項目 ⚠️

### 1. Gemini 指令檔

**現狀**：
- Windows 期望位置：`%USERPROFILE%\.gemini\GEMINI.md`
- WSL 期望位置：`~/.gemini/GEMINI.md`
- 源檔位置：已連結至此 repo 的 `HARNESS/CLAUDE.md`

**需要**：
- [x] 找到或建立 Gemini 指令檔源（已完成，與 Claude Code 共用 `HARNESS/CLAUDE.md`）
- [x] 納入 `HARNESS/install.py` 管理（支援 Windows 與 WSL/Linux）

### 2. Hermes 指令檔

**現狀**：
- WSL 期望位置：`~/.hermes/SOUL.md`
- 源檔位置：**未找到**

**需要**：
- [ ] 找到或建立 Hermes 指令檔源
- [ ] 確認應放在哪個 repo
- [ ] 納入 `HARNESS/install.py` 管理

### 3. 其他 AI 代理指令檔

目前環境中還有：
- Codex CLI ✅ （已在 `~/.claude/cli/`）
- Antigravity CLI ✅ （已與 Gemini 共用 `~/.gemini/GEMINI.md` 連結至 `CLAUDE.md`）
