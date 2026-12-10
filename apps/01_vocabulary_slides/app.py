import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import streamlit as st  # noqa: E402

from common import LANGS, LEVELS, ask, defaults, download, example_button, footer, page_setup, split_marker  # noqa: E402

page_setup(
    "01", "生詞簡報提示詞生成器", "VOCABULARY SLIDE PROMPT GENERATOR",
    "輸入主題、生詞或課文，AI 依 TOCFL 等級整理生詞表，並產生可直接貼到簡報 AI（Gamma、Canva、Copilot、Gemini）的完整提示詞。",
)

defaults({
    "v_mode": "課文／文本", "v_topic": "", "v_words": "", "v_text": "",
    "v_level": "基礎級 A2", "v_num": 8, "v_lang": LANGS[0], "v_style": "清爽簡約（成人）",
    "v_parts": ["拼音", "詞性", "翻譯", "例句", "圖片建議", "練習活動"],
})
example_button({
    "v_mode": "課文／文本",
    "v_text": "週末我和朋友去夜市。夜市裡人很多，也很熱鬧。我們先吃了臭豆腐，然後買了一杯珍珠奶茶。"
              "朋友說夜市的東西又便宜又好吃，下次還想再來。",
    "v_level": "基礎級 A2", "v_num": 8,
})

c1, c2 = st.columns([3, 2], gap="large")
with c1:
    mode = st.radio("輸入方式", ["主題", "生詞清單", "課文／文本"], key="v_mode", horizontal=True)
    if mode == "主題":
        st.text_input("主題", key="v_topic", placeholder="例如：在餐廳點餐、交通工具、家庭成員")
    elif mode == "生詞清單":
        st.text_area("生詞（用頓號、逗號或換行分隔）", key="v_words", height=160, placeholder="蘋果、香蕉、橘子")
    else:
        st.text_area("貼上課文或老師提供的文本", key="v_text", height=200)
with c2:
    st.selectbox("TOCFL 等級", LEVELS, key="v_level")
    st.slider("生詞數量", 4, 20, key="v_num")
    st.selectbox("說明語言", LANGS, key="v_lang")
    st.selectbox("簡報風格", ["活潑卡通（兒童）", "清爽簡約（成人）", "商務專業"], key="v_style")
    st.multiselect("每個生詞包含", ["拼音", "詞性", "翻譯", "例句", "圖片建議", "搭配詞", "練習活動"], key="v_parts")

s = st.session_state
source = {"主題": s.v_topic, "生詞清單": s.v_words, "課文／文本": s.v_text}[s.v_mode].strip()

prompt = f"""任務：為華語課準備「生詞教學簡報」。
輸入方式：{s.v_mode}
內容：
{source}

條件：TOCFL {s.v_level}；生詞數量 {s.v_num} 個；說明語言 {s.v_lang}；簡報風格 {s.v_style}；
每個生詞需包含：{"、".join(s.v_parts)}。
若輸入是課文，請從課文中挑出最值得教的 {s.v_num} 個生詞（符合或略高於該等級）；若是主題，請自行選詞；若是生詞清單，使用老師給的詞。

請依序輸出（Markdown）：
## 生詞表
一個表格，欄位：生詞｜拼音｜詞性｜{s.v_lang}意思｜例句（附拼音）｜圖片建議
## 教學建議
3–5 點具體的課堂教學建議（呈現順序、易混淆處、提問方式）。
=====PROMPT=====
接著寫一段「給簡報 AI 的完整提示詞」（用繁體中文），要能直接貼到 Gamma / Canva / Copilot 生成簡報。
提示詞必須：說明受眾與等級、整體風格與配色、逐頁結構（封面、學習目標、每個生詞一頁、練習頁、複習遊戲、總結），
並把每個生詞的完整內容（字、拼音、詞性、意思、例句、圖片描述）寫進去，避免簡報 AI 自行亂編。
「=====PROMPT=====」這一行必須原樣出現。"""

b1, b2, _ = st.columns([1, 1, 3])
if b1.button("✨ 生成", type="primary"):
    if not source:
        st.warning("請先輸入內容。")
    else:
        s.v_result = ask(prompt)
if b2.button("🔄 換一個版本") and source:
    s.v_result = ask(prompt, fresh=True)

if s.get("v_result"):
    table, slide_prompt = split_marker(s.v_result)
    t1, t2 = st.tabs(["📋 生詞表與教學建議", "🧾 簡報提示詞（可複製）"])
    with t1:
        st.markdown(table)
        download("⬇️ 下載生詞表 (.md)", table, "生詞表.md")
    with t2:
        st.markdown('<div class="note">按程式碼框右上角的圖示即可複製，貼到 Gamma、Canva Magic Design 或 Copilot 生成簡報。</div>',
                    unsafe_allow_html=True)
        st.code(slide_prompt or s.v_result, language="markdown")
        download("⬇️ 下載提示詞 (.txt)", slide_prompt or s.v_result, "生詞簡報提示詞.txt", "text/plain")

footer()
