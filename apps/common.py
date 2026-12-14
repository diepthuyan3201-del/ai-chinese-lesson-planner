"""共用模組：版面、Gemini 呼叫、範例載入、測驗元件。
所有工具都 import 這個檔案，讓八個應用程式的外觀與操作一致。
"""
import json
import os
import random
import re

import streamlit as st

try:
    from google import genai
    from google.genai import types
except ImportError:  # 部署時 requirements.txt 會安裝
    genai = None
    types = None

# ---------------------------------------------------------------- 常數
LEVELS = ["入門級 A1", "基礎級 A2", "進階級 B1", "高階級 B2"]
LANGS = [
    "越南文 Tiếng Việt",
    "英文 English",
    "印尼文 Bahasa Indonesia",
    "泰文 ภาษาไทย",
    "日文 日本語",
    "韓文 한국어",
    "只用中文",
]

# 依序嘗試；可在 Secrets 設定 GEMINI_MODEL 指定優先使用的模型
DEFAULT_MODELS = [
    "gemini-flash-latest",
    "gemini-3.5-flash",
    "gemini-2.5-flash",
    "gemini-flash-lite-latest",
]
DEFAULT_IMAGE_MODELS = ["gemini-2.5-flash-image", "gemini-3.1-flash-image"]

BASE_SYSTEM = """你是一位在台灣任教、經驗豐富的華語文教師與教材設計者，熟悉 TOCFL 華語文能力測驗與《華語文能力基準》。
規則：
1. 中文內容一律使用繁體字與台灣用語（例如：捷運、計程車、鳳梨、馬鈴薯）。
2. 拼音使用漢語拼音並標上聲調符號（例如 píngguǒ），依台灣常用讀音。
3. 生詞、句型與例句難度必須符合指定的 TOCFL 等級，例句盡量只用該等級以內的詞彙。
4. 說明、翻譯使用使用者指定的語言；若指定「只用中文」，則全部用淺白中文說明。
5. 內容要能直接用在課堂上，具體、正確、自然。
6. 不捏造出處、書名頁碼或官方資料；不確定時要明說。"""

TEAL = "#0f766e"
BLUE = "#1d4ed8"


# ---------------------------------------------------------------- 設定
def _secret(name, default=None):
    try:
        if name in st.secrets:
            return st.secrets[name]
    except Exception:
        pass
    return os.environ.get(name, default)


def _api_key():
    return (st.session_state.get("user_api_key") or "").strip() or _secret("GEMINI_API_KEY")


def _models():
    preferred = _secret("GEMINI_MODEL")
    models = list(DEFAULT_MODELS)
    if preferred:
        models = [preferred] + [m for m in models if m != preferred]
    return tuple(models)


# ---------------------------------------------------------------- 版面
def page_setup(num, title, subtitle, desc, kind="basic"):
    """每個工具最上方的標題區、側邊欄與共用樣式。"""
    st.set_page_config(page_title=f"{title}｜AI 華語教學備課助手", page_icon="📘", layout="wide")
    accent = TEAL if kind == "creative" else BLUE
    badge = "創意學習工具" if kind == "creative" else "基礎備課工具"
    st.markdown(
        f"""
<style>
  .block-container {{ padding-top: 1.6rem; max-width: 1150px; }}
  .hero {{ background: linear-gradient(135deg, #1e3a8a, {accent}); color: #fff;
           border-radius: 16px; padding: 22px 26px; margin-bottom: 18px; }}
  .hero .tag {{ display:inline-block; background: rgba(255,255,255,.16); border:1px solid rgba(255,255,255,.3);
                border-radius: 999px; padding: 2px 12px; font-size: 13px; margin-bottom: 8px; }}
  .hero h1 {{ color:#fff; font-size: 30px; margin: 0; padding: 0; }}
  .hero .sub {{ opacity:.8; letter-spacing:.06em; font-size: 13px; margin-top: 2px; }}
  .hero p {{ margin: 10px 0 0; opacity: .95; font-size: 15.5px; }}
  .note {{ background:#f4f8ff; border:1px solid #dbe3f0; border-radius:12px; padding:10px 14px;
           font-size:14px; color:#334155; }}
  .pill {{ display:inline-block; background:#e8efff; color:{BLUE}; border-radius:999px; padding:2px 10px;
           font-size:13px; margin:2px 4px 2px 0; }}
  .big-hanzi {{ font-size: 64px; line-height: 1.1; font-family: "Noto Serif TC","PMingLiU",serif; }}
  div[data-testid="stCodeBlock"] pre {{ white-space: pre-wrap !important; word-break: break-word; }}
</style>
<div class="hero">
  <div class="tag">{num} · {badge}</div>
  <h1>{title}</h1>
  <div class="sub">{subtitle}</div>
  <p>{desc}</p>
</div>
""",
        unsafe_allow_html=True,
    )
    _sidebar()


