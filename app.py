import csv, io, json, math, random, time
from datetime import date, timedelta
import streamlit as st
from sqlalchemy import create_engine, text

st.set_page_config(page_title="KSEB Electrical Master", page_icon="⚡", layout="wide")

# Official syllabus, Cat. No. 553/2021 (keralapsc.gov.in), retrieved 29 Dec 2026
SYL = {
"I": (16, "Ohm's law; Kirchhoff's laws; Laws of resistance and temperature effect; Series and parallel circuits; Superposition theorem; Thevenin's theorem; Norton's theorem; Reciprocity theorem; Maximum power transfer; Single and three phase power; Energy consumption problems; Electrostatics laws and permittivity; Electric field, flux density and potential; Capacitor charging, discharging, combinations, energy; Coulomb's laws of magnetism and permeability; Magnetic circuits, MMF, reluctance, B-H curve; Faraday's laws, induced EMF; Inductor energy and electromagnet lifting power; Instrument classification and torques; MI and MC instruments; Measurement of power, energy, R, L, C, frequency, pf, phase; Conducting and semiconductor materials; Magnetic materials and insulators"),
"II": (20, "Power equations and power triangle; Power factor and correction; Energy and units; Generating stations and site selection; Tariffs and energy cost; Load, demand and diversity factors; Load curve; Interconnected systems; Line classification, conductors, insulators; Insulator failure and string efficiency; Supports and sag; Line parameters and transposition; Line losses, efficiency, regulation; Ferranti effect, corona, skin effect; Feeder, distributor, service mains; OH and UG distribution; UG cable laying; Relays; Circuit breakers; Protection schemes; Lightning arresters; Earthing and earth resistance values; Electrolysis; Electric welding; Electric heating; Traction, speed-time curves, specific energy; Electric braking; Solar energy; Wind energy"),
"III": (16, "Instrument working principles, torques, errors; Range extension; Power and energy meters; Megger and insulation tester; Wheatstone bridge, V-A and potentiometer methods; Murray and Varley loop tests; Maxwell, Anderson and Schering bridges; CRO; Synchroscope, frequency, TOD and digital meters; Sensors and transducers; Wires, cables, switches, fuses; Wiring accessories and ratings; Domestic and industrial wiring; IE rules, IS codes, circuits; Laws of illumination; Lighting schemes and calculations; Types of lamps"),
"IV": (16, "DC machine construction and windings; DC generator types and EMF equation; DC generator characteristics, OCC, critical values; Armature reaction and commutation; DC generator parallel operation; DC motor characteristics and torque; DC motor starters and speed control; DC losses, efficiency, design; Transformer construction and EMF equation; Transformer losses and efficiency; Instrument transformers and autotransformer; Three phase induction motor, slip, torque; Single phase induction motor; Induction motor starters and speed control; Alternator principle and characteristics; Alternator parallel operation and load sharing; Synchronous motor and excitation; FHP, shaded pole, universal motors; Stepper and reluctance motors"),
"V": (16, "PN junction and diodes; Transistors; Rectifiers, PIV, ripple, efficiency; Filters; Zener and IC regulators; Clippers and clampers; Amplifiers and feedback; Sinusoidal oscillators; Multivibrators and Schmitt trigger; Op-amps; Number systems and complements; Logic gates and K-map; Combinational circuits; Flip-flops, counters, shift registers"),
"VI": (16, "UJT, BJT, power diode, MOSFET, IGBT; DIAC, TRIAC, SCR; SCR two transistor model, triggering, commutation; Controlled rectifiers; Choppers and buck-boost regulators; Inverters and cycloconverters; Electric drives, four quadrant, motor selection; SMPS, UPS, servo stabiliser; 8085 microprocessor; 8051 microcontroller; AVR, PIC and PLC; Automation and control system components; Servomotors and synchros; ON-OFF, P, PI, PD, PID control; Distributed control systems"),
}
TOPICS = {f"{m}: {t.strip()}": (m, t.strip()) for m, (_, s) in SYL.items() for t in s.split(";")}
GAPS = [1, 7, 15, 30, 60]

def secret(k, d=None):
    try: return st.secrets.get(k, d)
    except Exception: return d

@st.cache_resource
def engine():
    e = create_engine(secret("DATABASE_URL", "sqlite:///kseb.db"), pool_pre_ping=True)
    with e.begin() as c:
        c.execute(text("CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT)"))
    return e

def put(k, v):
    with engine().begin() as c:
        c.execute(text("INSERT INTO kv VALUES (:k,:v) ON CONFLICT (k) DO UPDATE SET v=excluded.v"), {"k": k, "v": json.dumps(v)})

