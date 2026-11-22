# Orca 派工 CLI worker（agy / claude / copilot）

適用情境：在 Orca（`/orchestration`、`orca-cli`、`orca-ide`）啟動、管理或派工 CLI worker（`antigravity`/`agy`、`claude`、`copilot` 等）。
啟動參數須依工具帶權限旗標，避免自動化執行卡在互動確認：
- `copilot`：`--yolo`
- `claude`：`--dangerously-skip-permissions`
- `agy`：`--dangerously-skip-permissions`

## 關鍵環境踩雷（WSL / `orca-ide`，必讀）

1. **避免 Orca 訊息干擾主交談 Session**：
   - 建立 Run 時若在當前 session 終端機執行，會將當前 session 綁定為 Coordinator Mailbox，導致子 agent 回報時 Orca 一直向主要 session 注入 `<USER_REQUEST>You have 1 orchestration message...</USER_REQUEST>`。
   - **對策**：開一個獨立分頁（如 `coordinator-mailbox`），用 `orca-ide orchestration run-use --id <runId> --from <mailbox_handle>` 將 Run 綁定給該獨立分頁，讓主要 session 保持乾淨無干擾。
2. **所有 `orca-ide` 指令結尾一律加 `</dev/null`**（Python 呼叫時設 `stdin=subprocess.DEVNULL`）：
   - 在 WSL 執行 `orca-ide` 若未關閉 stdin，會無限期掛住（hang）。
   - **派工 spec / prompt 中也必須明確要求子 agent**：執行任何 `orca-ide` 指令（含 `worker_done`、`ask`、`send`）時結尾務必加上 `</dev/null`。
3. **`--spec-file` 不吃 WSL 絕對路徑**：
   - Windows 側執行檔傳 `/tmp/...` 會回 `ENOENT`，改用 `--spec "$(cat ...)"` 或相對路徑。
4. **`worker-start` 與 `terminal create --command` 的限制**：
   - 實測在 WSL 易卡在 `agent_readiness: timeout`，最穩做法是：`terminal create` 開純分頁，再用 `terminal send` 手動啟動 CLI。

## 實測最穩建置與派工流程

1. **建立 Run 與隔離信箱**：
   - `orca-ide orchestration run-create --objective "<目標>" --json </dev/null`
   - `orca-ide terminal create --worktree current --title "coordinator-mailbox" --json </dev/null`
   - `orca-ide orchestration run-use --id <runId> --from <mailbox_handle> --json </dev/null`（解綁主 session）
2. **為子 agent 開獨立分頁並手動啟動 CLI**：
   - `orca-ide terminal create --worktree current --title "<agentN: 角色 (模型)>" --json </dev/null`
   - `orca-ide terminal send --terminal <handle> --text "agy --dangerously-skip-permissions --model <id> --effort medium" --enter </dev/null`
3. **建立任務與派工**：
   - `orca-ide orchestration task-create --run <runId> --task-title "<標題>" --spec "<內容>" --json </dev/null`
   - `orca-ide orchestration dispatch --task <taskId> --to <handle> --run <runId> --return-preamble --json </dev/null`
   - 長文字將換行攤平成單一空格送出；若卡住以 `--interrupt </dev/null` 觸發。
