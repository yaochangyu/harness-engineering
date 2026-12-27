# Project Directory Tree

## Root
- [README.md](README.md) - 專案說明與快速開始指南
- [pyproject.toml](pyproject.toml) - 專案配置檔
- [CLAUDE.md](CLAUDE.md) - 實體檔案，內容同步自 `HARNESS/CLAUDE.md`
- [.archive/](.archive) - 已封存的實作計畫目錄
- [.issues/](.issues) - 問題/教訓紀錄目錄（harness-install、windows-encoding、solidify-root-claude、workflow-v2）

## skills/ - Claude Code 專案層級 skills
### harness-install/
- [SKILL.md](skills/harness-install/SKILL.md) - 安裝精靈：載入制度庫、env.md 訪談、健康檢查、導覽
- [CLI-TOOLS-GUIDE.md](skills/harness-install/CLI-TOOLS-GUIDE.md) - CLI 工具選擇使用指南


## HARNESS/ - 制度檔案目錄
- [CLAUDE.md](HARNESS/CLAUDE.md) - 入口：核心規則＋路由表
- [AI-INSTRUCTIONS-MAPPING.md](HARNESS/AI-INSTRUCTIONS-MAPPING.md) - AI 代理指令檔完整位置對應表
- [diagnosis.md](HARNESS/diagnosis.md) - harness 三大問題診斷
- [judgment-rubrics.md](HARNESS/judgment-rubrics.md) - 四套判準表
- [delegation-templates.md](HARNESS/delegation-templates.md) - 何時派 subagent、派工 prompt 模板
- [maintenance-protocol.md](HARNESS/maintenance-protocol.md) - 制度檔修改權限與維護協議
- [plan-template.md](HARNESS/plan-template.md) - 實作計畫範本
- [env.example.md](HARNESS/env.example.md) - 個人環境配置範本
- [README.md](HARNESS/README.md) - 制度檔細部用途說明
- [select-cli-tools.py](HARNESS/select-cli-tools.py) - 互動式 AI CLI 工具選擇器
- [install.py](HARNESS/install.py) - 安裝與連結腳本
- [install-skills.py](HARNESS/install-skills.py) - 全域 skills 安裝腳本
- [skills-manifest.txt](HARNESS/skills-manifest.txt) - 全域通用工具 skills 安裝清單
- [skills-manifest-workflow.txt](HARNESS/skills-manifest-workflow.txt) - 全域工作流程 skills 安裝清單
- [check_harness.py](HARNESS/check_harness.py) - 健康檢查腳本
- [entry_block.py](HARNESS/entry_block.py) - 入口檔引用區塊與 `~/.claude/harness` 連結
- [uninstall.py](HARNESS/uninstall.py) - 卸載還原腳本

### tests/ - 測試與回歸檢查目錄
- [test_check_harness.py](HARNESS/tests/test_check_harness.py) - 健康檢查單元測試
- [test_entry_block.py](HARNESS/tests/test_entry_block.py) - 入口引用區塊與連結單元測試
- [test_install_bootstrap.py](HARNESS/tests/test_install_bootstrap.py) - 安裝啟動單元測試
- [workflow-v2-regression.md](HARNESS/tests/workflow-v2-regression.md) - `workflow-v2` 回歸測試題庫與驗收檢查清單

### rules/ - 子制度檔案目錄
- [tools.md](HARNESS/rules/tools.md) - 工具使用規範 (rtk, ctx7 等)
- [preprocess.md](HARNESS/rules/preprocess.md) - 文件 / PDF / Office / 圖片分析前處理規範
- [git.md](HARNESS/rules/git.md) - Git commit, MR 與憑證安全規範
- [workflow-v2.md](HARNESS/rules/workflow-v2.md) - 目前的工作流程（分流、對齊、工單、計畫書）
- [orca-cli-workers.md](HARNESS/rules/orca-cli-workers.md) - Orca 操作（開 worktree 與對話、指令樣板、等待回報、收尾）
- [model-routing.md](HARNESS/rules/model-routing.md) - 模型選擇（工單模型表、subagent 選型、換工具、升降級）
- [codegraph.md](HARNESS/rules/codegraph.md) - CodeGraph 用法與入口引用修復
- [dotnet.md](HARNESS/rules/dotnet.md) - .NET 與 Cucumber 開發原則
- [python.md](HARNESS/rules/python.md) - Python 開發原則（uv）
- [omc.md](HARNESS/rules/omc.md) - oh-my-claudecode (OMC) 多代理協作層
