# 工作流程 v2

與專案 `CLAUDE.md` 衝突時，以專案為準。

## 1. 先判斷走哪條路

| 情境 | 做法 |
|---|---|
| 改錯字、調設定、改文件 | 直接做，做完回報 |
| 新功能或 bug | 先開單，走第 3 節「工單流程」；需求或設計邊界不清楚時，先走第 2 節「對齊」 |
| 不屬於工單的多步驟工作（例如環境整理、搬移） | 走第 6 節「計畫書」 |

專案沒有工單系統或不能用 Orca 時，改走第 6 節「計畫書」。

## 2. 對齊（需求不清楚時）

1. `/grill-with-docs`：盤問需求與設計邊界。新詞寫進 `CONTEXT.md`，難以逆轉的架構決策寫進 `docs/adr/`。
2. `/to-spec`：把共識整理成規格。
3. `/to-tickets`：拆成工單，標明阻擋關係。

只想檢驗想法、不需要產出文件時，用 `/grilling`。

## 3. 工單流程

每張單一個 worktree，名稱含單號。

1. **寫測試**：撰寫測試案例，實跑確認紅燈。（Orca tab）
2. **審測試**：審查測試案例，通過才可實作。（步驟 1 的 tab 派子代理）
3. **開發**：使用 `/implement-spec` 與 `/ponytail`。（Orca tab）
4. **審程式碼**：使用 Matt Pocock 的 `/code-review`。（步驟 3 的 tab 派子代理）

### 角色
- **主對話**只協調：開單、建 worktree、開 tab、送指令、等回報檔、收尾。不寫產品程式、不審查、不派審查子代理。
- **Orca tab 的 agent** 只做指令交代的那一步；審查子代理與 skill 所需的子代理由它派送。

### 推進
- 步驟 2 有問題時由審查者裁定改法，送回步驟 1 的 tab 修正並重新確認紅燈，再進步驟 3。
- 步驟 4 的明確缺陷交步驟 3 的 tab 修正，相關測試通過即可，不需重審。
- 步驟 1、2 可多張單並行；步驟 3、4 等阻擋的單併回主分支後才開始，開始前先併入最新的主分支。
- 每個 worktree 的 port、網段、容器專案名稱都要不同，用完清掉。
- 途中發現既有問題、功能缺口或不穩定的測試（先單獨重跑確認），由主對話開單並標阻擋關係，事後回報。
- 完整測試通過後，專案 `CLAUDE.md` 已授權就直接併回、刪 worktree、關單，接著做下一張；沒授權就先問。

### 測試時機

完整測試只在併回前跑一次，其他時候只跑相關測試。

| 時機 | 跑什麼 |
|---|---|
| 步驟 1 寫測試、步驟 2 退回修測試 | 新增與受影響的案例，確認紅／綠燈 |
| 步驟 3 開發、缺陷修正 | 本單相關的測試專案、案例與 e2e |
| 併回前（併入最新主分支後） | 完整測試，主分支沒前進也要跑 |

- 回報寫明跑了哪些、沒跑哪些。
- 併回前一次只跑一張單的完整測試。
- 失敗的案例先單獨重跑，分辨是不穩定還是缺陷。
- 完整測試的範圍與指令以專案 `CLAUDE.md` 為準。

### 模型

| 順序 | 步驟 1、3 與缺陷修正 | 步驟 2、4 審查與仲裁 |
|---|---|---|
| 1 | Claude `sonnet` | Claude `opus` |
| 2 | Antigravity `gemini-4-hydrogen-medium` | Antigravity `gemini-4-neon-medium` |
| 3 | Copilot `claude-sonnet-5.5` | Copilot `claude-opus-5.5` |

前一順位額度不足或無法使用時，由主對話自行換下一個，不用問，事後回報換了什麼。三個順位都不能用時，通知使用者原因與最早的重置時間，等可用後繼續。

## 4. 決策

- **先仲裁、照結果做、事後回報**：開哪張單、工作怎麼切、技術作法。開新的 Orca tab，用審查欄的模型仲裁。
- **才問使用者**：產品行為、安全或風險取捨、難以回復的動作、本來就要使用者選方案的事。push 一律先問。
- 問的時候用 `AskUserQuestion` 列 2～4 個選項，建議的放第一個；先發 `PushNotification`。

## 5. Orca 操作

### 開 worktree 與 tab

