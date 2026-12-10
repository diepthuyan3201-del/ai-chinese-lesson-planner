import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import streamlit as st  # noqa: E402

from common import LANGS, LEVELS, ask, defaults, download, example_button, footer, generate_image, page_setup  # noqa: E402

page_setup(
    "03", "生詞示意圖／影片生成器", "VOCABULARY VISUAL GENERATOR",
    "分析每個生詞適合用圖片、影片還是情境例句來教，並產生圖像與影片提示詞；也可以直接用 Gemini 產生示意圖。",
)

defaults({"vi_words": "", "vi_sentence": "", "vi_level": "入門級 A1", "vi_lang": LANGS[0],
          "vi_style": "扁平插畫 Flat illustration", "vi_ratio": "1:1 正方形"})
example_button({"vi_words": "下雨、排隊、開心、便宜", "vi_sentence": "外面下雨了，我們在門口排隊。",
                "vi_level": "入門級 A1"})

c1, c2 = st.columns([3, 2], gap="large")
with c1:
    st.text_area("生詞（用頓號、逗號或換行分隔）", key="vi_words", height=110, placeholder="下雨、排隊、開心")
    st.text_input("例句或情境（選填）", key="vi_sentence")
with c2:
    st.selectbox("TOCFL 等級", LEVELS, key="vi_level")
    st.selectbox("說明語言", LANGS, key="vi_lang")
    st.selectbox("圖像風格", ["扁平插畫 Flat illustration", "可愛卡通 Cute cartoon", "寫實照片 Realistic photo",
                           "手繪線稿 Line drawing", "3D 黏土風 3D clay"], key="vi_style")
    st.selectbox("比例", ["1:1 正方形", "16:9 橫式（簡報）", "9:16 直式（手機）"], key="vi_ratio")

s = st.session_state
prompt = f"""任務：為華語生詞設計示意圖與影片。
生詞：{s.vi_words}
情境例句：{s.vi_sentence or "（無）"}
學習者等級：TOCFL {s.vi_level}；說明語言：{s.vi_lang}；圖像風格：{s.vi_style}；比例：{s.vi_ratio}。

請判斷每個生詞是「具體」還是「抽象」，並決定最適合的呈現方式：圖片、短影片、圖片＋影片，或「建議用情境例句」（抽象詞不適合硬畫）。
圖像與影片提示詞請用英文（圖像 AI 對英文最準確），畫面中不要出現任何文字，人物表情動作要清楚，適合語言教學。
另附中文版提示詞方便老師修改。

只輸出 JSON：
{{"items":[{{"word":"","pinyin":"","meaning":"{s.vi_lang}意思","type":"具體 或 抽象",
"best":"圖片 / 短影片 / 圖片＋影片 / 建議用情境例句","reason":"一句話說明",
"image_prompt_en":"","image_prompt_zh":"","video_prompt_en":"5–8 秒的分鏡描述，若不適合影片則留空",
"teaching_tip":"課堂上怎麼用這張圖或影片"}}]}}"""

b1, b2, _ = st.columns([1, 1, 3])
if b1.button("✨ 生成", type="primary"):
    if not s.vi_words.strip():
        st.warning("請先輸入生詞。")
    else:
        s.vi_result = ask(prompt, json_mode=True)
        s.vi_images = {}
if b2.button("🔄 換一個版本") and s.vi_words.strip():
    s.vi_result = ask(prompt, json_mode=True, fresh=True)
    s.vi_images = {}

items = (s.get("vi_result") or {}).get("items", [])
if items:
    s.setdefault("vi_images", {})
    md = []
    for i, it in enumerate(items):
        with st.container(border=True):
            a, b = st.columns([1, 3])
            with a:
                st.markdown(f'<div class="big-hanzi">{it.get("word", "")}</div>', unsafe_allow_html=True)
                st.markdown(f"**{it.get('pinyin', '')}**  \n{it.get('meaning', '')}")
                st.markdown(f'<span class="pill">{it.get("type", "")}</span><span class="pill">{it.get("best", "")}</span>',
                            unsafe_allow_html=True)
            with b:
                st.caption(it.get("reason", ""))
                st.markdown("**🖼️ 圖像提示詞（英文）**")
                st.code(it.get("image_prompt_en", ""), language=None)
                with st.expander("中文版提示詞"):
                    st.write(it.get("image_prompt_zh", ""))
                if it.get("video_prompt_en"):
                    st.markdown("**🎬 影片提示詞**")
                    st.code(it["video_prompt_en"], language=None)
                st.markdown(f"**👩‍🏫 教學建議：** {it.get('teaching_tip', '')}")
                if st.button("🎨 用 AI 產生這張圖", key=f"img_{i}"):
                    with st.spinner("繪圖中…"):
                        img, err = generate_image(f"{it.get('image_prompt_en', '')} Aspect ratio {s.vi_ratio.split()[0]}. No text.")
                    if img:
                        s.vi_images[i] = img
                    else:
                        st.warning("這個 API Key 目前無法產生圖片（免費方案可能不含圖像模型）。請複製上面的提示詞，貼到 Gemini、Canva 或其他繪圖工具。")
                        with st.expander("錯誤細節"):
                            st.code(err or "")
                if i in s.vi_images:
                    st.image(s.vi_images[i], width=320)
                    st.download_button("⬇️ 下載圖片", s.vi_images[i], f"{it.get('word', 'image')}.png", "image/png", key=f"dl_{i}")
        md.append(f"## {it.get('word')}（{it.get('pinyin')}）\n- 意思：{it.get('meaning')}\n- 類型：{it.get('type')}｜建議：{it.get('best')}\n"
                  f"- 圖像提示詞：{it.get('image_prompt_en')}\n- 影片提示詞：{it.get('video_prompt_en') or '—'}\n- 教學建議：{it.get('teaching_tip')}\n")
    download("⬇️ 下載全部提示詞 (.md)", "\n".join(md), "生詞示意圖提示詞.md")

footer()
