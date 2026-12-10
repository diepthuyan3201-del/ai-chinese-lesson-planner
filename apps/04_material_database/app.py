import io
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from common import LANGS, ask, defaults, download, example_button, footer, page_setup  # noqa: E402

page_setup(
    "04", "教材比對資料庫", "TEACHING MATERIAL COMPARISON",
    "查詢生詞的 TOCFL 等級、分析課文的詞彙難度、比對兩課教材的重疊生詞。上傳國教院官方詞表即可做精確比對；未上傳時，結果會清楚標示為 AI 推估。",
)

DATA_DIR = pathlib.Path(__file__).parent / "data"
WORD_KEYS = ["詞彙", "詞語", "詞目", "生詞", "詞", "word", "Word", "vocabulary"]
LEVEL_KEYS = ["等級", "級別", "級", "Level", "level", "TOCFL"]

OFFICIAL = [
    ("國家教育研究院 華語文語料庫與標準（COCT）", "https://coct.naer.edu.tw/",
     "可下載《華語八千詞表》、查詢語料庫與《華語文能力基準》。"),
    ("華語文能力測驗 TOCFL", "https://tocfl.edu.tw/", "各等級說明、詞彙表與考試資訊。"),
    ("教育部《重編國語辭典修訂本》", "https://dict.revised.moe.edu.tw/", "查詢字詞的標準讀音與釋義。"),
]


# ------------------------------------------------------------------ 詞表
def _pick(cols, keys):
    for k in keys:
        for c in cols:
            if k in str(c):
                return c
    return None


@st.cache_data(show_spinner=False)
def load_table(name, raw):
    if name.lower().endswith((".xlsx", ".xls")):
        sheets = pd.read_excel(io.BytesIO(raw), sheet_name=None)
        frames = []
        for sh, df in sheets.items():
            df = df.dropna(how="all")
            if _pick(df.columns, WORD_KEYS) is None and len(df) > 1:  # 表頭不在第一列
                df.columns = df.iloc[0].astype(str)
                df = df.iloc[1:]
            df["工作表"] = sh
            frames.append(df)
        return pd.concat(frames, ignore_index=True)
    for enc in ("utf-8-sig", "big5", "cp950"):
        try:
            return pd.read_csv(io.BytesIO(raw), encoding=enc)
        except Exception:
            continue
    raise ValueError("無法讀取檔案")


def get_wordlist():
    """回傳 (DataFrame[word, level, ...], 來源說明) 或 (None, None)。"""
    up = st.session_state.get("db_file")
    if up is not None:
        df, src = load_table(up.name, up.getvalue()), f"上傳檔案：{up.name}"
    else:
        files = sorted(list(DATA_DIR.glob("*.csv")) + list(DATA_DIR.glob("*.xlsx"))) if DATA_DIR.exists() else []
        if not files:
            return None, None
        df, src = load_table(files[0].name, files[0].read_bytes()), f"內建詞表：{files[0].name}"
    wcol, lcol = _pick(df.columns, WORD_KEYS), _pick(df.columns, LEVEL_KEYS)
    if wcol is None:
        st.error("找不到「詞彙」欄位，請確認檔案的表頭。")
        return None, None
    df = df.rename(columns={wcol: "詞彙"})
    if lcol:
        df = df.rename(columns={lcol: "等級"})
    else:
        df["等級"] = "（未標示）"
    df["詞彙"] = df["詞彙"].astype(str).str.strip()
    df = df[df["詞彙"].str.len() > 0]
    # 「爸爸/爸」這類寫法拆成多筆
    df = df.assign(詞彙=df["詞彙"].str.split(r"[／/、,，]")).explode("詞彙")
    df["詞彙"] = df["詞彙"].str.replace(r"[（(].*?[)）]|\d+$", "", regex=True).str.strip()
    df = df[df["詞彙"].str.len() > 0]
    return df, src


def segment(text, words, max_len=8):
    """以詞表做最長詞優先斷詞（確定、可重現）。"""
    out, i = [], 0
    while i < len(text):
        ch = text[i]
        if not ("一" <= ch <= "鿿"):
            i += 1
            continue
        for L in range(min(max_len, len(text) - i), 0, -1):
            w = text[i:i + L]
            if w in words or L == 1:
                out.append((w, w in words))
                i += L
                break
    return out


def ai_segment(text):
    data = ask(f"請把下面的中文文本斷詞，只保留有意義的詞（去掉標點），依出現順序，不要重複。"
               f"並依 TOCFL 推估每個詞的等級（入門級/基礎級/進階級/高階級/流利級/超出）。\n文本：{text}\n"
               '只輸出 JSON：{"words":[{"word":"","pinyin":"","level":""}]}', json_mode=True, temperature=0.2)
    return data.get("words", [])


# ------------------------------------------------------------------ 介面
with st.expander("📂 詞表來源（建議上傳官方詞表以獲得精確結果）", expanded=True):
    st.markdown(
        "到 **國教院 COCT 網站** 下載《華語八千詞表》（Excel），直接上傳到這裡；"
        "或把檔案放進 `apps/04_material_database/data/` 一起部署，所有人都能用。"
    )
    st.file_uploader("上傳詞表（.xlsx / .csv，需有「詞彙」與「等級」欄位）", type=["xlsx", "xls", "csv"], key="db_file")

wl, src = get_wordlist()
if wl is not None:
    st.success(f"已載入 {len(wl):,} 筆詞彙｜{src}｜以下結果為官方詞表比對。")
    wordset = set(wl["詞彙"])
    level_of = wl.drop_duplicates("詞彙").set_index("詞彙")["等級"].astype(str).to_dict()
