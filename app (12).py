import calendar, csv, io, json, random, re, time
from datetime import date, timedelta, time as clock
from pathlib import Path
import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text

st.set_page_config(page_title="KSEB Electrical Master", page_icon="⚡", layout="wide")
ROOT = Path(__file__).parent
SYL = {
"I": (16, "Ohm's law; Kirchhoff's laws; Laws of resistance and temperature effect; Series and parallel circuits; Superposition theorem; Thevenin's theorem; Norton's theorem; Reciprocity theorem; Maximum power transfer; Single and three phase power; Energy consumption problems; Electrostatics laws and permittivity; Electric field, flux density and potential; Capacitor charging, discharging, combinations, energy; Coulomb's laws of magnetism and permeability; Magnetic circuits, MMF, reluctance, B-H curve; Faraday's laws, induced EMF; Inductor energy and electromagnet lifting power; Instrument classification and torques; MI and MC instruments; Measurement of power, energy, R, L, C, frequency, pf, phase; Conducting and semiconductor materials; Magnetic materials and insulators"),
"II": (20, "Power equations and power triangle; Power factor and correction; Energy and units; Generating stations and site selection; Tariffs and energy cost; Load, demand and diversity factors; Load curve; Interconnected systems; Line classification, conductors, insulators; Insulator failure and string efficiency; Supports and sag; Line parameters and transposition; Line losses, efficiency, regulation; Ferranti effect, corona, skin effect; Feeder, distributor, service mains; OH and UG distribution; UG cable laying; Relays; Circuit breakers; Protection schemes; Lightning arresters; Earthing and earth resistance values; Electrolysis; Electric welding; Electric heating; Traction, speed-time curves, specific energy; Electric braking; Solar energy; Wind energy"),
"III": (16, "Instrument working principles, torques, errors; Range extension; Power and energy meters; Megger and insulation tester; Wheatstone bridge, V-A and potentiometer methods; Murray and Varley loop tests; Maxwell, Anderson and Schering bridges; CRO; Synchroscope, frequency, TOD and digital meters; Sensors and transducers; Wires, cables, switches, fuses; Wiring accessories and ratings; Domestic and industrial wiring; IE rules, IS codes, circuits; Laws of illumination; Lighting schemes and calculations; Types of lamps"),
"IV": (16, "DC machine construction and windings; DC generator types and EMF equation; DC generator characteristics, OCC, critical values; Armature reaction and commutation; DC generator parallel operation; DC motor characteristics and torque; DC motor starters and speed control; DC losses, efficiency, design; Transformer construction and EMF equation; Transformer losses and efficiency; Instrument transformers and autotransformer; Three phase induction motor, slip, torque; Single phase induction motor; Induction motor starters and speed control; Alternator principle and characteristics; Alternator parallel operation and load sharing; Synchronous motor and excitation; FHP, shaded pole, universal motors; Stepper and reluctance motors"),
"V": (16, "PN junction and diodes; Transistors; Rectifiers, PIV, ripple, efficiency; Filters; Zener and IC regulators; Clippers and clampers; Amplifiers and feedback; Sinusoidal oscillators; Multivibrators and Schmitt trigger; Op-amps; Number systems and complements; Logic gates and K-map; Combinational circuits; Flip-flops, counters, shift registers"),
"VI": (16, "UJT, BJT, power diode, MOSFET, IGBT; DIAC, TRIAC, SCR; SCR two transistor model, triggering, commutation; Controlled rectifiers; Choppers and buck-boost regulators; Inverters and cycloconverters; Electric drives, four quadrant, motor selection; SMPS, UPS, servo stabiliser; 8085 microprocessor; 8051 microcontroller; AVR, PIC and PLC; Automation and control system components; Servomotors and synchros; ON-OFF, P, PI, PD, PID control; Distributed control systems"),
}
NAMES = {"I": "Basics and circuits", "II": "Power systems", "III": "Measurement and wiring", "IV": "Machines", "V": "Electronics", "VI": "Power electronics and control"}
TOPICS = {f"{m}: {t.strip()}": m for m, (_, s) in SYL.items() for t in s.split(";")}
def rows(f, n):
    p = next((p for p in (ROOT / "data" / f, ROOT / f) if p.exists()), None)
    if p is None:
        st.error(f"{f} is missing from your GitHub repository. Upload it next to app.py.")
        return []
    return [x for x in (l.split("|") for l in p.read_text(encoding="utf-8-sig").splitlines()) if len(x) == n and x[0] in SYL]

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
for q in DB.get("bank", []): Q.setdefault(q[2], q if len(q) > 8 else q + ["No worked solution was imported for this question."])