def load():
    with engine().connect() as c:
        return {k: json.loads(v) for k, v in c.execute(text("SELECT k, v FROM kv"))}

if secret("APP_PASSWORD") and st.session_state.get("pw") != secret("APP_PASSWORD"):
    st.text_input("Password", type="password", key="pw")
    st.stop()

DB = load()
view = st.sidebar.radio("View", ["Desktop", "Mobile"], index=["Desktop", "Mobile"].index(DB.get("view", "Desktop")))
if view != DB.get("view"): put("view", view)
mobile = view == "Mobile"
if mobile:
    st.markdown("<style>.block-container{max-width:420px;padding:3.5rem .8rem}.stButton button{width:100%;min-height:48px}</style>", unsafe_allow_html=True)
cols = lambda n: [st.container() for _ in range(n)] if mobile else st.columns(n)
page = st.sidebar.radio("Go to", ["Today", "Syllabus", "Week plan", "Practice", "Formulas", "AI notes", "Backup"])
if not secret("DATABASE_URL"):
    st.sidebar.warning("Using local SQLite. On Streamlit Cloud this can be erased, so set DATABASE_URL.")

done = {k[2:]: v for k, v in DB.items() if k.startswith("p:") and v}

def toggle(t):
    put("p:" + t, {"on": str(date.today()), "revs": 0} if st.session_state["c" + t] else None)

def exam_day():
    return date.fromisoformat(DB["exam"]) if DB.get("exam") else None

if page == "Today":
    st.title("Today")
    pct = len(done) / len(TOPICS)
    st.progress(pct, f"{len(done)} of {len(TOPICS)} topics completed ({pct:.0%})")
    for col, (m, (marks, _)) in zip(cols(6), SYL.items()):
        ids = [i for i in TOPICS if TOPICS[i][0] == m]
        col.metric(f"Module {m}, {marks} marks", f"{sum(i in done for i in ids)}/{len(ids)}")
    d = st.date_input("Exam date (leave empty until PSC announces it)", value=exam_day())
    if d != exam_day(): put("exam", str(d) if d else None); st.rerun()
    if d: st.metric("Days left", (d - date.today()).days)
    st.subheader("Revisions due")
    due = [(t, p) for t, p in done.items() if p["revs"] < 5 and date.fromisoformat(p["on"]) + timedelta(GAPS[p["revs"]]) <= date.today()]
    for t, p in due:
        if st.button(f"Revised: {t} (revision {p['revs']+1})", key="r" + t):
            put("p:" + t, {**p, "revs": p["revs"] + 1}); st.rerun()
    if not due: st.write("Nothing due today.")

elif page == "Syllabus":
    st.title("Syllabus")
    m = st.selectbox("Module", list(SYL), format_func=lambda m: f"Module {m} ({SYL[m][0]} marks)")
    for t, (tm, _) in TOPICS.items():
        if tm == m:
            st.checkbox(t.split(": ", 1)[1], value=t in done, key="c" + t, on_change=toggle, args=(t,))

