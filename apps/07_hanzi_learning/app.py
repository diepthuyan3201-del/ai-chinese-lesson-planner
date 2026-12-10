import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import streamlit as st  # noqa: E402

from common import LANGS, LEVELS, ask, defaults, html_widget, js_str, download, example_button, footer, page_setup, quiz_markdown, render_quiz  # noqa: E402

page_setup(
    "07", "AI 漢字學習助手", "AI HANZI LEARNING ASSISTANT",
    "解決「漢字難記難寫」的問題：拆解部件與部首、說明造字原理、附漢越音幫助越南學習者聯想，並提供筆順動畫、描寫練習與辨字測驗。",
    kind="creative",
)

defaults({"hz_chars": "", "hz_level": "基礎級 A2", "hz_lang": LANGS[0]})
example_button({"hz_chars": "明休想"})

c1, c2, c3 = st.columns([2, 1, 1], gap="large")
c1.text_input("輸入漢字（一次最多 6 個）", key="hz_chars", placeholder="例如：明休想")
c2.selectbox("TOCFL 等級", LEVELS, key="hz_level")
c3.selectbox("說明語言", LANGS, key="hz_lang")

s = st.session_state
chars = "".join(dict.fromkeys(re.findall(r"[一-鿿]", s.hz_chars)))[:6]

prompt = f"""任務：為華語學習者分析漢字：{"、".join(chars)}
等級：TOCFL {s.hz_level}；說明語言：{s.hz_lang}。
要求：
- 使用繁體字。部件拆解要正確，造字法依《說文》傳統六書（象形、指事、會意、形聲），不確定時寫「說法不一」。
- hanviet 是漢越音（Âm Hán Việt），用越南文拼寫，例如「明」= minh；沒有就留空。
- mnemonic 是幫助記憶的小故事，要和字形部件有關。
- similar 是外形容易混淆的字。
- 另外設計 5 題辨字測驗（看意思選字、部件組字、選出正確的字填空），options 為選項文字（不要加 A/B/C），answer 必須與其中一個選項完全相同。
只輸出 JSON：
{{"chars":[{{"char":"","pinyin":"","zhuyin":"","hanviet":"","radical":"部首","strokes":0,
"components":["部件"],"structure":"左右／上下／包圍／獨體…","formation":"六書類別",
"formation_note":"用{s.hz_lang}說明造字原理","meaning":"{s.hz_lang}意思",
"mnemonic":"{s.hz_lang}記憶故事","words":[{{"word":"","pinyin":"","meaning":""}}],
"sentence":"例句（附拼音）","similar":[{{"char":"","note":"差別"}}]}}],
"quiz":[{{"question":"","options":["","","",""],"answer":"","explanation":""}}]}}"""

b1, b2, _ = st.columns([1, 1, 3])
if b1.button("✨ 分析漢字", type="primary"):
    if not chars:
        st.warning("請輸入至少一個漢字。")
    else:
        s.hz_result = ask(prompt, json_mode=True, temperature=0.4)
if b2.button("🔄 換一個版本") and chars:
    s.hz_result = ask(prompt, json_mode=True, temperature=0.6, fresh=True)


def writer(ch, idx):
    """Hanzi Writer：筆順動畫與描寫練習。"""
    ch = (re.findall(r"[\u4e00-\u9fff]", str(ch)) or ["字"])[0]
    html_widget(f"""
<div style="font-family:sans-serif">
  <div id="w{idx}" style="border:1px solid #dbe3f0;border-radius:12px;width:180px;height:180px;background:
   linear-gradient(#eef2f7,#eef2f7) center/1px 100% no-repeat,linear-gradient(#eef2f7,#eef2f7) center/100% 1px no-repeat"></div>
  <div style="margin-top:6px;display:flex;gap:6px">
    <button id="a{idx}" style="padding:4px 10px;border-radius:8px;border:1px solid #cbd5e1;background:#fff;cursor:pointer">▶ 筆順</button>
    <button id="q{idx}" style="padding:4px 10px;border-radius:8px;border:1px solid #cbd5e1;background:#fff;cursor:pointer">✍️ 描寫</button>
  </div>
  <div id="m{idx}" style="font-size:12px;color:#64748b;margin-top:4px"></div>
</div>
<script src="https://cdn.jsdelivr.net/npm/hanzi-writer@3.7/dist/hanzi-writer.min.js"></script>
<script>
  const msg=document.getElementById("m{idx}");
  const w=HanziWriter.create("w{idx}",{js_str(ch)},{{width:180,height:180,padding:8,showOutline:true,
    strokeAnimationSpeed:1,delayBetweenStrokes:250,strokeColor:"#1d4ed8",
    onLoadCharDataError:()=>{{msg.textContent="這個字暫無筆順資料";}}}});
  document.getElementById("a{idx}").onclick=()=>{{msg.textContent="";w.animateCharacter();}};
  document.getElementById("q{idx}").onclick=()=>{{msg.textContent="請用滑鼠或手指依筆順描寫";
    w.quiz({{onComplete:(d)=>{{msg.textContent="完成！錯誤筆畫："+d.totalMistakes;}}}});}};
</script>""", height=250)


d = s.get("hz_result")
if d and d.get("chars"):
    md = []
    for i, c in enumerate(d["chars"]):
        with st.container(border=True):
            left, mid, right = st.columns([1.2, 2.2, 2])
            with left:
                writer(c.get("char", ""), i)
            with mid:
                st.markdown(f'<div class="big-hanzi">{c.get("char", "")}</div>', unsafe_allow_html=True)
                hv = f"｜漢越音：**{c['hanviet']}**" if c.get("hanviet") else ""
                st.markdown(f"**{c.get('pinyin', '')}**　{c.get('zhuyin', '')}{hv}")
                st.markdown(f"**意思：** {c.get('meaning', '')}")
                parts = " + ".join(c.get("components", []))
                st.markdown(
                    f'<span class="pill">部首：{c.get("radical", "")}</span><span class="pill">{c.get("strokes", "")} 畫</span>'
                    f'<span class="pill">{c.get("structure", "")}</span><span class="pill">{c.get("formation", "")}</span>',
                    unsafe_allow_html=True)
                st.markdown(f"**拆解：** {c.get('char', '')} = {parts}")
                st.caption(c.get("formation_note", ""))
                st.info(f"🧠 記憶故事：{c.get('mnemonic', '')}")
            with right:
                st.markdown("**常用詞**")
                for w in c.get("words", []):
                    st.markdown(f"- **{w.get('word', '')}** {w.get('pinyin', '')}　{w.get('meaning', '')}")
                st.markdown(f"**例句：** {c.get('sentence', '')}")
                if c.get("similar"):
                    st.markdown("**易混淆字**")
                    for sm in c["similar"]:
                        st.markdown(f"- {sm.get('char', '')}：{sm.get('note', '')}")
        md.append(f"## {c.get('char')}　{c.get('pinyin')}｜{c.get('hanviet', '')}\n- 意思：{c.get('meaning')}\n"
                  f"- 部首：{c.get('radical')}｜拆解：{parts}｜{c.get('formation')}\n- 記憶：{c.get('mnemonic')}\n"
                  + "".join(f"- {w.get('word')} {w.get('pinyin')} {w.get('meaning')}\n" for w in c.get("words", [])))

    if d.get("quiz"):
        st.subheader("📝 辨字測驗")
        render_quiz(d["quiz"], "hz")
        md.append("\n## 辨字測驗\n" + quiz_markdown(d["quiz"]))
    download("⬇️ 下載漢字學習單 (.md)", "\n".join(md), "漢字學習單.md")

footer()
