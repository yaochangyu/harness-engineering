# Orca 派工 CLI worker（agy / claude / copilot）

每張工單一個 worktree 帶一個對話，用 `agent send` 送後續指令、以回報檔取結果。流程與角色見 [workflow-v2.md](workflow-v2.md)，模型與切換見 [model-routing.md](model-routing.md)；專案另有操作手冊時，專案的值與腳本以手冊為準。

## 開 worktree 與對話

開 worktree 的 fallback 順序：**`orca` worktree → `herdr worktree` → `git worktree`**，前一個不可用才用下一個。

三種都開在 `../.worktrees/<專案>/<單號>-<slug>`（相對於 repo 根目錄，指令也在 repo 根目錄執行），資料夾名稱必須帶工單的單號與名稱，例如 `../.worktrees/auth-platform/2-login-page`。不放在 repo 裡面（會讀到兩份 `CLAUDE.md`，.NET、npm 也會往上層用到主分支的檔案）：

- **orca**：每個專案設定一次，之後自動加上專案名稱這一層，`--name` 填 `<單號>-<slug>`。`<setup-id>` 用 `orca-ide project setups --json` 查。
  ```bash
  orca-ide project setup-update --setup <setup-id> --worktree-base-path ../.worktrees --json </dev/null
  ```
- **herdr**：`herdr worktree create --cwd <repo> --branch <分支> --base <主分支> --path ../.worktrees/<專案>/<單號>-<slug> --no-focus`
- **git**：`git worktree add -b <分支> ../.worktrees/<專案>/<單號>-<slug> <主分支>`

實作子代理的 worktree 開在該單 worktree 的旁邊，由 worktree 對話先用 `git worktree add` 開好，再把絕對路徑交給子代理。不用 Agent 工具的 `isolation: "worktree"`，它固定開在 repo 裡面的 `.claude/worktrees/`。

```bash
# 開 worktree 並啟動對話；取 result.worktree.path 與 result.launch.outcome.sessionId
orca-ide worktree create --repo name:<repo> --name <單號>-<slug> --issue <單號> --base-branch <主分支> --no-parent <啟動參數> --prompt '<第一段指令>' --json </dev/null
# 送下一段指令；取 result.receipt.requestId
orca-ide agent send orca_session_id:<sessionId> '<指令>' --json </dev/null
# 查狀態、讀對話內容
orca-ide agent show orca_session_id:<sessionId> --json </dev/null
orca-ide agent read orca_session_id:<sessionId> --json </dev/null
```

路線 B 的主筆不開 worktree，直接在主 checkout 開對話，後續一樣用 `agent send`：

```bash
orca-ide agent launch <審查欄啟動參數> --worktree path:<repo 根目錄的絕對路徑> --prompt '/grill-with-docs <指令>' --json </dev/null
```

- 主筆只提交自己寫的文件到主分支，不動其他未提交的修改；主筆完成並提交後，主對話才開工單的 worktree。
- `<啟動參數>` 從 [model-routing.md](model-routing.md) 的「工單流程的模型表」整段貼上；terminal 模式的後續指令與讀取方式也見該檔。`prompt.outcome` 為 `journaled` 或 `handed-to-terminal` 才算指令已送達。
- `orca-ide` 指令結尾一律加 `</dev/null`，否則在 WSL 會掛住；從 Python 呼叫時設 `stdin=subprocess.DEVNULL`。
- 指令用單引號包住。`/grill-with-docs`、`/to-spec`、`/to-tickets`、`/implement-spec` 只能放在訊息最前面，寫在句中不會載入，agent 也不能自行載入，所以各自送一則。
- 一則訊息只有第一個 slash command 會載入，`/implement-spec /ponytail` 的第二個只會當成文字；要在同一則一起送時，第二個寫成「先用 Skill 工具載入 ponytail」。子代理不會繼承已載入的 skill，要另外交代。
- 每個 Bash 呼叫的變數不會保留，每次都要重新設定。
- 不用 `worker-start` 或 `terminal create --command` 啟動 CLI，在 WSL 容易卡在 `agent_readiness: timeout`。

## 指令樣板

`<...>` 由專案文件提供，或換成實際值。每份指令結尾都接上「共同結尾」：

> 你只負責這張單的這些步驟，不要做其他步驟、不要開 Orca worktree 或對話。不 push、不併回主分支、不關單。commit 訊息依專案格式，不可有 Co-authored-by。流程外發現的問題寫進回報，不要自行開單。須由使用者決定的事（產品行為、安全或風險取捨、難以回復的動作）另列並附選項，其餘直接裁定。完成後把實際執行的指令、結果（失敗、略過照實寫）、commit 與待決事項寫到 .scratch/<回報檔>.tmp，最後才 mv 成 .scratch/<回報檔>。

