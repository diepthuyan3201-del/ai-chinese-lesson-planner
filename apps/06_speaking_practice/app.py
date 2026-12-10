import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import streamlit as st  # noqa: E402

from common import LANGS, LEVELS, ask, ask_with_media, defaults, download, footer, html_widget, js_str, page_setup  # noqa: E402

page_setup(
    "06", "AI 華語口說陪練", "AI SPEAKING PRACTICE",
    "解決學習者「不敢開口、沒人練習」的問題：選擇生活情境，AI 扮演店員、同學或房東用中文和你對話。每次回答都會立刻得到修正、更自然的說法與示範句，也可以直接錄音回答。",
    kind="creative",
)

SCENARIOS = {
    "在餐廳點餐": "你是台灣小吃店的店員，學習者是客人。",
    "在便利商店買東西": "你是便利商店店員，學習者要買東西、問價錢、結帳。",
    "自我介紹（新同學）": "你是學習者的新同學，想認識對方。",
    "問路／搭捷運": "你是路人，學習者要問怎麼去某個地方。",
    "看醫生": "你是診所醫生，學習者身體不舒服。",
    "租房子": "你是房東，學習者想租房子。",
    "打工面試": "你是飲料店店長，正在面試學習者。",
}
defaults({"sp_scene": "在餐廳點餐", "sp_custom": "", "sp_level": "基礎級 A2", "sp_lang": LANGS[0], "sp_hist": []})
s = st.session_state

with st.sidebar:
    st.markdown("### 對話設定")
    st.selectbox("情境", list(SCENARIOS) + ["自訂情境"], key="sp_scene")
    if s.sp_scene == "自訂情境":
        st.text_input("描述情境與 AI 的角色", key="sp_custom")
    st.selectbox("TOCFL 等級", LEVELS, key="sp_level")
    st.selectbox("回饋語言", LANGS, key="sp_lang")
    if st.button("🔁 重新開始對話"):
        s.sp_hist = []
        s.pop("sp_report", None)
        st.rerun()

role = s.sp_custom if s.sp_scene == "自訂情境" else SCENARIOS[s.sp_scene]
SYSTEM = f"""你在進行華語口說陪練。情境：{s.sp_scene}。角色：{role}
學習者等級：TOCFL {s.sp_level}。你說的話要短（1–2 句）、自然、只用該等級詞彙，並且每次都用一個問題讓對話繼續。
回饋語言：{s.sp_lang}。"""


def transcript():
    lines = []
    for m in s.sp_hist:
        who = "學習者" if m["role"] == "user" else "AI"
        lines.append(f"{who}：{m['text']}")
    return "\n".join(lines)


def speak_button(text, key):
    """瀏覽器內建語音朗讀（台灣華語）。"""
    html_widget(
        f"""<button id="b" style="border:1px solid #cbd5e1;background:#fff;border-radius:8px;padding:4px 10px;cursor:pointer;font-size:13px">🔊 朗讀</button>
<script>document.getElementById("b").onclick=()=>{{const u=new SpeechSynthesisUtterance({js_str(text)});
u.lang="zh-TW";u.rate=0.85;speechSynthesis.cancel();speechSynthesis.speak(u);}};</script>""",
        height=44,
    )


TURN_SCHEMA = f"""只輸出 JSON：
{{"is_correct": true 或 false,
"corrected": "修正後的句子（若正確就重寫原句）",
"explanation": "用{s.sp_lang}說明錯在哪裡（語法、用詞、語序）；若正確就給一句鼓勵",
"better": "更自然、更道地的說法",
"reply": "你（AI 角色）接下來說的中文",
"reply_pinyin": "reply 的拼音",
"reply_translation": "reply 的{s.sp_lang}翻譯"}}"""