PAGES = ["Dashboard", "Syllabus", "Practice", "Mock exam", "Formulas", "Backup"]
if "page" not in st.session_state:
    st.session_state.page = DB.get("page") if DB.get("page") in PAGES else "Dashboard"
    st.session_state.mobile = DB.get("view") == "Mobile"
page = st.sidebar.radio("Go to", PAGES, key="page")
mobile = st.sidebar.toggle("Mobile view", key="mobile")
if DB.get("page") != page: put("page", page)
if DB.get("view") != ("Mobile" if mobile else "Desktop"): put("view", "Mobile" if mobile else "Desktop")
css = ".hero{background:linear-gradient(120deg,#0f766e,#2563eb);color:#fff;padding:18px;border-radius:16px;font-size:1.6rem;font-weight:700}.cal{width:100%;table-layout:fixed}.cal td{height:52px;font-size:.75rem;vertical-align:top}.cal .now{background:#99f6e4;color:#12282b}.stButton button{width:100%;min-height:46px;border-radius:12px;font-weight:600}h1{color:#0f766e}"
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

def ai(prompt, as_json=False, search=False):
    if not secret("GEMINI_API_KEY"):
        st.error("Add GEMINI_API_KEY in Streamlit Secrets."); return None
    try:
        from google import genai
        with st.spinner("Gemini is thinking..."):
            client = genai.Client(api_key=secret("GEMINI_API_KEY"), http_options={"api_version": "v1beta"})
            cfg = {"response_mime_type": "application/json"} if as_json else None
            if search: cfg = {"tools": [{"google_search": {}}]}
            names = [st.session_state.get("model") or secret("GEMINI_MODEL", "gemini-3.5-flash-lite"), "gemini-3.5-flash-lite", "gemini-3.5-flash"]
            tried, listed, errors = set(), False, []
            while names:
                name = names.pop(0)
                if name in tried: continue
                tried.add(name)
                try:
                    r = client.models.generate_content(model=name, contents=prompt, config=cfg)
                    st.session_state.model = name
                    links = []
                    try: links = [f"- [{c.web.title}]({c.web.uri})" for c in r.candidates[0].grounding_metadata.grounding_chunks]
                    except (AttributeError, TypeError, IndexError): pass
                    return r.text + ("\n\n**Sources**\n" + "\n".join(links[:6]) if links else "")
                except Exception as e:
                    if not any(c in str(e) for c in ("404", "429", "500", "503")): raise
                    errors.append((name, str(e)))
                    if "404" not in str(e): time.sleep(3)  # busy or rate limited: pause, then try another model
                if not listed:  # ask Google which models this key can use
                    listed = True
                    found = [m.name.split("/")[-1] for m in client.models.list() if "generateContent" in (m.supported_actions or [])]
                    found = [n for n in found if n.startswith("gemini") and "flash" in n and not n.startswith(("gemini-1", "gemini-2")) and not any(w in n for w in ("image", "tts", "live", "audio"))]
                    names += sorted(sorted(found, reverse=True), key=lambda n: "lite" not in n)[:5]
            real = [x for x in errors if "404" not in x[1]] or errors
            code = real[0][1]
            why = "You have hit a free limit (429)." if "429" in code else "Google's models are busy (503)." if "503" in code else "No model accepted the request."
            if search and "429" in code: why += " Web search may not be included in your free key. Use the official PSC page button."
            st.error(f"{why} Model {real[0][0]}: {code[:300]}")
    except Exception as e:
        st.error(f"Gemini request failed: {e}")