```bash
orca-ide worktree create --repo name:<repo> --name <單號>-<slug> --issue <單號> --base-branch <主分支> --no-parent --json </dev/null
orca-ide terminal create --worktree name:<單號>-<slug> --title "步驟1 寫測試" --json </dev/null   # 取 result.terminal.handle
orca-ide terminal send --terminal <handle> --text '<啟動指令>' --enter </dev/null
orca-ide terminal wait --terminal <handle> --for tui-idle --timeout-ms 60000 </dev/null
orca-ide terminal read --terminal <handle> --screen </dev/null
```

| 工具 | 啟動指令 |
|---|---|
| Claude | `claude --dangerously-skip-permissions --model <型號>` |
| Antigravity | `agy --dangerously-skip-permissions --model <型號>` |
| Copilot | `copilot --yolo --model <型號>` |

- `orca-ide` 指令結尾一律加 `</dev/null`，否則在 WSL 會掛住。
- 畫面停在「信任此資料夾」時先選信任，看到輸入列後才送指令。
- 指令寫成一行、用單引號包住，slash command 放最前面；送出後再讀一次畫面，確認已開始執行。
- 只用 `terminal send` 送指令、以回報檔取結果，不使用 orchestration 的 Run／dispatch。

### 每份指令的共同結尾

> 你只負責這一步，不要做其他步驟、不要開 Orca tab。不 push、不併回主分支、不關單。commit 訊息不可有 Co-authored-by。流程外發現的問題寫進回報，不要自行開單。完成後把實際執行的指令、結果（失敗、略過照實寫）、commit 與待決事項寫到 .scratch/<回報檔>.tmp，最後才 mv 成 .scratch/<回報檔>。

步驟 3 另外寫明：只做該單、以該單分支為整合分支、不開 PR、略過 `/implement-spec` 內建的 code review。

### 派審查子代理

把審查指令送到該步驟的 tab，最前面加上：

> 這一步是審查：由你派一個全新的子代理執行下列工作，你自己不審。子代理只寫回報檔，不修改其他檔案。

Claude tab 指定子代理 `model: opus`；Antigravity、Copilot tab 先用 `/model` 切到審查型號，審完切回。

### 等待與檢查回報

```bash
timeout 3600 bash -c 'until [ -s "$1" ]; do sleep 15; done' _ <worktree>/.scratch/<回報檔>
```

- 送指令前先刪除同名舊檔；回報檔出現才算完成。
- 逾時就讀畫面，判斷是執行中、等待輸入還是額度用完。
- 回報沒寫實際指令與結果就退回補跑；併回前的回報缺少任何一組測試結果也退回。

### 換工具
- `agy usage` 查 Antigravity 額度。
- Copilot 出現 `Access denied by policy settings` 時，用 `gh api copilot_internal/user --jq '{access_type_sku,cli_enabled}'` 查訂閱；`cli_enabled` 為 `false` 就跳過並告知使用者。
- 做到一半才換時，在同一個 worktree 開新 tab，指令加上「前一個 agent 因額度中斷，先看 git status、git diff 與 git log <主分支>..HEAD，接續未完成的部分，不要重做」。

### 收尾
專案有收尾腳本時整段執行；沒有才依序做以下步驟。任何一步失敗就停下查原因，不用 `--force` 或 `branch -D`：

1. worktree 沒有未提交的檔案。
2. 併入最新主分支到該單分支，跑完整測試並通過（主分支沒前進也要跑）。
3. `git merge --ff-only` 併回，並以 `git merge-base --is-ancestor` 確認主分支已含該分支。
4. 清掉隔離環境，刪除 worktree 與分支。
5. 關單。

## 6. 計畫書（非工單的多步驟工作）

1. 以 `plan-template.md` 建立 `{功能英文名}-{YYYY-MM-DD}.plan.md`，進度只用狀態欄 ⬜ 🟦 ✅ ⚠️。
2. 使用者確認計畫後才開始；每步做完更新狀態並等確認。使用者說「自動執行」就連續做。
3. 全部完成後移到 `.archive/`。
4. session 開始時若有未完成的 `*.plan.md`，問使用者要繼續、略過還是封存。

## 7. 共同規則

- **失敗紀錄**：動手前先讀 `.issues/{功能}.issues.md`；某個方法失敗或步驟標為 ⚠️ 時，立即把失敗的方法、原因與改用的作法寫進去，格式見 `maintenance-protocol.md`。
- **完成條件**：build 與測試實際跑過且通過，結果附在回報。
- **`tree.md`**：專案已有這份檔案時，檔案異動要同步更新。
- **缺少 skill 或 CLI**：列出安裝指令，問使用者裝在專案還是全域；使用者拒絕才用替代方式，並在回報註明。
- **專案資訊不足**：專案 `CLAUDE.md` 沒寫測試指令、隔離環境、主分支或自動併回授權時，先問使用者。
