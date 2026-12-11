"""Login: hashed-time compare, lockout, optional 2FA (Google Authenticator), audit log."""
import base64, hashlib, hmac, logging, struct, time
import streamlit as st

@st.cache_resource
def attempts():  # shared by all sessions, so refreshing the page does not reset the lockout
    return {"fails": 0, "until": 0.0}

def totp(secret, t):
    key = base64.b32decode(secret.replace(" ", "").upper())
    h = hmac.new(key, struct.pack(">Q", int(t // 30)), hashlib.sha1).digest()
    o = h[-1] & 15
    return f"{(struct.unpack('>I', h[o:o + 4])[0] & 0x7fffffff) % 1000000:06d}"

def same(a, b):
    return hmac.compare_digest(a.encode(), b.encode())

def gate(secret):
    s = st.session_state
    if s.get("role") == "admin" and time.time() - s.get("seen", 0) > 600:
        s.role = None
        st.info("Session expired. Please log in again.")
    s.seen = time.time()
    if s.get("role"):
        return
    otp_key = secret("ADMIN_TOTP_SECRET")
    with st.container(border=True):
        st.subheader("🔐 Secure sign in")
        user = st.text_input("Username", max_chars=30)
        pw = st.text_input("Password", type="password", max_chars=64)
        code = st.text_input("6-digit authenticator code", max_chars=6) if otp_key else ""
        login = st.button("🔑 Admin login")
        guest = st.button("👤 Continue as guest (chat only)")
    if guest:
        s.role = "guest"
        st.rerun()
    if login:
        a, now = attempts(), time.time()
        if now < a["until"]:
            st.error(f"Locked. Try again in {int(a['until'] - now)} seconds.")
        else:
            real = secret("ADMIN_PASSWORD")
            ok = bool(real) and same(user, secret("ADMIN_USER") or "admin") and same(pw, real)
            if ok and otp_key:
                ok = any(same(code, totp(otp_key, now + d)) for d in (-30, 0, 30))
            logging.info("admin login %s", "success" if ok else "FAILED")
            if ok:
                a["fails"], s.role = 0, "admin"
                st.rerun()
            a["fails"] += 1
            left = 3 - a["fails"]
            if left <= 0:
                a["fails"], a["until"] = 0, now + 300
            st.error(f"Login failed. Attempts left: {left}" if left > 0 else "3 wrong attempts. Locked for 5 minutes.")
    a = attempts()
    st.caption("🔒 Login locked for 5 minutes" if time.time() < a["until"] else f"🛡️ Login attempts left: {3 - a['fails']} of 3")
    st.stop()