EXAM = "You are a tutor for the Kerala PSC KSEB Sub Engineer Electrical exam. Be exam oriented and accurate; say when unsure; never claim a question is from a past paper. "
today_s = str(date.today())

def gen(topics, level):
    raw = ai(EXAM + f"Write one {level} multiple choice question for each entry in this list of topics (a repeated topic needs a different question each time): {topics}. Return a JSON list of objects with keys topic (copied exactly), question, options (4 strings), answer (A, B, C or D), solution.", True)
    if not raw: return []
    try:
        return [[TOPICS[x["topic"]], x["topic"].split(": ", 1)[1], x["question"], *x["options"], x["answer"], x["solution"], level] for x in json.loads(raw) if x["topic"] in TOPICS and len(x["options"]) == 4 and x["answer"] in list("ABCD")]
    except (ValueError, KeyError, TypeError):
        st.error("Gemini sent an unreadable reply. Try again."); return []

def make_test(topics, level):
    new = gen(topics, level)
    if not new: return
    put("bank", DB.get("bank", []) + new)
    Q.update({q[2]: q for q in new}); start([q[2] for q in new]); st.rerun()

PSC_URL = "https://www.keralapsc.gov.in/sub-engineer-electrical-kseb"

def psc_check():
    r = ai(f"Today is {date.today()}. Search for the latest Kerala PSC notification, exam date, syllabus or ranked list news for Sub Engineer (Electrical) in KSEB. Prefer keralapsc.gov.in. Give dates and category numbers. Do not confuse it with LSGD Sub Engineer or Assistant Engineer. If there is no new notification, say so plainly.", search=True)
    if r: put("psc", {"d": str(date.today()), "text": r})

def paper(t, answers):
    out = [f"KSEB practice test, {t['date']}, {t['level']}" + (f", score {t['score']}/{t['total']}" if answers else "")]
    for i, x in enumerate(t["items"], 1):
        q = x["q"]
        out.append(f"\n{i}. {q[2]}\n" + "\n".join(f"   {l}. {o}" for l, o in zip("ABCD", q[3:7])))
        if answers: out.append(f"   Your answer: {'did not know' if x['p'] == '?' else x['p']}   Correct: {q[7]}\n   {q[8]}")
    return "\n".join(out)

def plain(s):
    for _ in range(3):
        s = re.sub(r"\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1)/(\2)", s)
        s = re.sub(r"\\sqrt\{([^{}]*)\}", r"√(\1)", s)
    words = dict(times="×", cdot="·", phi="φ", Phi="Φ", theta="θ", alpha="α", beta="β", gamma="γ", eta="η", rho="ρ", mu="μ", pi="π", omega="ω", Omega="Ω", tau="τ", Delta="Δ", sum="Σ", int="∫", approx="≈", le="≤", ge="≥", sqrt="√", propto="∝", infty="∞")
    s = re.sub(r"\\([A-Za-z]+)", lambda m: words.get(m[1], "" if m[1] in ("left", "right", "text", "mathrm") else m[1]), s)
    return re.sub(r"\$|\*\*|`|^#+ *", "", s, flags=re.M)