def _sidebar():
    with st.sidebar:
        home = _secret("HOME_URL")
        if home:
            # target="_top"：在同一個分頁開啟，Zalo / Messenger 內建瀏覽器也能返回
            st.markdown(
                f'<a href="{home}" target="_top" style="display:inline-block;padding:8px 14px;border:1px solid #cbd5e1;'
                f'border-radius:10px;background:#fff;color:#1d4ed8;text-decoration:none;font-weight:600">← 回到首頁</a>',
                unsafe_allow_html=True,
            )
        st.markdown("### 使用步驟")
        st.markdown(
            "1. 輸入資料，或按 **📝 載入範例**\n"
            "2. 選擇等級與條件\n"
            "3. 按 **✨ 生成**\n"
            "4. 檢查內容後複製或下載"
        )
        st.divider()
        # 平常隱藏；只有在沒有設定金鑰或額度用完時才出現
        if st.session_state.get("quota_hit") or not _secret("GEMINI_API_KEY"):
            with st.expander("🔑 使用自己的 Gemini API Key（選填）", expanded=True):
                st.text_input("API Key", type="password", key="user_api_key")
                st.caption("系統額度暫時用完時，可貼上自己的金鑰繼續使用。只存在本次瀏覽，不會被儲存。")
        st.caption("內容由 AI 協助生成，使用前請教師再次確認。")


def defaults(values):
    """設定輸入欄位的初始值（只在第一次載入時）。"""
    for k, v in values.items():
        st.session_state.setdefault(k, v)


def example_button(example, label="📝 載入範例"):
    """一鍵填入範例，讓第一次使用的人馬上看懂。"""

    def _load():
        for k, v in example.items():
            st.session_state[k] = v

    st.button(label, on_click=_load)


def footer():
    st.divider()
    st.caption("AI 華語教學備課助手 · 內容由 AI 協助生成，使用前請教師再次確認。")


# ---------------------------------------------------------------- Gemini
def _client(api_key):
    return genai.Client(api_key=api_key)


def _call(api_key, models, system, contents, as_json, temperature):
    client = _client(api_key)
    cfg = types.GenerateContentConfig(
        system_instruction=system,
        temperature=temperature,
        response_mime_type="application/json" if as_json else "text/plain",
    )
    last = None
    for m in models:
        try:
            r = client.models.generate_content(model=m, contents=contents, config=cfg)
            if r.text:
                return r.text
            last = RuntimeError(f"{m} 沒有回傳內容")
        except Exception as e:  # 換下一個模型再試
            last = e
            msg = str(e)
            if "API_KEY_INVALID" in msg or "API key not valid" in msg:
                break
    raise RuntimeError(str(last) if last else "AI 沒有回傳內容")


@st.cache_data(show_spinner=False, ttl=6 * 3600, max_entries=300)
def _cached_call(api_key, models, system, prompt, as_json, temperature, nonce):
    return _call(api_key, models, system, prompt, as_json, temperature)


def _require_key():
    if genai is None:
        st.error("缺少 google-genai 套件，請確認 requirements.txt。")
        st.stop()
    key = _api_key()
    if not key:
        st.error("尚未設定 Gemini API Key。請在 Streamlit Cloud 的 Secrets 加入 GEMINI_API_KEY，或在左側欄貼上自己的金鑰。")
        st.stop()
    return key


def show_error(e):
    m = str(e)
    if "429" in m or "RESOURCE_EXHAUSTED" in m or "quota" in m.lower():
        st.session_state["quota_hit"] = True
        st.error("目前 AI 使用量已達上限（免費額度）。請等一分鐘再試，或在左側欄貼上自己的 Gemini API Key。")
    elif "API_KEY_INVALID" in m or "API key not valid" in m or "PERMISSION_DENIED" in m:
        st.error("API Key 無效或沒有權限，請檢查設定。")
    else:
        st.error("AI 生成失敗，請再按一次。")
    with st.expander("錯誤細節"):
        st.code(m)


def parse_json(text):
    if isinstance(text, (dict, list)):
        return text
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        return json.loads(t)
    except Exception:
        m = re.search(r"(\{.*\}|\[.*\])", t, re.S)
        if m:
            try:
                return json.loads(m.group(1))
            except Exception:
                return None
    return None


