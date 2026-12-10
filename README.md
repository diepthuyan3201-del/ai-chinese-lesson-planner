# AI 華語教學備課助手｜AI Chinese Lesson Planner

一個整合八個華語教學備課工具的平台，協助教師快速製作生詞與語法簡報、圖像提示詞、教材比對、溝通活動學習單與閱讀測驗。

## 工具列表

| 編號 | 工具 | 類別 | 連結 |
| --- | --- | --- | --- |
| 01 | 生詞簡報提示詞生成器 | 基礎 | [開啟](https://hy-vocab.streamlit.app/) |
| 02 | 語法點簡報提示詞生成器 | 基礎 | [開啟](https://hy-grammar.streamlit.app/) |
| 03 | 生詞示意圖／影片生成器 | 基礎 | [開啟](https://hy-visual.streamlit.app/) |
| 04 | 教材比對資料庫 | 基礎 | [開啟](https://hy-database.streamlit.app/) |
| 05 | Information Gap 工作單生成器 | 基礎 | [開啟](https://hy-infogap.streamlit.app/) |
| 06 | AI 華語口說陪練 | 創意 | [開啟](https://hy-speaking.streamlit.app/) |
| 07 | AI 漢字學習助手 | 創意 | [開啟](https://hy-hanzi.streamlit.app/) |
| 08 | AI 閱讀理解測驗生成器 | 創意 | [開啟](https://hy-reading.streamlit.app/) |

## 使用方式

1. 開啟首頁，依類別或關鍵字找到工具。
2. 點選「查看輸入與輸出範例」了解用法。
3. 點選「開啟工具 →」，輸入資料、選擇 TOCFL 等級後生成內容。
4. 複製或下載結果，使用前請教師再次確認內容。

## 專案結構

```
ai-chinese-lesson-planner/
├── index.html              首頁（GitHub Pages）
├── requirements.txt        八個工具共用的套件
├── .streamlit/config.toml  統一的介面配色
└── apps/
    ├── common.py           共用版面、Gemini 呼叫、測驗元件
    ├── 01_vocabulary_slides/app.py
    ├── 02_grammar_slides/app.py
    ├── 03_visual_generator/app.py
    ├── 04_material_database/app.py   （data/ 可放官方詞表）
    ├── 05_information_gap/app.py
    ├── 06_speaking_practice/app.py
    ├── 07_hanzi_learning/app.py
    └── 08_reading_quiz/app.py
```

## 技術

- 首頁：HTML／CSS／JavaScript，部署於 GitHub Pages
- 工具：Python + Streamlit + Google Gemini API，部署於 Streamlit Community Cloud
- API Key 存放於 Streamlit Secrets（`GEMINI_API_KEY`），不放入公開程式碼
- 漢字筆順：Hanzi Writer；朗讀：瀏覽器語音合成（zh-TW）

## 本機執行

```bash
pip install -r requirements.txt
mkdir -p .streamlit && echo 'GEMINI_API_KEY = "你的金鑰"' > .streamlit/secrets.toml
streamlit run apps/01_vocabulary_slides/app.py
```

## 參考資源

- 國家教育研究院 華語文語料庫與標準：https://coct.naer.edu.tw/
- 華語文能力測驗 TOCFL：https://tocfl.edu.tw/
