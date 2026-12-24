import streamlit as st
import sqlite3
import os
import hmac
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

load_dotenv()

# ---------------- CONFIGURATION ----------------

st.set_page_config(
    page_title="CRUISE AI",
    page_icon="🧠",
    layout="wide"
)

TZ = ZoneInfo("Asia/Kolkata")
DB = "cruise_ai.db"

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")

OPEN_TIME = time(10, 0)
CLOSE_TIME = time(22, 0)

# ---------------- DATABASE ----------------

def connect():
    return sqlite3.connect(DB)

def setup_database():
    conn = connect()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS server_settings (
            id INTEGER PRIMARY KEY,
            manually_closed INTEGER DEFAULT 0,
            reason TEXT DEFAULT '',
            reopen_at TEXT DEFAULT ''
        )
    """)

    conn.execute("""
        INSERT OR IGNORE INTO server_settings
        (id, manually_closed, reason, reopen_at)
        VALUES (1, 0, '', '')
    """)

    conn.commit()
    conn.close()

def get_settings():
    conn = connect()
    row = conn.execute("""
        SELECT manually_closed, reason, reopen_at
        FROM server_settings WHERE id=1
    """).fetchone()
    conn.close()

    return row

def save_settings(closed, reason="", reopen_at=""):
    conn = connect()
    conn.execute("""
        UPDATE server_settings
        SET manually_closed=?, reason=?, reopen_at=?
        WHERE id=1
    """, (int(closed), reason, reopen_at))
    conn.commit()
    conn.close()

setup_database()

# ---------------- TIME AND STATUS ----------------

def current_time():
    return datetime.now(TZ)

def get_server_status():
    now = current_time()
    closed, reason, reopen_at = get_settings()

    # Automatically reopen after the scheduled time
    if closed and reopen_at:
        try:
            reopening = datetime.fromisoformat(reopen_at)

            if now >= reopening:
                save_settings(False)
                closed, reason, reopen_at = get_settings()
        except ValueError:
            pass

    if closed:
        return False, reason, reopen_at, "Manual closure"

    if OPEN_TIME <= now.time() < CLOSE_TIME:
        return True, "", "", "Scheduled hours"

    return (
        False,
        "CRUISE AI is closed outside its regular operating hours.",
        "",
        "Scheduled closure"
    )

server_open, close_reason, reopen_at, status_type = (
    get_server_status()
)

# ---------------- DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background-color: #071426;
    color: white;
}
h1, h2, h3 {
    color: #00cfff !important;
}
[data-testid="stSidebar"] {
    background-color: #0b2038;
}
.stButton button {
    background-color: #00cfff;
    color: #071426;
    border-radius: 10px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

if os.path.exists("styles.css"):
    with open("styles.css", "r", encoding="utf-8") as f:
        st.markdown(
            f"<style>{f.read()}</style>",
            unsafe_allow_html=True
        )

# ---------------- HEADER ----------------

st.sidebar.title("🧠 CRUISE AI")
st.sidebar.caption("Your Intelligence. Your World.")

page = st.sidebar.radio(
    "Navigation",
    [
        "Home",
        "AI Chat",
        "Image Creator",
        "Study Help",
        "Help & Support",
        "Admin Control",
        "About"
    ]
)

st.markdown(
    "<h1 style='text-align:center'>🧠 CRUISE AI</h1>",
    unsafe_allow_html=True
)

st.markdown(
    "<p style='text-align:center'>"
    "Your Intelligence. Your World.</p>",
    unsafe_allow_html=True
)

st.divider()

# ---------------- ADMIN CONTROL ----------------

if page == "Admin Control":

    st.title("🔐 CRUISE AI Admin Control")

    if not ADMIN_PASSWORD:
        st.error(
            "Admin password is not configured. "
            "Please set ADMIN_PASSWORD in your .env file."
        )

    elif not st.session_state.get("admin_logged_in", False):

        st.subheader("Administrator Login")

        username = st.text_input("Admin username")
        password = st.text_input(
            "Admin password",
            type="password"
        )

        if st.button("Login as Admin"):

            valid_user = hmac.compare_digest(
                username,
                ADMIN_USERNAME
            )

            valid_password = hmac.compare_digest(
                password,
                ADMIN_PASSWORD
            )

            if valid_user and valid_password:
                st.session_state.admin_logged_in = True
                st.rerun()
            else:
                st.error("Incorrect username or password.")

    else:

        st.success("Administrator authenticated.")

        if st.button("Admin Logout"):
            st.session_state.admin_logged_in = False
            st.rerun()

        st.divider()
        st.subheader("🖥️ Server Management")

        closed, reason, reopen_at = get_settings()

        new_closed = st.toggle(
            "Manually CLOSE CRUISE AI",
            value=bool(closed)
        )

        if new_closed:

            st.warning("The server will be unavailable to visitors.")

            new_reason = st.text_area(
                "Reason for closure",
                value=reason,
                placeholder="Example: Server maintenance..."
            )

            default_date = current_time().date()
            default_time = (
                current_time() + timedelta(hours=1)
            ).time().replace(second=0, microsecond=0)

            if reopen_at:
                try:
                    old_reopening = datetime.fromisoformat(reopen_at)
                    default_date = old_reopening.date()
                    default_time = old_reopening.time()
                except ValueError:
                    pass

            reopen_date = st.date_input(
                "Expected reopening date",
                value=default_date
            )

            reopen_time = st.time_input(
                "Expected reopening time (IST)",
                value=default_time
            )

            if st.button("Save Closure Settings"):

                reopening = datetime.combine(
                    reopen_date,
                    reopen_time
                ).replace(tzinfo=TZ)

                if not new_reason.strip():
                    st.error("Please enter a closure reason.")

                elif reopening <= current_time():
                    st.error(
                        "Reopening time must be in the future."
                    )

                else:
                    save_settings(
                        True,
                        new_reason.strip(),
                        reopening.isoformat()
                    )

                    st.success("Server closure settings saved!")
                    st.rerun()

        else:

            st.info("The manual closure switch is OFF.")

            if st.button("Save and OPEN Server"):
                save_settings(False)
                st.success("Manual closure removed.")
                st.rerun()

        st.divider()
        st.subheader("Current Server Information")

        current_closed, current_reason, current_reopen = (
            get_settings()
        )

        if current_closed:
            st.error("SERVER: MANUALLY CLOSED")
            st.write("Reason:", current_reason)

            if current_reopen:
                reopening = datetime.fromisoformat(current_reopen)
                st.write(
                    "Expected reopening:",
                    reopening.strftime("%d %B %Y, %I:%M %p IST")
                )
        elif server_open:
            st.success("SERVER: OPEN")
        else:
            st.warning("SERVER: CLOSED (outside operating hours)")

# ---------------- PUBLIC PAGES ----------------

else:

    if not server_open:

        st.error("🔴 CRUISE AI IS CURRENTLY CLOSED")

        st.title("We'll Be Back Soon!")

        st.write(
            "Our normal operating hours are "
            "10:00 AM to 10:00 PM IST."
        )

        if status_type == "Manual closure":

            st.subheader("Why are we closed?")
            st.warning(close_reason)

            if reopen_at:
                reopening = datetime.fromisoformat(reopen_at)

                st.subheader("Expected reopening")

                st.info(
                    reopening.strftime(
                        "%d %B %Y at %I:%M %p IST"
                    )
                )

        else:
            st.info(close_reason)
            st.write("Please visit us during our operating hours.")

        st.caption(
            "Sometimes CRUISE AI may be temporarily closed "
            "for maintenance or technical issues."
        )

    else:

        st.sidebar.success("🟢 SERVER ONLINE")
        st.sidebar.caption("10 AM – 10 PM IST")

        if page == "Home":

            st.title("Welcome to CRUISE AI")

            st.subheader("Your All-in-One AI Assistant")

            st.success("🟢 CRUISE AI is online!")

            st.write(
                "Explore, learn, create and discover "
                "with your intelligent assistant."
            )

            st.divider()

            col1, col2 = st.columns(2)

            with col1:
                st.info("💬 AI Chat")
                st.write("Talk with your AI assistant.")

            with col2:
                st.info("🎨 Image Creator")
                st.write("Create pictures using AI.")

            col3, col4 = st.columns(2)

            with col3:
                st.info("📚 Study Help")
                st.write("Get help with your studies.")

            with col4:
                st.info("🎧 Help & Support")
                st.write("Contact our support team.")

        elif page == "AI Chat":

            st.title("💬 CRUISE AI Chat")

            message = st.text_area("Enter your message")

            if st.button("Send Message"):
                if message.strip():
                    st.info(
                        "AI connection will be added next."
                    )
                else:
                    st.warning("Enter a message.")

        elif page == "Image Creator":

            st.title("🎨 AI Image Creator")

            prompt = st.text_area(
                "Describe the image you want"
            )

            if st.button("Generate Image"):
                if prompt.strip():
                    st.info(
                        "Image generation will be connected next."
                    )
                else:
                    st.warning("Enter an image description.")

        elif page == "Study Help":

            st.title("📚 Study Help")

            question = st.text_area(
                "Enter your homework question"
            )

            if st.button("Get Answer"):
                if question.strip():
                    st.info(
                        "Study AI connection will be added next."
                    )
                else:
                    st.warning("Enter a question.")

        elif page == "Help & Support":

            st.title("🎧 Help & Support Centre")

            name = st.text_input("Your name")
            email = st.text_input("Your email")
            message = st.text_area("Your problem")

            if st.button("Submit Support Request"):
                if name and email and message:
                    st.success(
                        "Support ticket storage will be added next."
                    )
                else:
                    st.warning("Fill in all fields.")

        elif page == "About":

            st.title("About CRUISE AI")

            st.write(
                "CRUISE AI is an all-in-one AI assistant platform."
            )

            st.subheader("Your Intelligence. Your World.")

            st.write("Version 1.2")
            st.write("Operating hours: 10 AM – 10 PM IST")

# ---------------- FOOTER ----------------

st.divider()

st.markdown(
    "<p style='text-align:center;color:#00cfff;'>"
    "© 2026 CRUISE AI | Your Intelligence. Your World."
    "</p>",
    unsafe_allow_html=True
)