| 段落 | 回報檔 | 指令 |
|---|---|---|
| 步驟 1、2 | `test.md` | `先讀 CLAUDE.md 與 <工單>，為 #<單號> 撰寫測試案例：<測試寫法>。不寫產品程式。實跑確認每個新案例都因功能未實作而紅燈，不是編譯、環境或步驟錯誤；斷言「不顯示」前先等畫面載入完成，避免假綠。只跑新增與受影響的案例，不跑完整測試（<完整測試>）。<隔離環境>。接著派審查子代理：<步驟 2 審查>。依裁定修正測試並重新確認紅燈。` |
| 步驟 3、4 | `dev.md` | `/implement-spec 先用 Skill 工具載入 ponytail，並要求每個實作子代理也先載入。只做 #<單號>，不做其他單。以目前分支為整合分支，不另開整合分支、不開 PR；子代理的 worktree 由你執行 git worktree add -b <單號>-impl-<序號> ../<單號>-impl-<序號> 開好，把絕對路徑交給它並要求只在該處工作，不用 Agent 工具的 isolation 參數；完成後併回本分支並清除。略過內建的 code-review。先讀 CLAUDE.md、<工單>、.scratch/test.md 與 .scratch/review-test.md。你和子代理都只跑本單相關的測試，不跑完整測試（<完整測試>），回報寫明跑了哪些。<隔離環境>；子代理共用這一套，不可同時起兩套。完成後派審查子代理：<步驟 4 審查>。修正其中的明確缺陷，涉及決策的列入回報。` |
| 補修 | `fix1.md`、`fix2.md`… | `/ponytail 讀 .scratch/<來源回報檔>，修正其中的 <項目>，只跑本單相關的測試，回報寫明跑了哪些。<隔離環境>。` |
| 併回前 | `merge.md` | `最新的 <主分支> 已併入本分支，跑完整測試（<完整測試>），不改程式，逐一列出各組測試的結果。<隔離環境>。` |

## 派審查與仲裁子代理

由 worktree 對話派全新的子代理，自己不審；子代理只寫回報檔，不修改其他檔案。跨單的仲裁由主對話派。

| 用途 | 回報檔 | 交給子代理的內容 |
|---|---|---|
| 步驟 2 審查 | `review-test.md` | `先讀 CLAUDE.md、<工單>，唯讀審查 #<單號> 的測試案例：對照驗收條件、規格、ADR，找漏測、假綠、假紅與無法落地的步驟。每個問題直接裁定怎麼改。需要實跑時只跑本單的案例，不跑完整測試（<完整測試>）。` |
| 步驟 4 審查 | `review-code.md` | `使用 Skill 工具執行 code-review skill（Matt Pocock 的雙軸審查），固定點為 <主分支>，規格為 <工單> 與其連結的規格文件。只審查，不改程式。需要實跑時只跑本單相關的測試，不跑完整測試（<完整測試>），並把這條轉達給你派的子代理。把發現分成「明確缺陷」與「涉及決策」。` |
| 仲裁 | `arbitrate1.md`… | `先讀 CLAUDE.md 與 <相關檔案>，針對 <問題> 裁定作法並說明理由，不改檔案。` |

型號用審查欄，指定方式見 [model-routing.md](model-routing.md)「審查子代理的型號」。

## 等待與檢查回報

```bash
timeout 3600 bash -c 'until [ -s "$1" ]; do sleep 15; done' _ <worktree>/.scratch/<回報檔>
```

- 以背景執行。送指令前先刪除同名舊檔；回報檔出現才算完成。
- 逾時（結束碼 124）就用 `agent show`、`agent read` 判斷是執行中、等待回答還是額度用完（terminal 模式改用 `terminal read --screen`）；不要用 `quota` 之類的關鍵字比對，程式碼裡也會出現。
- 對照 `git log <主分支>..HEAD` 與測試輸出；沒寫實際指令與結果就退回補跑；併回前的回報缺少任何一組測試結果也退回。

## 收尾
專案有收尾腳本時整段執行；沒有才依序做以下步驟。任何一步失敗就停下查原因，不用 `--force` 或 `branch -D`：

1. worktree 沒有未提交的檔案。
2. 併入最新主分支到該單分支，跑完整測試並通過（主分支沒前進也要跑）。
3. `git merge --ff-only` 併回，並以 `git merge-base --is-ancestor` 確認主分支已含該分支。
4. 清掉隔離環境，刪除 worktree 與分支。
5. 關單。

併入主分支時若有衝突，先 `git merge --abort`，交該單的 worktree 對話合併並解衝突。

## 只在使用者明確要求 `/orchestration` 時

工單流程不使用這一節。

1. 先建立 Run 與獨立信箱分頁，把 Run 綁到信箱，避免 Orca 訊息一直注入主對話：
   ```bash
   orca-ide orchestration run-create --objective "<目標>" --json </dev/null
   orca-ide terminal create --worktree current --title "coordinator-mailbox" --json </dev/null
   orca-ide orchestration run-use --id <runId> --from <mailbox_handle> --json </dev/null
   ```
2. 依「開 worktree 與對話」啟動每個 agent。
3. 建立任務並派工：
   ```bash
   orca-ide orchestration task-create --run <runId> --task-title "<標題>" --spec "<內容>" --json </dev/null
   orca-ide orchestration dispatch --task <taskId> --to <handle> --run <runId> --return-preamble --json </dev/null
   ```

- 內容用 `--spec "$(cat ...)"` 或相對路徑；`--spec-file` 傳 WSL 絕對路徑會回 `ENOENT`。
- 任務內容要寫明：agent 執行 `orca-ide` 指令（含 `worker_done`、`ask`、`send`）時，結尾也要加 `</dev/null`。
- 長文字換行攤平成單一空格再送出；卡住時以 `--interrupt </dev/null` 觸發。
