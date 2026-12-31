# 模型路由（model routing）

工作交給哪個模型、何時換、怎麼換，都以這個檔案為準；其他制度檔只引用。專案 `CLAUDE.md` 有自己的模型表時，以專案為準。何時派工、派工要寫什麼見 [delegation-templates.md](../delegation-templates.md)，怎麼驗收見 [judgment-rubrics.md](../judgment-rubrics.md) 第 2 節。

**派工一律顯式指定模型**，工單流程的對話與子代理、一般 subagent 都適用：省略時會繼承 agent 定義或主對話的模型，主對話為 `opus` 時全部流量會落到 Opus。開發／寫測試帶開發欄模型（Claude 為 `sonnet`），一般 subagent 預設 `sonnet`。

| 情境 | 看哪一節 |
|---|---|
| 工單流程與路線 B（worktree 對話、審查、仲裁） | 工單流程的模型表 |
| 流程 C（全用子代理） | 工單流程的模型表、流程 C 的切換 |
| 主對話用 Agent tool 派一般 subagent | 一般 subagent |
| 額度不足或工具不能用 | 何時換、怎麼換 |
| 模型做不好，或工作變成重複套用 | 升降級 |

## 工單流程的模型表

| 順位 | 工具 | 開發欄（寫測試、開發、缺陷修正、扮演使用者） | 審查欄（審測試、審程式碼、仲裁、路線 B 主筆） | effort | 介面 |
|---|---|---|---|---|---|
| 1 | Claude | `sonnet` | `opus` | `medium` | 不指定 |
| 2 | Antigravity | `gemini-4-hydrogen` | `gemini-4-neon` | `medium` | terminal |
| 3 | Copilot | `claude-sonnet-5.5` | `claude-opus-5.5` | `medium` | terminal |

- 啟動對話時把工具、型號、effort、介面都帶上，參數名稱看啟動指令的 `--help`。型號與 effort 是兩個參數，不要併成一個型號名稱。
- Antigravity 只用 Gemini，不用它的 Claude（額度太少）。
- Antigravity、Copilot 用 terminal 模式，額度或權限的錯誤才看得到；chat 模式只會沒有回應。

## 何時換

- 前一順位額度不足或無法使用時，由主對話自行換下一個，不用問，事後回報換了什麼。
- 三個順位都不能用時，發 `PushNotification` 告知原因與最早的重置時間，等可用後繼續。
- Antigravity 的額度用 `agy` 查，子指令看 `agy --help`。
- Copilot 出現 `Access denied by policy settings` 時，用 `gh api copilot_internal/user --jq '{access_type_sku,cli_enabled}'` 查訂閱；`cli_enabled` 為 `false` 就跳過並告知使用者。

## 怎麼換

在同一個 worktree 開新對話接手，不另開 worktree。指令查法與注意事項見 [orca-cli-workers.md](orca-cli-workers.md)。

- 做到一半才換時，指令加上「前一個 agent 因額度中斷，先看未提交的修改與本分支比主分支多出的 commit，接續未完成的部分，不要重做」。
- terminal 模式的對話不能用 chat 的傳訊方式，後續指令要送到該 terminal 並按下 Enter。

## 審查子代理的型號

- **Claude**：worktree 對話派子代理時，`model` 填審查欄的型號。
- **Antigravity、Copilot**：不能替子代理指定型號時，由主對話以審查欄在同一個 worktree 另開對話來審。

## 流程 C 的切換

[workflow-v2.md](workflow-v2.md) 第 8 節的子代理，模型照「工單流程的模型表」，順位與「何時換」相同，換法分兩層：

1. **只換子代理**：主對話還能用時，改以 `agy -p` 或 `copilot -p` 當子代理，帶上型號與 effort，在該單的 worktree 執行，一樣以回報檔取結果。權限模式要能不停下來等確認，且只在該 worktree 內使用；參數看 `--help`。
2. **換主對話**：主對話的額度也用完時無法自行切換，由使用者在 Antigravity 或 Copilot 開新對話，讀 `progress.md` 與回報檔接續，不重做已完成的部分。

## 一般 subagent

- Agent tool 的 `model` 參數可選：`haiku`、`sonnet`、`opus`。
- **避免長 session 累積**：切換獨立任務或 context 過高時開新對話或執行壓縮，避免龐大 cache 反覆寫入與重讀。
- **effort 依實際工具支援指定**：若目前工具的派工參數支援 `effort` 就直接帶入；
  不支援時寫在 agent 定義檔（`~/.claude/agents/*.md` frontmatter），不要假裝有不存在的參數。

| 任務 | model |
|---|---|
| 機械性批次套用（模式已驗證過） | `haiku` |
| 一般搜尋、實作、重構、研究 | `sonnet` |
| 架構判斷、難題除錯、第二意見、審查安全相關變更 | `opus` |

## 升降級

適用一般 subagent。工單流程修兩輪仍失敗時先送仲裁，見 [workflow-v2.md](workflow-v2.md) 第 4 節。

### 何時升級（haiku→sonnet→opus）

命中任一條就升級，沒命中就不升：
- [ ] 同一個錯誤訊息在兩次不同的修法後仍出現。
- [ ] 你發現自己在「猜」API 或行為，而不是從文件/程式碼確認。
- [ ] 任務需要跨 3 個以上模組的因果推理（改 A 會影響 B 再影響 C）。
- [ ] 涉及安全、金流、資料刪除、對外發布的判斷。
- [ ] 你寫出的答案自己讀起來都覺得「好像哪裡不對但說不上來」。

**正例**：haiku 批次改 20 個檔案的 using 陳述式，第 3 個檔案改壞了 build → 換 sonnet 重派剩下的。
**反例（不該升級）**：sonnet 跑測試遇到一次網路 timeout → 這是環境問題不是能力問題，重跑一次即可，升級 opus 不會讓網路變好。

### 怎麼升降

- `haiku` 做錯 **1 次** → 直接換 `sonnet` 重派，不要修 prompt 再給 haiku 一次機會。
- `sonnet` 在**同一個子任務**連錯 **2 次** → 帶「完整失敗軌跡」（做了什麼、錯誤訊息原文、
  已排除的原因）升級 `opus`。不帶軌跡的升級等於重來，浪費。
- `opus` 解出來的做法若是**可重複的模式**（例如同一種修法要套 20 個檔案）→
  把模式寫成明確步驟，降回 `haiku`/`sonnet` 批次套用。
- **同一件事最多重試兩輪**（含升級）。還是不行 → 停下來，把失敗軌跡整理給使用者，
  附上你建議的下一步。連續失敗後繼續嘗試是最貴的浪費。
- 每次失敗記入該專案的 `.issues/`（格式見 maintenance-protocol.md），重派前先讀。
