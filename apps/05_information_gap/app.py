import html
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from common import LANGS, LEVELS, ask, defaults, download, example_button, footer, page_setup  # noqa: E402

page_setup(
    "05", "Information Gap 工作單生成器", "INFORMATION GAP WORKSHEET",
    "AI 依主題設計一張資料表，系統自動把資訊拆成學生 A、B 兩份互補的學習單，學生必須用中文互相提問才能完成；同時產生教師答案與活動流程，可直接列印。",
)

TYPES = ["行程／時間表", "價目表／菜單", "人物資料卡", "課表", "地圖找路（地點與位置）", "天氣預報", "租屋資訊"]
defaults({"ig_topic": "", "ig_type": TYPES[0], "ig_level": "基礎級 A2", "ig_rows": 5,
          "ig_lang": LANGS[0], "ig_text": ""})
example_button({"ig_topic": "週末活動", "ig_type": "行程／時間表", "ig_level": "基礎級 A2", "ig_rows": 5})

c1, c2 = st.columns([3, 2], gap="large")
with c1:
    st.text_input("主題", key="ig_topic", placeholder="例如：週末活動、買衣服、找房子")
    st.selectbox("資訊類型", TYPES, key="ig_type")
    st.text_area("課文或目標生詞（選填，AI 會優先使用）", key="ig_text", height=110)
with c2:
    st.selectbox("TOCFL 等級", LEVELS, key="ig_level")
    st.slider("資料列數（題數約為兩倍）", 3, 8, key="ig_rows")
    st.selectbox("活動說明語言", LANGS, key="ig_lang")

s = st.session_state
prompt = f"""任務：設計一個 Information Gap（資訊差）雙人口語活動的資料表。
主題：{s.ig_topic}；資訊類型：{s.ig_type}；TOCFL {s.ig_level}；資料列數：{s.ig_rows}。
課文或目標生詞：{s.ig_text or "（無）"}

要求：
- 表格第一欄是「對象」（例如人名、商品、地點），之後 3–4 欄是要互相詢問的資訊。
- 每格內容要短（2–8 個字），具體、彼此不同，適合用中文問答，符合等級。
- question_patterns 是學生要用的問句（依每一欄設計），answer_patterns 是回答句型。
只輸出 JSON：
{{"title":"活動名稱","scenario":"一句話情境（中文）","headers":["對象", "欄2", "欄3", "欄4"],
"rows":[["", "", "", ""]],
"question_patterns":["…的…是什麼？"],"answer_patterns":["…是…。"],
"vocab":[{{"word":"","pinyin":"","meaning":"{s.ig_lang}"}}],
"teacher_steps":["暖身…","說明規則…","兩人活動…","全班分享…"],
"instructions_l1":"用{s.ig_lang}寫給學生的活動說明（2–3 句）",
"follow_up":"活動後的延伸任務一句話"}}"""

b1, b2, _ = st.columns([1, 1, 3])
if b1.button("✨ 生成", type="primary"):
    if not s.ig_topic.strip():
        st.warning("請先輸入主題。")
    else:
        s.ig_result = ask(prompt, json_mode=True)
if b2.button("🔄 換一個版本") and s.ig_topic.strip():
    s.ig_result = ask(prompt, json_mode=True, fresh=True)


def split_ab(headers, rows):
    """棋盤式分配：每格只有 A 或 B 其中一人看得到，第一欄（對象）兩人都有。"""
    a, b = [], []
    for r, row in enumerate(rows):
        ra, rb = [row[0]], [row[0]]
        for c, cell in enumerate(row[1:], start=1):
            if (r + c) % 2 == 0:
                ra.append(cell)
                rb.append("＿＿＿＿")
            else:
                ra.append("＿＿＿＿")
                rb.append(cell)
        a.append(ra)
        b.append(rb)
    return a, b


def table_html(headers, rows):
    th = "".join(f"<th>{html.escape(str(h))}</th>" for h in headers)
    trs = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><tr>{th}</tr>{trs}</table>"


