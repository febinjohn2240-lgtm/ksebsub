import json, random, time
from datetime import date, timedelta
from pathlib import Path
import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text

st.set_page_config(page_title="KSEB Electrical Master", page_icon="⚡", layout="wide")
ROOT = Path(__file__).parent
exec((ROOT / "data/syllabus.py").read_text(encoding="utf-8"))
NAMES = {"I": "Basics and circuits", "II": "Power systems", "III": "Measurement and wiring", "IV": "Machines", "V": "Electronics", "VI": "Power electronics and control"}
TOPICS = {f"{m}: {t.strip()}": m for m, (_, s) in SYL.items() for t in s.split(";")}
rows = lambda f, n: [p for p in (l.split("|") for l in (ROOT / "data" / f).read_text(encoding="utf-8").splitlines()) if len(p) == n and p[0] in SYL]

def secret(k, d=None):
    try: return st.secrets.get(k, d)
    except Exception: return d

@st.cache_resource
def engine():
    e = create_engine(secret("DATABASE_URL", "sqlite:///kseb.db"), pool_pre_ping=True)
    with e.begin() as c: c.execute(text("CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT)"))
    return e

def put(k, v):
    DB[k] = v
    with engine().begin() as c:
        c.execute(text("INSERT INTO kv VALUES (:k,:v) ON CONFLICT (k) DO UPDATE SET v=excluded.v"), {"k": k, "v": json.dumps(v)})

if secret("APP_PASSWORD") and st.session_state.get("pw") != secret("APP_PASSWORD"):
    st.text_input("Password", type="password", key="pw"); st.stop()
with engine().connect() as c:
    DB = {k: json.loads(v) for k, v in c.execute(text("SELECT k, v FROM kv"))}

# built-in text file questions, plus any imported in version 1
Q = {q[2]: q for q in rows("questions.txt", 9)}
for q in DB.get("bank", []): Q.setdefault(q[2], q + ["No worked solution was imported for this question."])

PAGES = ["Dashboard", "Practice", "Syllabus", "Formulas", "Backup"]
if "page" not in st.session_state:
    st.session_state.page = DB.get("page") if DB.get("page") in PAGES else "Dashboard"
    st.session_state.mobile = DB.get("view") == "Mobile"
page = st.sidebar.radio("Go to", PAGES, key="page")
mobile = st.sidebar.toggle("Mobile view", key="mobile")
if DB.get("page") != page: put("page", page)
if DB.get("view") != ("Mobile" if mobile else "Desktop"): put("view", "Mobile" if mobile else "Desktop")
css = ".stButton button{min-height:46px;border-radius:12px;font-weight:600}h1{color:#0f766e}"
if mobile: css += ".block-container{max-width:430px;padding:3.5rem .8rem}.stButton button{width:100%}"
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
cols = lambda n: [st.container() for _ in range(n)] if mobile else st.columns(n)

A = [v for k, v in DB.items() if k.startswith("a:")]
done = {k[2:] for k, v in DB.items() if k.startswith("p:") and v}
days = {a["d"] for a in A}
streak, d = 0, date.today() if str(date.today()) in days else date.today() - timedelta(1)
while str(d) in days: streak, d = streak + 1, d - timedelta(1)

def start(ids):
    put("session", {"ids": ids, "i": 0, "ans": {}, "run": int(time.time())})

def go(ids):
    start(ids); st.session_state.page = "Practice"

if page == "Dashboard":
    st.title("⚡ Febin's road to rank 1")
    for c, (l, v) in zip(cols(4), [("Day streak 🔥", streak), ("XP ⭐", sum(10 if a["ok"] else 2 for a in A)), ("Syllabus done", f"{len(done)/len(TOPICS):.0%}"), ("Accuracy", f"{sum(a['ok'] for a in A)/len(A):.0%}" if A else "No answers yet")]):
        c.metric(l, v)
    today = sum(a["d"] == str(date.today()) for a in A)
    st.progress(min(today / 20, 1.0), f"Today's goal: {today} of 20 questions")
    s = DB.get("session")
    if s and s["i"] < len(s["ids"]):
        st.button(f"▶ Resume at question {s['i']+1} of {len(s['ids'])}", type="primary", on_click=lambda: st.session_state.update(page="Practice"))
    table = []
    for m in SYL:
        ids = [t for t in TOPICS if TOPICS[t] == m]; x = [a["ok"] for a in A if a["m"] == m]
        table.append({"Module": m, "Syllabus %": round(100 * sum(t in done for t in ids) / len(ids)), "Accuracy %": round(100 * sum(x) / len(x)) if x else None, "Answered": len(x)})
    df = pd.DataFrame(table).set_index("Module")
    for c, col in zip(cols(2), ["Syllabus %", "Accuracy %"]):
        c.subheader(col.replace(" %", " by module")); c.bar_chart(df[col], color="#0f766e")
    st.dataframe(df)
    rated = df[df["Answered"] >= 5]
    if len(rated):
        weak = rated["Accuracy %"].idxmin()
        for m, r in rated.iterrows():
            score = r["Accuracy %"]
            (st.success if score >= 75 else st.warning if score >= 50 else st.error)(f"Module {m}, {NAMES[m]}: {'strong' if score >= 75 else 'improving' if score >= 50 else 'weak'} ({score:.0f}%)")
        st.button(f"Practise my weakest: {NAMES[weak]}", on_click=go, args=([k for k, q in Q.items() if q[0] == weak],))
    else: st.info("Answer 5 questions in a module to see whether it is a strong or weak area.")
    if A:
        st.subheader("Questions per day")
        st.line_chart(pd.Series([a["d"] for a in A]).value_counts().sort_index())
    exam = date.fromisoformat(DB["exam"]) if DB.get("exam") else None
    new = st.date_input("Exam date, once PSC announces it", value=exam)
    if new and new != exam: put("exam", str(new))
    if new: st.metric("Days left", (new - date.today()).days)

