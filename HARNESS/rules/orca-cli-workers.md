# Orca 派工 CLI worker（agy / claude / copilot）

用 `terminal send` 送指令、以回報檔取結果。流程、角色與模型見 [workflow-v2.md](workflow-v2.md)；專案另有操作手冊時，專案的值與腳本以手冊為準。

## 開 worktree 與 tab

開 worktree 的 fallback 順序：**`orca` worktree → `herdr worktree`（`herdr worktree create --cwd <repo> --branch <分支> --base <主分支>`）→ `git worktree`**；沒有 Orca worktree 時改用 `herdr worktree`，仍不可用最後才用 `git worktree`。

```bash
orca-ide worktree create --repo name:<repo> --name <單號>-<slug> --issue <單號> --base-branch <主分支> --no-parent --json </dev/null
orca-ide terminal create --worktree name:<單號>-<slug> --title "步驟1 寫測試" --json </dev/null   # 取 result.terminal.handle
orca-ide terminal send --terminal <handle> --text '<啟動指令>' --enter </dev/null
orca-ide terminal wait --terminal <handle> --for tui-idle --timeout-ms 60000 </dev/null
orca-ide terminal read --terminal <handle> --screen </dev/null
```

`<型號>` 依 [workflow-v2.md](workflow-v2.md)「模型」填入：

| 工具 | 啟動指令 |
|---|---|
| Claude | `claude --dangerously-skip-permissions --model <型號>` |
| Antigravity | `agy --dangerously-skip-permissions --model <型號>` |
| Copilot | `copilot --yolo --model <型號>` |

- `orca-ide` 指令結尾一律加 `</dev/null`，否則在 WSL 會掛住；從 Python 呼叫時設 `stdin=subprocess.DEVNULL`。
- 畫面停在「信任此資料夾」時先選信任，看到輸入列後才送指令。
- 指令寫成一行、用單引號包住，slash command 放最前面（`/implement-spec` 寫在句中不會載入）；送出後再讀一次畫面，確認已開始執行。
- 每個 Bash 呼叫的變數不會保留，每次都要重新設定。
- 不用 `worker-start` 或 `terminal create --command` 啟動 CLI，在 WSL 容易卡在 `agent_readiness: timeout`。

## 指令樣板

`<...>` 由專案文件提供，或換成實際值。每份指令結尾都接上「共同結尾」：

> 你只負責這一步，不要做其他步驟、不要開 Orca tab。不 push、不併回主分支、不關單。commit 訊息依專案格式，不可有 Co-authored-by。流程外發現的問題寫進回報，不要自行開單。須由使用者決定的事（產品行為、安全或風險取捨、難以回復的動作）另列並附選項，其餘直接裁定。完成後把實際執行的指令、結果（失敗、略過照實寫）、commit 與待決事項寫到 .scratch/<回報檔>.tmp，最後才 mv 成 .scratch/<回報檔>。

| 步驟 | 回報檔 | 指令 |
|---|---|---|
| 1 | `step1.md` | `先讀 CLAUDE.md 與 <工單>，為 #<單號> 撰寫測試案例：<測試寫法>。不寫產品程式。實跑確認每個新案例都因功能未實作而紅燈，不是編譯、環境或步驟錯誤；斷言「不顯示」前先等畫面載入完成，避免假綠。<隔離環境>。` |
| 2 | `step2.md` | `先讀 CLAUDE.md、<工單> 與 .scratch/step1.md，唯讀審查 #<單號> 的測試案例：對照驗收條件、規格、ADR，找漏測、假綠、假紅與無法落地的步驟。每個問題直接裁定怎麼改。` |
| 3 | `step3.md` | `/implement-spec 只做 #<單號>，不做其他單。以目前分支為整合分支，不另開整合分支、不開 PR；子代理的 worktree 完成後併回本分支並清除。略過內建的 code-review。撰寫程式碼必須使用 /ponytail。先讀 CLAUDE.md、<工單>、.scratch/step1.md 與 .scratch/step2.md。完成後只跑本單相關的測試，回報寫明跑了哪些。<隔離環境>；子代理共用這一套，不可同時起兩套。` |
| 4 | `step4.md` | `使用 Skill 工具執行 code-review skill（Matt Pocock 的雙軸審查），固定點為 <主分支>，規格為 <工單> 與其連結的規格文件。只審查，不改程式。把發現分成「明確缺陷」與「涉及決策」。` |
| 修正 | `fix1.md`、`fix2.md`… | `讀 .scratch/<來源回報檔>，修正其中的 <項目>，使用 /ponytail，只跑本單相關的測試，回報寫明跑了哪些。<隔離環境>。`（步驟 2 退回時改為「只改測試、不寫產品程式」） |
| 併回前 | `merge.md` | `最新的 <主分支> 已併入本分支，跑完整測試（<完整測試>），不改程式，逐一列出各組測試的結果。<隔離環境>。` |
| 仲裁 | `arbitrate1.md`… | `先讀 CLAUDE.md 與 <相關檔案>，針對 <問題> 裁定作法並說明理由，不改檔案。` |

