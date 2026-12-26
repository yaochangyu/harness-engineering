# 前處理標準化（pdf-inspector / markitdown）

## 觸發條件
- 任何文件型輸入要進入 AI 分析前：PDF / Word / PowerPoint / Excel / 圖片 / HTML / 壓縮包等。

## 格式分流規則
1. **PDF 檔案**：優先使用 **pdf-inspector**（`pdf2md` CLI 或 Python `pdf_inspector`）轉換為 Markdown。
   - 先確認環境是否已安裝 `pdf2md` 或 Python `pdf_inspector`；若缺少，先問使用者是否安裝，同意後擇一執行 `uv pip install pdf-inspector`（虛擬環境依 `rules/python.md`）或 `cargo install pdf-inspector`，安裝後沿用，不要每次重新分析安裝步驟。
   - 先檢查 `pdf_type`（`text_based` / `scanned` / `image_based` / `mixed`）：純文字型直接轉 Markdown（長文件可加 `--compact` 省 Token、`--pages` 保留分頁）；若判定為 `scanned`、`image_based` 或字型編碼損壞，停止把空字／亂碼送進 AI，並回報需走 OCR（`pdf-inspector` 選擇性 OCR 或其他 OCR/VLM 工具）。
   - 若環境無法安裝或執行 `pdf-inspector`，明確回報原因後，可降級改用 `markitdown`。
2. **非 PDF 文件（Word / PowerPoint / Excel / 圖片 / HTML / 壓縮包等）**：使用 **markitdown** 轉為 Markdown。
   - 先確認環境是否已安裝 `markitdown`；若缺少，先問使用者是否安裝，同意後執行 `uv pip install 'markitdown[all]'`（虛擬環境依 `rules/python.md`），安裝後沿用。
3. **失敗處理**：轉換失敗時中止流程並回報，不可直接把未轉換的原始檔送進 AI。
4. **保留軌跡**：轉出的 Markdown 視為標準輸入，原始檔與轉換結果都應保留，方便追查與重跑。

## 來源
- pdf-inspector 官方 repo：<https://github.com/firecrawl/pdf-inspector>
- markitdown 官方 repo：<https://github.com/microsoft/markitdown>
