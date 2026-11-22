# Orca 派工 CLI worker（agy / claude / copilot）

適用情境：在 Orca（`/orchestration`、`orca-cli`、`orca-ide`）啟動、管理或派工 CLI worker（`antigravity`/`agy`、`claude`、`copilot` 等）。
啟動參數須依工具帶權限旗標，避免自動化執行卡在互動確認：
- `copilot`：`--yolo`
- `claude`：`--dangerously-skip-permissions`
- `agy`：`--dangerously-skip-permissions`

## 關鍵環境踩雷（WSL / `orca-ide`，必讀）

1. **所有 `orca-ide` 指令結尾一律加 `</dev/null`**（Python 呼叫時設 `stdin=subprocess.DEVNULL`）：
   - 在 WSL 執行 `orca-ide`（包含 `skills get`、`status`、`terminal`、`orchestration`）若未關閉 stdin，會無限期掛住（hang）。
   - **派工 spec / prompt 中也必須明確要求子 agent**：執行任何 `orca-ide` 指令（含 `worker_done`、`ask`、`send`）時結尾務必加上 `</dev/null`，否則子 agent 的 `worker_done` 會卡在背景 `running`，主協調者永遠收不到回報。
2. **`--spec-file` 不吃 WSL 絕對路徑**：
   - `orca-ide` 為 Windows 側執行檔，傳 `/tmp/...` 會回 `ENOENT`。
   - 改用 `--spec "$(cat /tmp/...)"`，或將 spec 放在目前工作目錄下的相對路徑（如 `.scratch/...`）。
3. **`worker-start` 與 `terminal create --command` 的限制**：
   - `worker-start --agent antigravity` 或 `--agent claude` 在 WSL 實測常於 `agent_readiness` 階段逾時失敗（並留下 residual terminal，須用 `worker-release --dispatch <id>` 清理）。
   - `terminal create --command "..."` 在 zsh 初始化時序下可能執行後直接退回 shell prompt（`❯`），不會停留在 CLI。
   - **最穩解法**：先 `terminal create` 開純終端分頁，再用 `terminal send --enter </dev/null` 手動啟動 CLI。

## 實測最穩建置與派工流程（含常駐多 agent 團隊）

1. **建立 Run**：
   `orca-ide orchestration run-create --objective "<目標>" --json </dev/null`
2. **開獨立分頁（清楚標題）**：
   `orca-ide terminal create --worktree current --title "<agentN: 角色 (模型)>" --json </dev/null`
3. **手動啟動 CLI（先用 `agy models` 查實際 model id）**：
   - `agy`：`orca-ide terminal send --terminal <handle> --text "agy --dangerously-skip-permissions --model <id> --effort medium" --enter </dev/null`
     - 若新開 `agy` 畫面顯示未登入（`You are currently not signed in.`），無 `agy login` 子指令，須請使用者在 Orca App 該分頁手動登入。
   - `claude`：`orca-ide terminal send --terminal <handle> --text "claude --dangerously-skip-permissions --model sonnet --effort medium" --enter </dev/null`
   - `copilot`：`orca-ide terminal send --terminal <handle> --text "copilot --yolo" --enter </dev/null`
     - 切換模型必須用方向鍵導航，**不可靠打字篩選**（打字只會開底部 Search 框，不會移動 `❯` 游標）：送 `"/model"` + Enter 後，用 `$'\x1b[B'` 逐行下移並以 `terminal read` 確認 `❯` 位置再送 Enter。
4. **確認 CLI 就緒**：
   `orca-ide terminal read --terminal <handle> --screen --limit 20 </dev/null`，確認畫面已出現輸入框（`>`）。
5. **建立任務並取得 preamble 派工（通用 fallback）**：
   - `orca-ide orchestration task-create --run <runId> --task-title "<標題>" --spec "<內容>" --json </dev/null`
   - `orca-ide orchestration dispatch --task <taskId> --to <handle> --run <runId> --return-preamble --json </dev/null`（不加 `--inject`，因 `agy` 固定回 `no_agent_detected`）
   - 若為常駐待命團隊，spec 中須註明：**完成初始化確認後回報 `worker_done`（指令結尾加 `</dev/null`），保持分頁開啟待命，不可自行關閉**。
6. **送出長文字 / preamble 的防卡對策（`agy` 必看）**：
   - `agy` 輸入框遇到含換行（`\n`）的長文字只會顯示多行預覽，按 Enter 只會換行不會送出。
   - 送出前先將換行與多餘空白攤平成單一空格（`re.sub(r'\s+', ' ', preamble).strip()`），再以 `terminal send --text <單行> --enter </dev/null` 送出。
   - 若送出後 `terminal read --screen` 仍顯示 `idle` 且內容停在輸入框（長字串約 3500–5000 字元偶爾發生），補送一次 `orca-ide terminal send --terminal <handle> --interrupt </dev/null` 即可觸發送出。
   - `agy` 的 `prompt.observation` 固定為 `unsupported`，務必用 `terminal read --screen` 確認已進入 `working` 或已完成，不可只看 `terminal send` 回傳值。
7. **等待與收尾**：
   - 啟動與派工完成後結束回合，由 Orca 喚醒；不要寫輪詢腳本（會把信吃掉）。
   - 收到 `worker_done` 後，`dispatch --return-preamble` 建立的是 unsupervised worker，`worker-retain` 僅作記錄用，終端分頁須自行保留不關閉（`terminal close` 不保證殺掉底層 process）。

## 舊版限制備忘（Orca CLI 1.4.205 實測，參考用）
- `worker-start --model` 曾對 `copilot` 默默不生效、對 `antigravity` 回 `Agent antigravity does not support launch-time model selection`；1.4.267 起 `worker-start` 已支援 `--model`，但 `agent_readiness` 仍易逾時，建議一律採上方 `terminal create` + `terminal send` 流程。