def ask(prompt, *, json_mode=False, temperature=0.7, system=None, fresh=False):
    """呼叫 Gemini。json_mode=True 時回傳 dict/list。fresh=True 會產生新版本。"""
    key = _require_key()
    sys_text = BASE_SYSTEM + ("\n\n" + system if system else "")
    nonce = random.random() if fresh else 0
    try:
        with st.spinner("AI 生成中，請稍候…"):
            text = _cached_call(key, _models(), sys_text, prompt, json_mode, temperature, nonce)
    except Exception as e:
        show_error(e)
        st.stop()
    if not json_mode:
        return text
    data = parse_json(text)
    if data is None:
        st.error("AI 回傳的格式有誤，請按「🔄 換一個版本」再試一次。")
        with st.expander("原始回應"):
            st.code(text)
        st.stop()
    return data


def ask_with_media(parts_text, media_bytes, mime_type, *, json_mode=True, temperature=0.5, system=None):
    """傳送文字＋音訊/圖片給 Gemini（不快取）。"""
    key = _require_key()
    sys_text = BASE_SYSTEM + ("\n\n" + system if system else "")
    contents = [types.Part.from_bytes(data=media_bytes, mime_type=mime_type), parts_text]
    try:
        with st.spinner("AI 分析中…"):
            text = _call(key, _models(), sys_text, contents, json_mode, temperature)
    except Exception as e:
        show_error(e)
        st.stop()
    return parse_json(text) if json_mode else text


def generate_image(prompt):
    """用 Gemini 圖像模型產生圖片，回傳 bytes；失敗回傳 None 與原因。"""
    key = _require_key()
    preferred = _secret("IMAGE_MODEL")
    models = ([preferred] if preferred else []) + DEFAULT_IMAGE_MODELS
    client = _client(key)
    last = None
    for m in models:
        try:
            r = client.models.generate_content(model=m, contents=prompt)
            for part in r.candidates[0].content.parts:
                if getattr(part, "inline_data", None) and part.inline_data.data:
                    return part.inline_data.data, None
            last = "模型沒有回傳圖片"
        except Exception as e:
            last = str(e)
    return None, last


def split_marker(text, marker="=====PROMPT====="):
    if marker in text:
        a, b = text.split(marker, 1)
        return a.strip(), b.strip()
    return text.strip(), ""


# ---------------------------------------------------------------- 元件
def js_str(text):
    """把文字安全地放進 <script>（避免 AI 輸出破壞 HTML）。"""
    return (json.dumps(str(text), ensure_ascii=False)
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026").replace("'", "\\u0027"))


def html_widget(code, height):
    """嵌入含 JavaScript 的小元件（新版 Streamlit 用 st.iframe）。"""
    if hasattr(st, "iframe"):
        st.iframe(code, height=height)
    else:
        import streamlit.components.v1 as components
        components.html(code, height=height)


def download(label, data, file_name, mime="text/markdown"):
    st.download_button(label, data=data.encode("utf-8") if isinstance(data, str) else data,
                       file_name=file_name, mime=mime)


def render_quiz(questions, key_prefix):
    """互動測驗：questions = [{question, options, answer, explanation}]，answer 為選項文字或 A/B/C/D。"""
    if not questions:
        return
    answers = {}
    for i, q in enumerate(questions):
        opts = q.get("options") or ["對", "錯"]
        st.markdown(f"**{i + 1}. {q.get('question', '')}**")
        answers[i] = st.radio(" ", opts, index=None, key=f"{key_prefix}_q{i}", label_visibility="collapsed")
    if st.button("✅ 交卷看結果", key=f"{key_prefix}_submit"):
        score = 0
        for i, q in enumerate(questions):
            correct = _answer_text(q)
            ok = answers[i] is not None and answers[i].strip() == correct.strip()
            score += ok
            icon = "✅" if ok else "❌"
            st.markdown(f"{icon} **第 {i + 1} 題** 正確答案：{correct}")
            if q.get("explanation"):
                st.caption(q["explanation"])
        st.success(f"得分：{score} / {len(questions)}")


def _answer_text(q):
    ans = str(q.get("answer", "")).strip()
    opts = q.get("options") or ["對", "錯"]
    if len(ans) == 1 and ans.upper() in "ABCDEF" and opts:
        idx = "ABCDEF".index(ans.upper())
        if idx < len(opts):
            return opts[idx]
    for o in opts:
        if o.strip() == ans or o.strip().startswith(ans + ".") or o.strip().startswith(ans + "、"):
            return o
    return ans


def quiz_markdown(questions, with_answers=True):
    lines = []
    for i, q in enumerate(questions):
        lines.append(f"{i + 1}. {q.get('question', '')}")
        for j, o in enumerate(q.get("options") or []):
            lines.append(f"   ({'ABCDEF'[j]}) {o}")
        if with_answers:
            lines.append(f"   答案：{_answer_text(q)}")
            if q.get("explanation"):
                lines.append(f"   解析：{q['explanation']}")
        lines.append("")
    return "\n".join(lines)