elif page == "Practice":
    st.title("🎯 Practice")
    s = DB.get("session")
    with st.expander("Start a new set", expanded=not s):
        m = st.selectbox("Module", ["All"] + list(SYL), format_func=lambda m: m if m == "All" else f"{m}: {NAMES[m]}")
        n = st.selectbox("How many", [10, 20, 30])
        only = st.checkbox("Only questions I got wrong last time")
        if st.button("Start"):
            last = {a["q"]: a["ok"] for a in sorted(A, key=lambda a: a["t"])}
            pool = [k for k, q in Q.items() if m in ("All", q[0]) and (not only or last.get(k) is False)]
            if pool: start(random.sample(pool, min(n, len(pool)))); st.rerun()
            else: st.info("No questions match.")
    if s:
        ids, i = [k for k in s["ids"] if k in Q], s["i"]
        if i >= len(ids):
            right = sum(v == Q[k][7] for k, v in s["ans"].items() if k in Q)
            wrong = sum(v not in ("?", Q[k][7]) for k, v in s["ans"].items() if k in Q)
            st.success(f"Set finished: {right} of {len(ids)} correct. With one third negative marking (practice rule): {right - wrong/3:.2f}")
            if right == len(ids): st.balloons()
        else:
            q = Q[ids[i]]; k = q[2]; picked = s["ans"].get(k)
            st.progress(i / len(ids), f"Question {i+1} of {len(ids)}, module {q[0]}, {q[1]}")
            st.subheader(k)
            choice = None
            for letter, option in zip("ABCD", q[3:7]):
                mark = "" if not picked else " ✅" if letter == q[7] else " ❌" if letter == picked else ""
                if st.button(f"{letter}.  {option}{mark}", key=f"{s['run']}{i}{letter}", disabled=bool(picked), use_container_width=True): choice = letter
            if not picked and st.button("💡 I don't know, show me how to solve it"): choice = "?"
            if choice:
                s["ans"][k] = choice; put("session", s)
                now = time.time()
                put(f"a:{now}", {"q": k, "m": q[0], "ok": choice == q[7], "d": str(date.today()), "t": now})
                st.rerun()
            if picked:
                if picked == q[7]: st.success("Correct! +10 XP")
                else: st.error(f"The answer is {q[7]}. {q[3 + 'ABCD'.index(q[7])]}")
                st.info("How to solve: " + q[8])
            note = st.text_area("Rough work", DB.get("w:" + k, ""), key=f"w{s['run']}{i}")
            if note != DB.get("w:" + k, ""): put("w:" + k, note)
            if picked and st.button("Next question", type="primary"):
                s["i"] += 1; put("session", s); st.rerun()

elif page == "Syllabus":
    st.title("📚 Syllabus")
    for m, (marks, _) in SYL.items():
        ids = [t for t in TOPICS if TOPICS[t] == m]
        with st.expander(f"Module {m}: {NAMES[m]} ({marks} marks), {sum(t in done for t in ids)}/{len(ids)} done"):
            for t in ids:
                v = st.checkbox(t.split(": ", 1)[1], t in done, key="c" + t)
                if v != (t in done):
                    put("p:" + t, {"on": str(date.today()), "revs": 0} if v else None); st.rerun()
    st.subheader("Revise now")
    due = [(t, DB["p:" + t]) for t in done if DB["p:" + t]["revs"] < 5]
    due = [(t, p) for t, p in due if date.fromisoformat(p["on"]) + timedelta([1, 7, 15, 30, 60][p["revs"]]) <= date.today()]
    for t, p in due:
        if st.button("Mark revised: " + t, key="r" + t): put("p:" + t, {**p, "revs": p["revs"] + 1}); st.rerun()
    if not due: st.write("Nothing due today.")

elif page == "Formulas":
    st.title("🧮 Formulas")
    find = st.text_input("Search").lower()
    F = rows("formulas.txt", 3)
    for tab, m in zip(st.tabs(list(SYL)), SYL):
        with tab:
            st.subheader(NAMES[m])
            for _, name, eq in (f for f in F if f[0] == m and find in f[1].lower()):
                st.write(f"**{name}**"); st.latex(eq)

else:
    st.title("💾 Backup")
    st.download_button("Download backup", json.dumps(DB, ensure_ascii=False), f"kseb-{date.today()}.json")
    f = st.file_uploader("Restore a backup", type="json")
    if f and st.button("Restore"):
        for k, v in json.load(f).items(): put(k, v)
        st.success("Restored")
