import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from common import LANGS, LEVELS, ask, defaults, download, example_button, footer, page_setup, quiz_markdown, render_quiz  # noqa: E402

page_setup(
    "08", "AI 閱讀理解測驗生成器", "AI READING QUIZ GENERATOR",
    "解決「看不懂文章、教材難度不合」的問題：可貼上老師的文本，或依主題生成分級短文；自動產生選擇題、是非題、答案解析，學生可在線上作答。",
    kind="creative",
)

defaults({"rd_mode": "貼上文本", "rd_text": "", "rd_topic": "", "rd_level": "基礎級 A2", "rd_len": 200,
          "rd_mc": 5, "rd_tf": 3, "rd_lang": LANGS[0], "rd_rewrite": False})
example_button({"rd_mode": "依主題生成", "rd_topic": "第一次搭捷運", "rd_level": "基礎級 A2", "rd_len": 200})

c1, c2 = st.columns([3, 2], gap="large")
with c1:
    mode = st.radio("文本來源", ["貼上文本", "依主題生成"], key="rd_mode", horizontal=True)
    if mode == "貼上文本":
        st.text_area("貼上文章", key="rd_text", height=220)
        st.checkbox("把文章改寫成所選等級的難度", key="rd_rewrite")
    else:
        st.text_input("主題", key="rd_topic", placeholder="例如：第一次搭捷運、台灣的夜市")
        st.slider("文章長度（字）", 80, 500, step=20, key="rd_len")
with c2:
    st.selectbox("TOCFL 等級", LEVELS, key="rd_level")
    st.slider("選擇題數", 0, 10, key="rd_mc")
    st.slider("是非題數", 0, 8, key="rd_tf")
    st.selectbox("解析語言", LANGS, key="rd_lang")

s = st.session_state
if s.rd_mode == "貼上文本":
    src = s.rd_text.strip()
    passage_rule = ("請把文章改寫成符合等級的版本放在 passage。" if s.rd_rewrite
                    else "passage 請原文照抄，不要修改。")
    task = f"文章：\n{src}\n{passage_rule}"
else:
    src = s.rd_topic.strip()
    task = f"請以「{src}」為主題寫一篇約 {s.rd_len} 字的短文，放在 passage。"

prompt = f"""任務：製作華語閱讀理解測驗。
{task}
等級：TOCFL {s.rd_level}；選擇題 {s.rd_mc} 題（四個選項）；是非題 {s.rd_tf} 題（options 固定為 ["對","錯"]）；解析語言：{s.rd_lang}。
題目要涵蓋：細節理解、推論、詞義猜測、主旨。選項不要加 A/B/C 字母，answer 必須和其中一個選項完全相同。
vocab 列出文章中 5–8 個重點生詞。
只輸出 JSON：
{{"title":"","passage":"","word_count":0,
"vocab":[{{"word":"","pinyin":"","meaning":"{s.rd_lang}"}}],
"questions":[{{"type":"選擇題 或 是非題","skill":"細節／推論／詞義／主旨","question":"","options":[],"answer":"","explanation":"{s.rd_lang}解析"}}],
"discussion":["兩個開放式討論問題"]}}"""

b1, b2, _ = st.columns([1, 1, 3])
if b1.button("✨ 生成測驗", type="primary"):
    if not src:
        st.warning("請先輸入文章或主題。")
    else:
        s.rd_result = ask(prompt, json_mode=True, temperature=0.6)
if b2.button("🔄 換一個版本") and src:
    s.rd_result = ask(prompt, json_mode=True, temperature=0.8, fresh=True)

d = s.get("rd_result")
if d and d.get("passage"):
    st.subheader(d.get("title", "閱讀"))
    st.markdown(f'<div class="note" style="font-size:19px;line-height:2">{d["passage"]}</div>', unsafe_allow_html=True)
    st.caption(f"約 {len(d['passage'])} 字｜{s.rd_level}")
    if d.get("vocab"):
        with st.expander("📌 重點生詞", expanded=False):
            st.dataframe(pd.DataFrame(d["vocab"]), hide_index=True)

    tq, tt = st.tabs(["🧑‍🎓 學生作答", "👩‍🏫 教師版（答案與解析）"])
    qs = d.get("questions", [])
    with tq:
        render_quiz(qs, "rd")
    with tt:
        for i, q in enumerate(qs, 1):
            st.markdown(f"**{i}. [{q.get('skill', '')}] {q.get('question', '')}**")
            st.markdown(f"答案：{q.get('answer', '')}　｜　{q.get('explanation', '')}")
        if d.get("discussion"):
            st.markdown("**討論問題**")
            for x in d["discussion"]:
                st.markdown(f"- {x}")

    vocab_md = "\n".join(f"- {v.get('word')} {v.get('pinyin')} {v.get('meaning')}" for v in d.get("vocab", []))
    student = f"# {d.get('title', '')}\n\n{d['passage']}\n\n## 生詞\n{vocab_md}\n\n## 題目\n{quiz_markdown(qs, False)}"
    teacher = student + "\n\n---\n# 答案與解析\n" + quiz_markdown(qs, True) + "\n## 討論問題\n" + "\n".join(f"- {x}" for x in d.get("discussion", []))
    c1, c2 = st.columns(2)
    with c1:
        download("⬇️ 學生版 (.md)", student, "閱讀測驗_學生版.md")
    with c2:
        download("⬇️ 教師版 (.md)", teacher, "閱讀測驗_教師版.md")

footer()