@st.cache_data(show_spinner=False)
def to_pdf(body):
    from fpdf import FPDF
    p = FPDF(); p.add_page()
    p.add_font("main", "", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    p.add_font("ml", "", "/usr/share/fonts/truetype/noto/NotoSansMalayalam-Regular.ttf")
    p.set_font("main", size=11); p.set_fallback_fonts(["ml"]); p.set_text_shaping(True)
    p.multi_cell(0, 6, plain(body), new_x="LMARGIN", new_y="NEXT")
    return bytes(p.output())

def dl(label, body, name, key=None):
    try:
        st.download_button(label + " (PDF)", to_pdf(body), name + ".pdf", "application/pdf", key=key)
    except Exception as e:
        st.warning(f"PDF could not be made ({e}). Text copy instead.")
        st.download_button(label + " (text)", body, name + ".txt", key=key)

def downloads(k, t):
    dl("⬇ Question paper", paper(t, False), f"paper-{k[2:]}", "p" + k)
    dl("⬇ My answers and solutions", paper(t, True), f"answers-{k[2:]}", "a" + k)

tests = sorted((k, v) for k, v in DB.items() if k.startswith("t:") and "items" in v)
logs = [v for k, v in DB.items() if k.startswith("log:")]

if page == "Dashboard":
    last = DB.get("psc_tried")
    if secret("GEMINI_API_KEY") and (DB.get("ver") != "4" or not last or (date.today() - date.fromisoformat(last)).days >= 7):
        put("ver", "4"); put("psc_tried", today_s); psc_check()
    with st.expander("📢 KSEB Sub Engineer notification", expanded=True):
        if st.button("🔍 Find the notification now"): psc_check()
        if DB.get("psc"): st.caption(f"AI web search on {DB['psc']['d']}. Confirm on the PSC site."); st.markdown(DB["psc"]["text"])
        st.link_button("Open the official PSC page", PSC_URL)
    st.markdown("<div class='hero'>⚡ Febin's road to rank 1</div>", unsafe_allow_html=True)
    for c, (l, v) in zip(cols(4), [("Streak 🔥", streak), ("XP ⭐", sum(10 if a["ok"] else 2 for a in A)), ("Syllabus", f"{len(done)/len(TOPICS):.0%}"), ("Accuracy", f"{sum(a['ok'] for a in A)/len(A):.0%}" if A else "-")]):
        c.metric(l, v)
    s = DB.get("session")
    if s and s["i"] < len(s["ids"]):
        st.button(f"▶ Resume question {s['i']+1}", type="primary", on_click=lambda: st.session_state.update(page="Practice"))

    st.subheader("🗓️ Study calendar")
    when = st.time_input("My daily study time", value=clock.fromisoformat(DB.get("when", "20:00:00")))
    if str(when) != DB.get("when"): put("when", str(when))
    mon = date.today() - timedelta(date.today().weekday())
    key = f"plan:{mon}"
    if key not in DB:
        left = (date.fromisoformat(DB["exam"]) - date.today()).days if DB.get("exam") else 182
        pending = sorted((t for t in TOPICS if t not in done), key=lambda t: -SYL[TOPICS[t]][0])
        n = -(-len(pending) // max(1, left // 7 - 6))
        put(key, {str(mon + timedelta(i)): pending[:n][i::6] for i in range(6)})
    plan = DB[key]
    html = "<table class='cal'><tr>" + "".join(f"<th>{d}</th>" for d in "Mon Tue Wed Thu Fri Sat Sun".split()) + "</tr>"
    for week in calendar.Calendar().monthdatescalendar(date.today().year, date.today().month):
        html += "<tr>"
        for d in week:
            mins = sum(x["min"] for x in logs if x["d"] == str(d))
            p = len(DB.get(f"plan:{d - timedelta(d.weekday())}", {}).get(str(d), []))
            html += f"<td class='{'now' if d == date.today() else ''}'>{d.day}<br>{f'📌{p} ' if p else ''}{f'✅{mins}m' if mins else ''}</td>"
        html += "</tr>"
    st.markdown(html + "</table>", unsafe_allow_html=True)
    st.caption(f"📌 planned topics, ✅ minutes you studied. Study time: {when:%I:%M %p}")
    st.write("**This week: plan and what you actually studied**")
    for i in range(7):
        d = str(mon + timedelta(i))
        got = [f"{x['topic']} ({x['min']} min)" for x in logs if x["d"] == d]
        with st.expander(f"{mon + timedelta(i):%a %d %b}{' (today)' if d == today_s else ''}"):
            st.write("Plan: " + ("; ".join(plan.get(d, [])) or "Revision"))
            st.write("Studied: " + ("; ".join(got) or "nothing logged"))
    with st.expander("➕ Add what I studied"):
        d = st.date_input("Date", value=date.today())
        m = st.selectbox("Module", list(SYL), format_func=lambda m: f"{m}: {NAMES[m]}", key="logm")
        t = st.selectbox("Topic", [t for t in TOPICS if TOPICS[t] == m] + ["Other"])
        other = st.text_input("If other, what did you study?")
        mins = st.number_input("Minutes", 5, 600, 30)
        if st.button("Save entry"):
            put(f"log:{time.time()}", {"d": str(d), "m": m, "topic": (other or "Other") if t == "Other" else t, "min": int(mins)}); st.rerun()

    st.subheader("📊 Progress by module")
    table = []
    for m in SYL:
        ids = [t for t in TOPICS if TOPICS[t] == m]; x = [a["ok"] for a in A if a["m"] == m]
        table.append({"Module": m, "Syllabus %": round(100 * sum(t in done for t in ids) / len(ids)), "Accuracy %": round(100 * sum(x) / len(x)) if x else None, "Minutes": sum(l["min"] for l in logs if l["m"] == m), "Answered": len(x)})
    df = pd.DataFrame(table).set_index("Module").astype({"Accuracy %": "float"})
    for c, col in zip(cols(3), ["Syllabus %", "Accuracy %", "Minutes"]):
        c.write(col); c.bar_chart(df[col], color="#0f766e")
    st.dataframe(df)
    for m, r in df[df["Answered"] >= 5].iterrows():
        v = r["Accuracy %"]
        (st.success if v >= 75 else st.warning if v >= 50 else st.error)(f"{NAMES[m]}: {'strong' if v >= 75 else 'improving' if v >= 50 else 'weak'} ({v:.0f}%)")

    st.subheader("🏁 Exam comparison")
    if tests:
        scores = [{"Test": f"{i+1}. {v['date']} {v['level']}", "Score %": round(100 * v["score"] / v["total"])} for i, (k, v) in enumerate(tests)]
        st.line_chart(pd.DataFrame(scores).set_index("Test"))
        if len(scores) > 1: st.metric("Latest test", f"{scores[-1]['Score %']}%", f"{scores[-1]['Score %'] - scores[-2]['Score %']} points")
        if st.button("🤖 Analyse my tests with AI"):
            info = [{"date": v["date"], "level": v["level"], "score": v["score"], "total": v["total"], "wrong": [x["q"][1] for x in v["items"] if x["p"] != x["q"][7]]} for k, v in tests[-5:]]
            r = ai(EXAM + f"Compare these tests, oldest first. Say what improved, what is weak, and what to study next: {info}")
            if r: put("analysis", r)
        if DB.get("analysis"): st.markdown(DB["analysis"])
        for k, v in reversed(tests):
            with st.expander(f"{v['date']}, {v['level']}: {v['score']}/{v['total']}"): downloads(k, v)
    else: st.info("Finish a test to see comparisons here.")
    exam = date.fromisoformat(DB["exam"]) if DB.get("exam") else None
    new = st.date_input("Exam date, once PSC announces it", value=exam)
    if new and new != exam: put("exam", str(new))

    st.subheader("📝 Mock exams and topic analysis")
    mocks = [v for k, v in tests if v.get("kind") == "mock"]
    if mocks:
        st.dataframe(pd.DataFrame([{"Date": v["date"], "Level": v["level"], "Score": v["score"], "Out of": v["total"], "Correct": sum(x["p"] == x["q"][7] for x in v["items"]), "Skipped": sum(x["p"] == "?" for x in v["items"])} for v in mocks]))
    else: st.info("No mock exams yet.")
    stat = {}
    for k, v in tests:
        for x in v["items"]: stat.setdefault(f"{x['q'][0]}: {x['q'][1]}", []).append(x["p"] == x["q"][7])
    if stat:
        acc = {t: round(100 * sum(v) / len(v)) for t, v in stat.items()}
        st.bar_chart(pd.Series(acc, name="Accuracy %").sort_values(), horizontal=True, color="#0f766e")
        for c, (title, names) in zip(cols(2), [("✅ Doing OK (70% or more)", [t for t in acc if acc[t] >= 70]), ("❗ Not OK yet", [t for t in acc if acc[t] < 70])]):
            c.write(f"**{title}**"); c.write("\n".join(f"- {t} ({len(stat[t])} asked)" for t in names) or "None yet")
        if st.button("🤖 What should I do properly? (AI graph and forecast)"):
            r = ai(EXAM + f"My topic accuracy (percent, number asked): { {t: (acc[t], len(stat[t])) for t in acc} }. Syllabus module marks: { {m: SYL[m][0] for m in SYL} }. Topics: {list(TOPICS)}. Return JSON with keys topics (list of 10 objects: topic, priority 1-100, reason) and forecast (short text on likely exam focus areas and my readiness, clearly an estimate, not a prediction of actual questions).", True)
            if r:
                try:
                    d = json.loads(r); put("priority", {"topics": [{"topic": str(x["topic"]), "priority": int(x["priority"]), "reason": str(x["reason"])} for x in d["topics"]], "forecast": str(d["forecast"])})
                except (ValueError, KeyError, TypeError): st.error("Gemini sent an unreadable reply. Try again.")
    if DB.get("priority"):
        pr = pd.DataFrame(DB["priority"]["topics"]).set_index("topic")
        st.write("**Study these properly**"); st.bar_chart(pr["priority"], horizontal=True, color="#dc2626"); st.dataframe(pr)
        st.info("Forecast (AI estimate): " + DB["priority"]["forecast"])

elif page == "Mock exam":
    st.title("📝 Mock exam, OMR style")
    M = DB.get("mock")
    if not M:
        level = st.radio("Difficulty", ["Easy", "Medium", "Hard", "Max difficulty"], horizontal=True)
        n = st.selectbox("Questions", [25, 50, 100])
        mins = st.number_input("Minutes (practice setting)", 10, 180, int(n * 0.9))
        st.caption("Questions follow the module marks. 100 questions takes four Gemini requests.")
        if st.button("Start mock exam", type="primary"):
            picks = []
            for m in SYL:
                pool, need = [t for t in TOPICS if TOPICS[t] == m], round(n * SYL[m][0] / 100)
                while need > 0:  # reuse topics once every topic has been picked
                    take = random.sample(pool, min(need, len(pool)))
                    picks += take; need -= len(take)
            qs = []
            for i in range(0, len(picks), 25):
                part = gen(picks[i:i + 25], level)
                if not part: break
                qs += part
            if qs: mins = max(10, round(mins * len(qs) / n)); put("mock", {"run": int(time.time()), "level": level, "q": qs, "ans": {}, "start": time.time(), "mins": int(mins)}); st.rerun()
        done_mocks = [(k, v) for k, v in tests if v.get("kind") == "mock"]
        if done_mocks:
            k, v = done_mocks[-1]
            st.success(f"Last mock: {v['score']} of {v['total']}. Full analysis is on the Dashboard."); downloads(k, v)
    else:
        end = M["start"] + M["mins"] * 60
        @st.fragment(run_every="1s")
        def countdown():
            left = max(0, int(end - time.time()))
            st.metric("Time left", f"{left // 60:02d}:{left % 60:02d}")
        countdown()
        qs, ans = M["q"], M["ans"]
        st.write("".join("⚫" if str(i) in ans else "⚪" for i in range(len(qs))))
        st.caption(f"{len(ans)} of {len(qs)} bubbled. Like real OMR, a bubble can be changed here but not cleared.")
        pg = st.selectbox("Sheet", list(range((len(qs) + 24) // 25)), format_func=lambda p: f"Questions {p*25+1} to {min(len(qs), p*25+25)}")
        for i in range(pg * 25, min(len(qs), pg * 25 + 25)):
            q = qs[i]
            st.markdown(f"**{i+1}. {q[2]}**  \n" + "  \n".join(f"({l}) {o}" for l, o in zip("ABCD", q[3:7])))
            have = ans.get(str(i))
            v = st.radio(f"Q{i+1}", list("ABCD"), index="ABCD".index(have) if have else None, horizontal=True, key=f"m{M['run']}_{i}", label_visibility="collapsed", disabled=time.time() > end)
            if v and v != have and time.time() <= end: ans[str(i)] = v; put("mock", M)
        sure = st.checkbox("I have finished. Submit my sheet.")
        if st.button("Submit OMR", type="primary", disabled=not sure):
            items = [{"q": q, "p": ans.get(str(i), "?")} for i, q in enumerate(qs)]
            right = sum(x["p"] == x["q"][7] for x in items); wrong = sum(x["p"] not in ("?", x["q"][7]) for x in items)
            put(f"t:{M['run']}", {"kind": "mock", "date": today_s, "level": M["level"], "score": round(right - wrong / 3, 2), "total": len(qs), "items": items})
            now = time.time()
            for i, x in enumerate(items):
                put(f"a:{now + i / 1000}", {"q": x["q"][2], "m": x["q"][0], "ok": x["p"] == x["q"][7], "d": today_s, "t": now})
            put("bank", DB.get("bank", []) + qs); put("mock", None); st.rerun()

elif page == "Syllabus":
    st.title("📚 Syllabus")
    m = st.selectbox("Module", list(SYL), format_func=lambda m: f"{m}: {NAMES[m]} ({SYL[m][0]} marks)")
    t = st.radio("Topics", [t for t in TOPICS if TOPICS[t] == m], format_func=lambda t: ("✅ " if t in done else "⬜ ") + t.split(": ", 1)[1])
    st.header(t.split(": ", 1)[1])
    v = st.checkbox("Completed", t in done, key="c" + t)
    if v != (t in done): put("p:" + t, {"on": today_s, "revs": 0} if v else None); st.rerun()
    if t in done:
        p = DB["p:" + t]
        if p["revs"] < 5 and date.fromisoformat(p["on"]) + timedelta([1, 7, 15, 30, 60][p["revs"]]) <= date.today():
            if st.button("🔁 Revision due: mark revised"): put("p:" + t, {**p, "revs": p["revs"] + 1}); st.rerun()
    lang = st.radio("Language", ["English", "Malayalam"], horizontal=True)
    kinds = {"Formulas": "List every exam formula for this topic with symbols and SI units, using $ LaTeX $.", "Smart revision": "Write a one page revision sheet: key points, formulas, traps, memory tips.", "Full notes": "Write full notes: concepts, derivations, formulas with units, worked numericals, likely question types."}
    for tab, (kind, ask) in zip(st.tabs(list(kinds)), kinds.items()):
        with tab:
            k = f"n3:{kind}:{lang}:{t}"
            if st.button(f"✨ Create {kind.lower()}", key="g" + kind):
                r = ai(EXAM + f"Topic: {t}. Language: {lang}. {ask}")
                if r: put(k, r)
            if DB.get(k):
                st.markdown(DB[k]); dl("⬇ Download", DB[k], f"{kind}-{lang}-{t[:40]}".replace("/", "-").replace(":", ""), "d" + kind)
    st.subheader("🙋 Ask your doubt")
    doubt = st.text_area("Type in English or Malayalam")
    if st.button("Clear my doubt") and doubt.strip():
        r = ai(EXAM + f"Topic: {t}. Answer in {lang}, step by step. Doubt: {doubt}")
        if r: put(f"doubt:{time.time()}", {"t": t, "q": doubt, "a": r})
    mine = [v for k, v in sorted(DB.items(), reverse=True) if k.startswith("doubt:") and v["t"] == t]
    for x in mine:
        with st.expander(x["q"][:80]): st.markdown(x["a"])
    if mine: dl("⬇ Download my doubts", "\n\n".join(f"Q: {x['q']}\n{x['a']}" for x in mine), "doubts")

elif page == "Practice":
    st.title("🎯 Practice and tests")
    s = DB.get("session")
    with st.expander("Start a new test", expanded=not s):
        m = st.selectbox("Module", ["All"] + list(SYL), format_func=lambda m: m if m == "All" else f"{m}: {NAMES[m]}")
        pool_t = [t for t in TOPICS if m in ("All", TOPICS[t])]
        one = st.selectbox("Topic", ["Cover all topics in turn"] + pool_t)
        level = st.radio("Level", ["Easy", "Medium", "Difficult"], horizontal=True)
        n = st.selectbox("Questions", [10, 5, 20])
        if st.button("✨ New AI test", type="primary"):
            seen = [q[1] for q in DB.get("bank", [])]
            picks = sorted(random.sample(pool_t, len(pool_t)), key=lambda t: seen.count(t.split(": ", 1)[1]))[:n]
            make_test(picks if one not in TOPICS else [one] * n, level)
        if st.button("Use saved questions (no AI)"):
            pool = [k for k, q in Q.items() if m in ("All", q[0]) and (q[9] if len(q) > 9 else "Easy") == level and (one not in TOPICS or q[1] == one.split(": ", 1)[1])]
            if pool: start(random.sample(pool, min(n, len(pool)))); st.rerun()
            else: st.info("No saved questions match. Create an AI test.")
    if s:
        ids, i = [k for k in s["ids"] if k in Q], s["i"]
        if i >= len(ids) and ids:
            tk = f"t:{s['run']}"
            if tk not in DB:
                items = [{"q": Q[k][:9], "p": s["ans"].get(k, "?")} for k in ids]
                right = sum(x["p"] == x["q"][7] for x in items); wrong = sum(x["p"] not in ("?", x["q"][7]) for x in items)
                put(tk, {"date": today_s, "level": (Q[ids[0]][9] if len(Q[ids[0]]) > 9 else "Easy"), "score": round(right - wrong / 3, 2), "total": len(ids), "items": items})
            t = DB[tk]
            st.success(f"Saved. Score {t['score']} of {t['total']} (one third negative, practice rule)")
            downloads(tk, t)
            missed = list(dict.fromkeys(f"{x['q'][0]}: {x['q'][1]}" for x in t["items"] if x["p"] != x["q"][7]))
            missed = [x for x in missed if x in TOPICS]
            if missed and st.button("🔁 Similar questions on my mistakes"): make_test(missed, t["level"])
        elif ids:
            q = Q[ids[i]]; k = q[2]; picked = s["ans"].get(k)
            st.progress(i / len(ids), f"Question {i+1} of {len(ids)}, {q[1]}")
            st.subheader(k)
            choice = None
            for letter, option in zip("ABCD", q[3:7]):
                mark = "" if not picked else " ✅" if letter == q[7] else " ❌" if letter == picked else ""
                if st.button(f"{letter}.  {option}{mark}", key=f"{s['run']}{i}{letter}", disabled=bool(picked)): choice = letter
            if not picked and st.button("💡 I don't know, show me how"): choice = "?"
            if choice:
                s["ans"][k] = choice; put("session", s); now = time.time()
                put(f"a:{now}", {"q": k, "m": q[0], "ok": choice == q[7], "d": today_s, "t": now}); st.rerun()
            if picked:
                (st.success if picked == q[7] else st.error)("Correct!" if picked == q[7] else f"Answer: {q[7]}")
                st.info("How to solve: " + q[8])
            note = st.text_area("Rough work", DB.get("w:" + k, ""), key=f"w{s['run']}{i}")
            if note != DB.get("w:" + k, ""): put("w:" + k, note)
            if picked and st.button("Next ➡", type="primary"): s["i"] += 1; put("session", s); st.rerun()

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
    c = st.file_uploader("Add questions (CSV, no header: module,topic,question,A,B,C,D,answer letter)", type="csv")
    if c and st.button("Import questions"):
        new = [r for r in csv.reader(io.StringIO(c.getvalue().decode("utf-8-sig"))) if len(r) == 8 and r[0] in SYL and r[7] in list("ABCD")]
        put("bank", DB.get("bank", []) + new); st.success(f"Imported {len(new)} questions")