elif page == "Week plan":
    st.title("This week")
    days = (exam_day() - date.today()).days if exam_day() else 182
    weeks = max(1, days // 7 - 6)  # last six weeks kept for revision and mocks
    pending = [t for t in TOPICS if t not in done]
    n = math.ceil(len(pending) / weeks)
    st.write(f"Finish {n} topics this week to cover the syllabus with about six weeks left for revision.")
    # higher-mark module first
    for i, t in enumerate(sorted(pending, key=lambda t: -SYL[TOPICS[t][0]][0])[:n]):
        st.checkbox(f"Day {i % 6 + 1}: {t}", key="c" + t, on_change=toggle, args=(t,))
    st.caption("Day 7: revision and a module test.")

elif page == "Practice":
    st.title("Practice test")
    seed = [["I","Resistance","4 Ω and 6 Ω in series give","2.4 Ω","10 Ω","24 Ω","2 Ω","B"],
            ["I","Resistance","6 Ω and 3 Ω in parallel give","9 Ω","4.5 Ω","2 Ω","18 Ω","C"],
            ["I","Capacitors","Energy in 100 µF charged to 200 V","2 J","4 J","0.02 J","1 J","A"],
            ["IV","Transformer","230 V, 1000 primary and 100 secondary turns: ideal secondary voltage","2300 V","230 V","2.3 V","23 V","D"],
            ["IV","Induction motor","4 pole, 50 Hz motor at 1440 rpm: slip","2%","4%","6%","5%","B"]]
    bank = seed + DB.get("bank", [])
    m = st.selectbox("Module", ["All"] + list(SYL))
    pool = [q for q in bank if m in ("All", q[0])]
    size = st.selectbox("Questions", [10, 20, 100])
    neg = st.number_input("Negative mark per wrong answer (practice setting)", 0.0, 1.0, 0.33)
    st.caption(f"{len(pool)} questions available. The five built-in ones are practice questions, not past PSC questions.")
    if st.button("Start new test") and pool:
        st.session_state.test = (random.sample(pool, min(size, len(pool))), time.time())
    if "test" in st.session_state:
        qs, start = st.session_state.test
        picks = []
        for i, q in enumerate(qs):
            st.markdown(f"**{i+1}. {q[2]}**  \nModule {q[0]}, {q[1]}")
            picks.append(st.radio("Answer", "ABCD", index=None, key=f"a{start}{i}", format_func=lambda x, q=q: q[3 + "ABCD".index(x)], label_visibility="collapsed"))
            k = "w:" + q[2]
            st.text_area("Rough work / personal calculations", DB.get(k, ""), key=k + str(start), on_change=lambda k=k, s=start: put(k, st.session_state[k + str(s)]))
        if st.button("Submit test"):
            right = sum(p == q[7] for p, q in zip(picks, qs))
            wrong = sum(p is not None and p != q[7] for p, q in zip(picks, qs))
            r = {"date": str(date.today()), "score": round(right - wrong * neg, 2), "of": len(qs), "minutes": round((time.time() - start) / 60, 1)}
            put(f"t:{start}", r); st.success(f"Score {r['score']} of {r['of']} in {r['minutes']} min")
            for p, q in zip(picks, qs):
                if p != q[7]: st.write(f"{q[2]}: correct answer is {q[3 + 'ABCD'.index(q[7])]}")
    st.subheader("Past results")
    st.dataframe([v for k, v in DB.items() if k.startswith("t:")])
    f = st.file_uploader("Add questions (CSV, no header: module,topic,question,A,B,C,D,answer letter)", type="csv")
    if f and st.button("Import questions"):
        rows = [r for r in csv.reader(io.StringIO(f.getvalue().decode("utf-8-sig"))) if len(r) == 8 and r[0] in SYL and r[7] in list("ABCD")]
        old = DB.get("bank", [])
        new = [r for r in rows if r not in old]
        put("bank", old + new); st.success(f"Imported {len(new)} questions")

elif page == "Formulas":
    st.title("Formulas")
    for name, eq in [("Ohm's law", "V=IR"), ("DC power", r"P=VI=I^2R=V^2/R"), ("Three phase power", r"P=\sqrt3\,V_LI_L\cos\phi"), ("Capacitor energy", r"W=\tfrac12CV^2"), ("Inductor energy", r"W=\tfrac12LI^2"), ("Transformer EMF", r"E=4.44fN\Phi_m"), ("DC generator EMF", r"E=\frac{P\Phi ZN}{60A}"), ("Synchronous speed", r"N_s=120f/P"), ("Slip", r"s=(N_s-N)/N_s"), ("Load factor", r"\text{average demand}/\text{maximum demand}"), ("Diversity factor", r"\sum\text{individual max demands}/\text{system max demand}")]:
        st.write(name); st.latex(eq)

elif page == "AI notes":
    st.title("AI notes")
    t = st.selectbox("Topic", list(TOPICS))
    lang = st.radio("Language", ["English", "Malayalam"], horizontal=True)
    k = f"n:{lang}:{t}"
    if st.button("Generate or regenerate"):
        if not (secret("GEMINI_API_KEY") and secret("GEMINI_MODEL")):
            st.error("Add GEMINI_API_KEY and GEMINI_MODEL to Streamlit Secrets.")
        else:
            try:
                from google import genai
                with st.spinner("Writing notes"):
                    r = genai.Client(api_key=secret("GEMINI_API_KEY")).models.generate_content(model=secret("GEMINI_MODEL"), contents=f"Notes in {lang} for Kerala PSC KSEB Sub Engineer Electrical, topic: {t}. Explanation, formulas with SI units, one worked example, quick revision, 5 MCQs with answers. State assumptions. Never present questions as past PSC questions.")
                DB[k] = r.text; put(k, r.text)
            except Exception as e:
                st.error(f"Gemini request failed: {e}")
    if DB.get(k):
        st.caption("AI generated. Check formulas against a textbook.")
        st.markdown(DB[k]); st.download_button("Download notes", DB[k], "notes.md")

else:
    st.title("Backup")
    st.download_button("Download backup", json.dumps(DB, ensure_ascii=False), f"kseb-{date.today()}.json")
    f = st.file_uploader("Restore from backup", type="json")
    if f and st.button("Restore"):
        for k, v in json.load(f).items(): put(k, v)
        st.success("Restored")