else:
    st.info("目前沒有載入詞表，結果將由 AI 推估，並標示「AI 推估（非官方）」，請再以官方資料核對。")
    wordset, level_of = set(), {}

defaults({"db_q": "", "db_text": "", "db_a": "", "db_b": "", "db_lang": LANGS[0]})
example_button({
    "db_q": "聰明",
    "db_text": "週末我和朋友去夜市。夜市裡人很多，也很熱鬧。我們先吃了臭豆腐，然後買了一杯珍珠奶茶。",
    "db_a": "我每天早上搭捷運去學校，有時候也騎腳踏車。",
    "db_b": "我週末常常騎腳踏車去公園，有時候搭公車去看電影。",
})

t1, t2, t3, t4 = st.tabs(["🔍 生詞查詢", "📄 課文分級分析", "📚 兩課教材比對", "🔗 官方資源"])

with t1:
    st.text_input("輸入生詞", key="db_q", placeholder="例如：聰明")
    st.selectbox("說明語言", LANGS, key="db_lang")
    q = st.session_state.db_q.strip()
    if q:
        if wl is not None:
            exact = wl[wl["詞彙"] == q]
            if len(exact):
                st.markdown(f"### {q}　<span class='pill'>官方等級：{exact.iloc[0]['等級']}</span>", unsafe_allow_html=True)
                st.dataframe(exact, hide_index=True)
            else:
                st.warning(f"「{q}」不在目前的詞表中。")
            related = wl[wl["詞彙"].str.contains(q, regex=False) & (wl["詞彙"] != q)].head(30)
            if len(related):
                st.markdown("**含有這個詞的其他詞彙**")
                st.dataframe(related[["詞彙", "等級"]], hide_index=True)
        if st.button("✨ AI 教學說明", type="primary"):
            st.session_state.db_ai = ask(
                f"生詞：{q}\n官方等級：{level_of.get(q, '未提供')}\n用{st.session_state.db_lang}說明：拼音、詞性、意思、"
                "3 個常見搭配、2 個例句（附拼音），以及與易混淆詞的區別。若未提供官方等級，請推估並標明「AI 推估（非官方）」。")
        if st.session_state.get("db_ai"):
            st.markdown(st.session_state.db_ai)

with t2:
    st.text_area("貼上課文", key="db_text", height=160)
    if st.button("📊 分析詞彙難度", type="primary"):
        text = st.session_state.db_text.strip()
        if not text:
            st.warning("請先貼上課文。")
        elif wl is not None:
            seen, rows = set(), []
            for w, known in segment(text, wordset):
                if w in seen:
                    continue
                seen.add(w)
                rows.append({"詞彙": w, "等級": level_of.get(w, "詞表外")})
            st.session_state.db_analysis = (pd.DataFrame(rows), "官方詞表比對")
        else:
            words = ai_segment(text)
            df = pd.DataFrame(words).rename(columns={"word": "詞彙", "pinyin": "拼音", "level": "等級"})
            st.session_state.db_analysis = (df, "AI 推估（非官方）")
    if st.session_state.get("db_analysis"):
        df, how = st.session_state.db_analysis
        st.caption(f"判斷方式：{how}")
        if len(df):
            counts = df["等級"].value_counts()
            m = st.columns(min(len(counts), 6))
            for col, (lv, n) in zip(m, counts.items()):
                col.metric(str(lv), n)
            st.bar_chart(counts)
            st.dataframe(df, hide_index=True)
            download("⬇️ 下載分析結果 (.csv)", df.to_csv(index=False), "課文詞彙分級.csv", "text/csv")

with t3:
    a, b = st.columns(2)
    a.text_area("教材 A（課文或生詞表）", key="db_a", height=150)
    b.text_area("教材 B（課文或生詞表）", key="db_b", height=150)
    if st.button("⚖️ 比對", type="primary"):
        A, B = st.session_state.db_a.strip(), st.session_state.db_b.strip()
        if not (A and B):
            st.warning("兩邊都要輸入內容。")
        else:
            if wl is not None:
                wa = {w for w, k in segment(A, wordset) if k or len(w) > 1}
                wb = {w for w, k in segment(B, wordset) if k or len(w) > 1}
            else:
                wa = {x["word"] for x in ai_segment(A)}
                wb = {x["word"] for x in ai_segment(B)}
            st.session_state.db_cmp = (wa, wb)
    if st.session_state.get("db_cmp"):
        wa, wb = st.session_state.db_cmp
        both, only_a, only_b = sorted(wa & wb), sorted(wa - wb), sorted(wb - wa)
        c1, c2, c3 = st.columns(3)
        c1.metric("共同生詞", len(both))
        c2.metric("只在 A", len(only_a))
        c3.metric("只在 B", len(only_b))
        rate = len(both) / max(len(wa | wb), 1)
        st.progress(rate, text=f"重疊率 {rate:.0%}")

        def fmt(ws):
            return " ".join(f"<span class='pill'>{w}｜{level_of.get(w, '—')}</span>" for w in ws) or "—"

        st.markdown(f"**共同生詞**<br>{fmt(both)}", unsafe_allow_html=True)
        st.markdown(f"**只在 A**<br>{fmt(only_a)}", unsafe_allow_html=True)
        st.markdown(f"**只在 B**<br>{fmt(only_b)}", unsafe_allow_html=True)

with t4:
    for name, url, note in OFFICIAL:
        st.markdown(f"**[{name}]({url})**  \n{note}")

footer()