## 派審查子代理

把步驟 2、4 的指令送到該步驟的 tab（步驟 2 送步驟 1 的 tab，步驟 4 送步驟 3 的 tab），最前面加上：

> 這一步是審查：由你派一個全新的子代理執行下列工作，你自己不審。子代理只寫回報檔，不修改其他檔案。

型號依 [workflow-v2.md](workflow-v2.md)「模型」的審查欄：Claude tab 在派子代理時指定 `model`；Antigravity、Copilot tab 先用 `/model` 切到審查型號，審完切回。

## 等待與檢查回報

```bash
timeout 3600 bash -c 'until [ -s "$1" ]; do sleep 15; done' _ <worktree>/.scratch/<回報檔>
```

- 以背景執行。送指令前先刪除同名舊檔；回報檔出現才算完成。
- 逾時（結束碼 124）就讀畫面，判斷是執行中、等待輸入還是額度用完；不要用 `quota` 之類的關鍵字比對，程式碼裡也會出現。
- 對照 `git log <主分支>..HEAD` 與測試輸出；沒寫實際指令與結果就退回補跑；併回前的回報缺少任何一組測試結果也退回。

## 換工具
- `agy usage` 查 Antigravity 額度。
- Copilot 出現 `Access denied by policy settings` 時，用 `gh api copilot_internal/user --jq '{access_type_sku,cli_enabled}'` 查訂閱；`cli_enabled` 為 `false` 就跳過並告知使用者。
- 做到一半才換時，在同一個 worktree 開新 tab，指令加上「前一個 agent 因額度中斷，先看 git status、git diff 與 git log <主分支>..HEAD，接續未完成的部分，不要重做」。

## 收尾
專案有收尾腳本時整段執行；沒有才依序做以下步驟。任何一步失敗就停下查原因，不用 `--force` 或 `branch -D`：

1. worktree 沒有未提交的檔案。
2. 併入最新主分支到該單分支，跑完整測試並通過（主分支沒前進也要跑）。
3. `git merge --ff-only` 併回，並以 `git merge-base --is-ancestor` 確認主分支已含該分支。
4. 清掉隔離環境，刪除 worktree 與分支。
5. 關單。

併入主分支時若有衝突，先 `git merge --abort`，交該單最近使用的 tab 合併並解衝突。

## 只在使用者明確要求 `/orchestration` 時

工單流程不使用這一節。

1. 先建立 Run 與獨立信箱分頁，把 Run 綁到信箱，避免 Orca 訊息一直注入主對話：
   ```bash
   orca-ide orchestration run-create --objective "<目標>" --json </dev/null
   orca-ide terminal create --worktree current --title "coordinator-mailbox" --json </dev/null
   orca-ide orchestration run-use --id <runId> --from <mailbox_handle> --json </dev/null
   ```
2. 依「開 worktree 與 tab」為每個 agent 開 tab 並啟動 CLI。
3. 建立任務並派工：
   ```bash
   orca-ide orchestration task-create --run <runId> --task-title "<標題>" --spec "<內容>" --json </dev/null
   orca-ide orchestration dispatch --task <taskId> --to <handle> --run <runId> --return-preamble --json </dev/null
   ```

- 內容用 `--spec "$(cat ...)"` 或相對路徑；`--spec-file` 傳 WSL 絕對路徑會回 `ENOENT`。
- 任務內容要寫明：agent 執行 `orca-ide` 指令（含 `worker_done`、`ask`、`send`）時，結尾也要加 `</dev/null`。
- 長文字換行攤平成單一空格再送出；卡住時以 `--interrupt </dev/null` 觸發。
