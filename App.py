import base64, logging, os, re, secrets, shutil, sqlite3, time
from contextlib import closing
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from auth import gate
from search import KB, kb_path, mask

load_dotenv()
logging.basicConfig(filename="chat.log", format="%(asctime)s %(message)s", level=logging.INFO)
st.set_page_config(page_title="License Sahulat", page_icon="🚗", layout="centered")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;800&family=Noto+Nastaliq+Urdu&display=swap');
@keyframes flow{50%{background-position:100% 50%}}
@keyframes road{to{background-position:-60px 0}}
@keyframes drive{from{left:-12%}to{left:104%}}
@keyframes rise{from{opacity:0;transform:translateY(18px)}}
@keyframes float{50%{transform:translateY(-6px)}}
.stApp{background:radial-gradient(circle at 20% 20%,#ffe9c2 0 12%,transparent 35%),radial-gradient(circle at 80% 40%,#ffdccb 0 10%,transparent 32%),radial-gradient(circle at 40% 85%,#e4f0d4 0 12%,transparent 36%),#fff8ea;background-size:160% 160%;animation:cream 14s ease-in-out infinite alternate}
@keyframes cream{to{background-position:100% 60%,0% 100%,80% 0%,0 0}}
.hero{position:relative}
.logo{position:absolute;top:10px;right:10px;width:58px;height:58px;border-radius:50%;border:3px solid #fff3d6;object-fit:cover;box-shadow:0 4px 12px rgba(0,0,0,.3)}
.stApp,.stApp p,.stApp label,.stApp h2,.stApp h3,[data-testid="stMetricValue"]{color:#33244f}
.stApp p,.stApp h2,.stApp h3,.stApp button{font-family:Poppins,'Noto Nastaliq Urdu',sans-serif}
header[data-testid="stHeader"],[data-testid="stBottom"]>div{background:transparent}
[data-testid="stSidebar"]{background:rgba(255,255,255,.65);backdrop-filter:blur(12px)}
.gov{text-align:center;font:800 1rem Poppins,sans-serif;letter-spacing:.08em;color:#33244f;background:rgba(255,255,255,.7);border-radius:30px;padding:8px;margin-bottom:12px}
.gov small{display:block;font-weight:400;font-size:.7rem;letter-spacing:0}
.hero{text-align:center;border-radius:26px;padding:26px 20px 8px;margin-bottom:16px;background:linear-gradient(160deg,#2b1b54,#6d3fa9,#e66a9b,#ffb38a);box-shadow:0 14px 30px rgba(109,63,169,.35);animation:float 5s ease-in-out infinite}
.stApp .hero h1{font:800 2.3rem Poppins,sans-serif;color:#fff;margin:0;padding:0;text-shadow:0 0 18px rgba(255,255,255,.6)}
.stApp .hero p{color:#fff}
.road{position:relative;height:34px;overflow:hidden}
.road::after{content:"";position:absolute;left:0;right:0;bottom:2px;height:4px;background:repeating-linear-gradient(90deg,#fff 0 30px,transparent 30px 60px);animation:road .8s linear infinite}
.car{position:absolute;bottom:3px;font-size:1.9rem;animation:drive 6s linear infinite}
.car i{display:inline-block;font-style:normal;transform:scaleX(-1)}
[data-testid="stMetric"],[data-testid="stChatMessage"],[data-testid="stExpander"]{background:rgba(255,255,255,.7);border-radius:20px;padding:12px;box-shadow:0 6px 18px rgba(109,63,169,.15)}
[data-testid="stChatMessage"]{animation:rise .5s ease}
.stApp .stButton button{width:100%;background:rgba(255,255,255,.85);color:#33244f;border:0;border-radius:18px;box-shadow:0 4px 12px rgba(109,63,169,.18);transition:.25s}
.stApp .stButton button:hover{background:linear-gradient(90deg,#7b4bc0,#e66a9b);transform:translateY(-4px) scale(1.03)}
.stApp .stButton button:hover p{color:#fff}
[data-testid="stChatInput"] div,[data-testid="stChatInput"] textarea{background:#fff;color:#33244f}
@media (prefers-reduced-motion:reduce){*,*::after{animation:none!important;transition:none!important}}
.stApp{background:radial-gradient(circle at 20% 20%,#cfeedb 0 12%,transparent 35%),radial-gradient(circle at 80% 40%,#e3f4c8 0 10%,transparent 32%),radial-gradient(circle at 40% 85%,#c9ece2 0 12%,transparent 36%),#f4fbf3;background-size:160% 160%}
.hero{background:linear-gradient(120deg,#06402A,#0B5D3B,#12905A,#0B5D3B);background-size:300% 300%;animation:flow 8s ease infinite;padding:30px 140px 8px;box-shadow:0 14px 30px rgba(11,93,59,.35)}
.logo{width:120px;height:auto;border-radius:16px;border:3px solid #fff;top:12px;right:12px}
.stApp .stButton button:hover{background:linear-gradient(90deg,#0B5D3B,#12905A)}
@media (max-width:700px){.hero{padding:14px 14px 8px}.logo{position:static;display:block;margin:0 0 8px auto;width:100px}}
.gov{font-size:1.8rem;padding:14px}
.gov small{font-size:.8rem}
@media (max-width:700px){.gov{font-size:1.2rem}}
[data-testid="stTextInput"] input{background:#fff;color:#06402A}
[data-testid="stTextInput"] div[data-baseweb="input"]{border:1px solid #0B5D3B}
@keyframes pop{from{opacity:0;transform:scale(.85)}}
@keyframes up{0%{transform:translateY(0);opacity:0}15%{opacity:.5}100%{transform:translateY(-105vh) rotate(25deg);opacity:0}}
[data-testid="stMetric"]{animation:pop .6s ease;transition:.3s}
[data-testid="stMetric"]:hover,[data-testid="stChatMessage"]:hover,[data-testid="stExpander"]:hover{transform:translateY(-6px);box-shadow:0 12px 26px rgba(11,93,59,.3)}
[data-testid="stExpander"],[data-testid="stChatMessage"]{transition:.3s}
.hero{transition:box-shadow .3s}
.hero:hover{box-shadow:0 0 30px rgba(18,144,90,.7)}
.logo{transition:transform .35s}
.logo:hover{transform:scale(1.12) rotate(-3deg)}
.gov{transition:letter-spacing .3s}
.gov:hover{letter-spacing:.16em}
.fly{position:fixed;bottom:-40px;font-size:1.6rem;pointer-events:none;opacity:0;animation:up 14s linear infinite}
@media (prefers-reduced-motion:reduce){*,*::after{animation:none!important;transition:none!important}}
</style>""", unsafe_allow_html=True)

@st.cache_resource(show_spinner="Loading official records...")
def load(path, modified):
    return KB(path)

path = kb_path()
kb = load(path, os.path.getmtime(path))

def secret(name):
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, "")

def source(i, score=None):
    r = kb.df.iloc[i]
    official = ".gov.pk" in r.source_url or "punjabpolice" in r.source_url
    badge = ":green[✔ Official]" if official else ":orange[Unofficial source]"
    extra = f" · score {score:.2f}" if score is not None else ""
    st.caption(f"{badge} · [{r.id}] {r.title} · updated {r.last_updated}{extra}")
    if r.source_url.startswith("http"):
        if official:
            st.caption(r.source_url)
        else:
            st.code(r.source_url, language=None)

def show(res):
    if res["msg"]:
        st.warning(res["msg"])
        return
    pair = res["conflict"]
    if pair:
        st.error("⚠️ Sources disagree. The preferred one is shown first. Please confirm on DLIMS.")
    for i in pair or [res["best"]]:
        with st.container(border=True):
            st.markdown(kb.df.iloc[i].text.replace("$", "\\$"))
            source(i)
    with st.expander("Top 3 sources and scores"):
        for s, i in res["hits"]:
            source(i, s)
            st.progress(min(max(s, 0.0), 1.0))

def session_id():  # private random id in the page address, so refresh keeps the chat
    sid = st.query_params.get("sid", "")
    if not re.fullmatch(r"[0-9a-f]{32}", sid):
        sid = secrets.token_hex(16)
        st.query_params["sid"] = sid
    return sid

def db(sql, args=()):  # SQLite database; "?" parameters block SQL injection
    with closing(sqlite3.connect("sahulat.db")) as con, con:
        con.execute("CREATE TABLE IF NOT EXISTS chats (id INTEGER PRIMARY KEY, sid TEXT, question TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP)")
        return con.execute(sql, args).fetchall()

def load_history():
    rows = db("SELECT question FROM chats WHERE sid=? ORDER BY id DESC LIMIT 30", (session_id(),))
    return [(q, kb.answer(q.replace("[CNIC]", "00000-0000000-0"))) for (q,) in reversed(rows)]

def clear_history():
    st.session_state.history.clear()
    db("DELETE FROM chats WHERE sid=?", (session_id(),))

def ask(q):
    now = time.time()
    times = [t for t in st.session_state.get("times", []) if now - t < 60]
    if len(times) >= 10:
        st.session_state.limited = True
        return
    st.session_state.times = times + [now]
    try:
        res = kb.answer(q)
    except Exception:
        logging.exception("error")
        res = {"msg": "Something went wrong. Please try again.", "hits": []}
    logging.info("Q: %s", mask(q))
    st.session_state.history.append((mask(q), res))
    db("INSERT INTO chats (sid, question) VALUES (?, ?)", (session_id(), mask(q)))

if "history" not in st.session_state:
    st.session_state.history = load_history()
history = st.session_state.history

logo = ""
here = os.path.dirname(os.path.abspath(__file__))
pics = sorted(f for f in os.listdir(here) if f.lower().startswith("logo") and f.lower().endswith((".png", ".jpg", ".jpeg")))
if pics:
    with open(os.path.join(here, pics[0]), "rb") as f:
        logo = f'<img class="logo" alt="logo" src="data:image/png;base64,{base64.b64encode(f.read()).decode()}">'
else:
    st.sidebar.warning("logo.png not found next to app.py")
st.markdown('<div class="hero">' + logo + '<h1>✨ License Sahulat ✨</h1><p>Your Punjab driving licence guide in English, اردو and Roman Urdu</p><div class="road"><div class="car"><i>🚗</i></div></div></div>', unsafe_allow_html=True)

st.markdown("".join(f'<span class="fly" style="left:{x}%;animation-delay:{d}s">{e}</span>' for e, x, d in [("🚗", 3, 0), ("🏍️", 94, 4), ("🚦", 8, 8), ("🪪", 90, 11)]), unsafe_allow_html=True)

gate(secret)

with st.sidebar:
    st.header("🚦 License Sahulat")
    page = st.radio("Page", ["Chat", "Admin"] if st.session_state.role == "admin" else ["Chat"], horizontal=True)
    st.button("🚪 Log out", on_click=lambda: (st.session_state.pop("history", None), st.session_state.update(role=None)))
    st.subheader("Common questions")
    for q in ["How do I get a driving licence?", "learner permit ke liye kya documents chahiye",
              "What is the fee for a motorcycle licence?", "How much is the learner permit fee?",
              "لائسنس کے بغیر گاڑی چلانے پر کتنا جرمانہ ہے؟"]:
        st.button(q, on_click=ask, args=(q,), icon="💬")
    st.button("🗑 Clear chat", on_click=clear_history)
    st.caption("Never share your CNIC or pay agents. Confirm on dlims.punjab.gov.pk")

st.markdown('<div class="gov">🏛️ GOVERNMENT OF PUNJAB<small>Licence information guide · Student hackathon project, not an official website</small></div>', unsafe_allow_html=True)
m1, m2, m3 = st.columns(3)
m1.metric("📚 Verified passages", len(kb.df))
m2.metric("🛡️ Unsafe blocked", len(kb.blocked))
m3.metric("🌐 Languages", 3)
if page == "Chat":
    chips = [("🪪 Learner", "How do I get a learner permit?"), ("💰 Fees", "What is the fee for a motorcycle licence?"),
             ("📝 Tests", "What is the e-sign test?"), ("🔄 Renewal", "How do I renew my licence?"),
             ("🚨 Fines", "What is the fine for driving without a licence?")]
    for col, (label, question) in zip(st.columns(len(chips)), chips):
        col.button(label, key="chip" + label, on_click=ask, args=(question,))

if page == "Admin" and st.session_state.role == "admin":
    edited = st.data_editor(pd.read_csv(path).fillna(""), num_rows="dynamic")
    with st.expander("🗄️ Saved questions (database)"):
        st.dataframe(pd.DataFrame(db("SELECT at, question FROM chats ORDER BY id DESC LIMIT 100"), columns=["time (UTC)", "question"]))
    if st.button("Save changes"):
        if edited[["id", "title", "text", "source_url"]].fillna("").eq("").any().any() or edited.id.duplicated().any():
            st.error("Every row needs a unique id, title, text and source link.")
        else:
            shutil.copy(path, path + ".bak")
            # stop spreadsheet formula injection
            edited = edited.map(lambda v: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "@")) else v)
            edited.to_csv(path, index=False)
            logging.info("admin saved knowledge base")
            st.success("Saved (backup created)")
            st.rerun()
else:
    typed = st.chat_input("Apna sawal likhein / Ask your question", max_chars=500)
    if typed:
        with st.spinner("🔎 Searching official records..."):
            ask(typed)
    if st.session_state.pop("limited", False):
        st.error("Too many questions. Please wait a minute.")
    if not history:
        st.info("Assalam o Alaikum! Ask about fees, documents, tests, renewal or fines, or pick a question from the sidebar.")
    for q, res in history:
        st.chat_message("user").text(q)
        with st.chat_message("assistant"):
            if re.search(r"agent|easypaisa|jazzcash|without test|bina test|\botp\b", q, re.I):
                st.error("🚨 Scam alert: never pay agents or share codes. Use only official offices and DLIMS.")
            show(res)