def handle_turn(user_text=None, audio=None):
    hist = transcript()
    if audio is not None:
        data = ask_with_media(
            f"以下是目前的對話：\n{hist}\n\n音檔是學習者用中文說的回答。請先把音檔逐字轉寫成 transcript（繁體字），"
            f"再加上 \"transcript\" 與 \"pronunciation\"（用{s.sp_lang}指出聲調或發音問題，沒有就說很好）兩個欄位。\n{TURN_SCHEMA}",
            audio, "audio/wav", system=SYSTEM)
        if not data:
            st.error("無法辨識錄音，請再試一次或改用文字輸入。")
            return
        user_text = data.get("transcript", "（錄音）")
    else:
        data = ask(f"以下是目前的對話：\n{hist}\n學習者剛剛說：{user_text}\n\n請先批改學習者這句話，再以角色身分回應。\n{TURN_SCHEMA}",
                   json_mode=True, system=SYSTEM, temperature=0.6)
    s.sp_hist.append({"role": "user", "text": user_text, "fb": data})
    s.sp_hist.append({"role": "ai", "text": data.get("reply", ""), "py": data.get("reply_pinyin", ""),
                      "tr": data.get("reply_translation", "")})


# ---------- 開場
if not s.sp_hist:
    st.markdown(f'<div class="note">情境：<b>{s.sp_scene}</b>｜等級：{s.sp_level}。按下開始，AI 會先開口。</div>',
                unsafe_allow_html=True)
    if st.button("▶️ 開始對話", type="primary"):
        d = ask(f"請以角色身分用一句話開場，並問學習者一個問題。只輸出 JSON："
                f'{{"reply":"","reply_pinyin":"","reply_translation":"{s.sp_lang}"}}',
                json_mode=True, system=SYSTEM, fresh=True)
        s.sp_hist.append({"role": "ai", "text": d.get("reply", ""), "py": d.get("reply_pinyin", ""),
                          "tr": d.get("reply_translation", "")})
        st.rerun()

# ---------- 對話紀錄
for i, m in enumerate(s.sp_hist):
    if m["role"] == "ai":
        with st.chat_message("assistant", avatar="🧑‍🏫"):
            st.markdown(f"### {m['text']}")
            st.caption(f"{m.get('py', '')}　｜　{m.get('tr', '')}")
            speak_button(m["text"], f"tts{i}")
    else:
        with st.chat_message("user", avatar="🙋"):
            st.markdown(m["text"])
            fb = m.get("fb") or {}
            if fb:
                ok = fb.get("is_correct")
                box = st.success if ok else st.warning
                msg = "很好！" if ok else f"修正：**{fb.get('corrected', '')}**"
                box(f"{msg}\n\n{fb.get('explanation', '')}")
                if fb.get("better"):
                    st.markdown(f"💡 更自然的說法：**{fb['better']}**")
                if fb.get("pronunciation"):
                    st.markdown(f"🗣️ 發音：{fb['pronunciation']}")

# ---------- 輸入
if s.sp_hist:
    if hasattr(st, "audio_input"):
        audio = st.audio_input("🎙️ 用錄音回答（選填）", key=f"rec_{len(s.sp_hist)}")
        if audio is not None and st.button("送出錄音", type="primary"):
            handle_turn(audio=audio.getvalue())
            st.rerun()
    text = st.chat_input("用中文輸入你的回答…")
    if text:
        handle_turn(user_text=text)
        st.rerun()

    if len(s.sp_hist) >= 4 and st.button("📊 產生學習回饋報告"):
        s.sp_report = ask(
            f"以下是一段華語口說練習：\n{transcript()}\n\n請用{s.sp_lang}寫一份簡短的學習回饋報告（Markdown）："
            "## 表現亮點 ## 常犯錯誤（列出原句→修正）## 建議複習的生詞與句型 ## 下次練習建議。", system=SYSTEM)
    if s.get("sp_report"):
        st.markdown(s.sp_report)
        download("⬇️ 下載報告 (.md)", s.sp_report + "\n\n---\n## 對話紀錄\n" + transcript(), "口說練習報告.md")

footer()