def worksheet_html(d, a_rows, b_rows):
    headers = d["headers"]
    qp = "".join(f"<li>{html.escape(x)}</li>" for x in d.get("question_patterns", []))
    ap = "".join(f"<li>{html.escape(x)}</li>" for x in d.get("answer_patterns", []))
    vocab = "".join(f"<li>{html.escape(v.get('word', ''))}（{html.escape(v.get('pinyin', ''))}）{html.escape(v.get('meaning', ''))}</li>"
                    for v in d.get("vocab", []))
    steps = "".join(f"<li>{html.escape(x)}</li>" for x in d.get("teacher_steps", []))

    def sheet(label, rows):
        return f"""<section><h1>{html.escape(d.get('title', ''))}｜學生 {label}</h1>
<p class="sc">{html.escape(d.get('scenario', ''))}</p><p>{html.escape(d.get('instructions_l1', ''))}</p>
<p>請問你的同學，把空白的地方填好。不要給同學看你的學習單！</p>
{table_html(headers, rows)}
<div class="two"><div><h3>問句</h3><ul>{qp}</ul></div><div><h3>回答</h3><ul>{ap}</ul></div></div>
<h3>生詞</h3><ul class="v">{vocab}</ul></section>"""

    return f"""<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8"><title>{html.escape(d.get('title', ''))}</title>
<style>body{{font-family:"Noto Sans TC","Microsoft JhengHei",sans-serif;max-width:820px;margin:auto;padding:20px;color:#0f172a}}
section{{page-break-after:always;margin-bottom:40px}}h1{{font-size:22px;border-bottom:3px solid #1d4ed8;padding-bottom:6px}}
table{{border-collapse:collapse;width:100%;margin:12px 0}}th,td{{border:1px solid #94a3b8;padding:10px;font-size:17px}}
th{{background:#e8efff}}.sc{{color:#475569}}.two{{display:flex;gap:30px}}.v{{columns:2}}</style></head><body>
{sheet("A", a_rows)}{sheet("B", b_rows)}
<section><h1>{html.escape(d.get('title', ''))}｜教師版答案</h1>{table_html(headers, d["rows"])}
<h3>活動流程</h3><ol>{steps}</ol><h3>延伸任務</h3><p>{html.escape(d.get('follow_up', ''))}</p></section></body></html>"""


d = s.get("ig_result")
if d and d.get("rows"):
    headers = d["headers"]
    rows = [list(map(str, r))[: len(headers)] + [""] * (len(headers) - len(r)) for r in d["rows"]]
    d["rows"] = rows
    a_rows, b_rows = split_ab(headers, rows)
    st.subheader(d.get("title", ""))
    st.caption(d.get("scenario", ""))
    ta, tb, tt = st.tabs(["🅰️ 學生 A", "🅱️ 學生 B", "👩‍🏫 教師版"])
    with ta:
        st.dataframe(pd.DataFrame(a_rows, columns=headers), hide_index=True)
    with tb:
        st.dataframe(pd.DataFrame(b_rows, columns=headers), hide_index=True)
    with tt:
        st.dataframe(pd.DataFrame(rows, columns=headers), hide_index=True)
        st.markdown("**活動流程**")
        for i, x in enumerate(d.get("teacher_steps", []), 1):
            st.markdown(f"{i}. {x}")
        st.markdown(f"**延伸任務：** {d.get('follow_up', '')}")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**問句**")
        for x in d.get("question_patterns", []):
            st.markdown(f"- {x}")
        st.markdown("**回答**")
        for x in d.get("answer_patterns", []):
            st.markdown(f"- {x}")
    with c2:
        st.markdown("**生詞**")
        st.dataframe(pd.DataFrame(d.get("vocab", [])), hide_index=True)
    st.markdown(f'<div class="note">{d.get("instructions_l1", "")}</div>', unsafe_allow_html=True)
    download("🖨️ 下載可列印學習單（A、B、教師版）", worksheet_html(d, a_rows, b_rows), "information_gap.html", "text/html")
    st.caption("用瀏覽器打開下載的檔案，按 Ctrl+P 列印，三份會自動分頁。")

footer()
