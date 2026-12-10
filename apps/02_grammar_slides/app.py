import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import streamlit as st  # noqa: E402

from common import LANGS, LEVELS, ask, defaults, download, example_button, footer, page_setup, split_marker  # noqa: E402

page_setup(
    "02", "語法點簡報提示詞生成器", "GRAMMAR SLIDE PROMPT GENERATOR",
    "輸入語法點，AI 依 PPP 教學法整理結構公式、正誤例句、常見偏誤與練習題，並產生語法簡報的完整提示詞。",
)

defaults({
    "g_point": "", "g_text": "", "g_level": "進階級 B1", "g_num": 6, "g_lang": LANGS[0],
    "g_style": "清爽簡約（成人）", "g_parts": ["結構公式", "例句", "常見偏誤", "練習題", "情境活動"],
})
example_button({
    "g_point": "把字句（S + 把 + O + V + 了/到/在…）",
    "g_text": "我把作業寫完了。請你把書放在桌子上。",
    "g_level": "進階級 B1", "g_num": 6,
})

c1, c2 = st.columns([3, 2], gap="large")
with c1:
    st.text_input("語法點", key="g_point", placeholder="例如：把字句、因為……所以……、V 了 + 時段")
    st.text_area("課文例句或文本（選填，AI 會從中取例）", key="g_text", height=140)
with c2:
    st.selectbox("TOCFL 等級", LEVELS, key="g_level")
    st.slider("例句數量", 3, 12, key="g_num")
    st.selectbox("說明語言", LANGS, key="g_lang")
    st.selectbox("簡報風格", ["活潑卡通（兒童）", "清爽簡約（成人）", "商務專業"], key="g_style")
    st.multiselect("包含內容", ["結構公式", "例句", "常見偏誤", "練習題", "情境活動", "與相近句型比較"], key="g_parts")

s = st.session_state
prompt = f"""任務：為華語課準備「語法點教學簡報」。
語法點：{s.g_point}
課文參考：{s.g_text or "（無）"}
條件：TOCFL {s.g_level}；例句 {s.g_num} 句；說明語言 {s.g_lang}；簡報風格 {s.g_style}；包含：{"、".join(s.g_parts)}。

請依序輸出（Markdown）：
## 語法點說明
- 結構公式（用「S + … + V」這類公式，並標出必要成分）
- 語意與使用情境（何時用、為什麼用）
## 例句
{s.g_num} 句，由易到難，每句附拼音與{s.g_lang}翻譯；例句詞彙不超過該等級。
## 常見偏誤
4 組「❌ 錯誤句 → ✅ 正確句」，說明錯在哪裡，特別說明以{s.g_lang}為母語的學習者容易犯的錯。
## 練習題
5 題（重組句子、改寫、填空混合），最後附答案。
## 教學步驟（PPP）
Presentation / Practice / Production 各一段具體做法與一個課堂活動。
=====PROMPT=====
接著寫一段「給簡報 AI 的完整提示詞」（繁體中文），可直接貼到 Gamma / Canva / Copilot。
需包含：受眾與等級、風格配色、逐頁結構（封面、情境導入、公式頁、例句頁、偏誤對照頁、練習頁、活動頁、總結），
並把上面所有公式、例句、偏誤與練習的完整內容寫進提示詞，避免簡報 AI 自行亂編。
「=====PROMPT=====」這一行必須原樣出現。"""

b1, b2, _ = st.columns([1, 1, 3])
if b1.button("✨ 生成", type="primary"):
    if not s.g_point.strip():
        st.warning("請先輸入語法點。")
    else:
        s.g_result = ask(prompt)
if b2.button("🔄 換一個版本") and s.g_point.strip():
    s.g_result = ask(prompt, fresh=True)

if s.get("g_result"):
    body, slide_prompt = split_marker(s.g_result)
    t1, t2 = st.tabs(["📖 語法教學內容", "🧾 簡報提示詞（可複製）"])
    with t1:
        st.markdown(body)
        download("⬇️ 下載教學內容 (.md)", body, "語法點教學.md")
    with t2:
        st.code(slide_prompt or s.g_result, language="markdown")
        download("⬇️ 下載提示詞 (.txt)", slide_prompt or s.g_result, "語法簡報提示詞.txt", "text/plain")

footer()
