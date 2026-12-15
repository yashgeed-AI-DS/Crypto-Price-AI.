
import streamlit as st
import requests
import uuid
import os

# ---------------- CONFIGURATION ----------------

st.set_page_config(
    page_title="CryptoAI | Market Assistant",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_BASE = os.getenv(
    "BACKEND_URL",
    "https://crypto-price-ai-2rd3.onrender.com"
).rstrip("/")

# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background-color: #F7F8F5;
    color: #26352D;
}

header[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    padding-top: 2rem;
    max-width: 1150px;
}

section[data-testid="stSidebar"] {
    background-color: #EEF2EC;
    border-right: 1px solid #DFE6DC;
}

h1, h2, h3 {
    color: #263B30 !important;
}

.subtitle {
    color: #77847A;
    font-size: 14px;
}

.metric-card {
    background: #FFFFFF;
    border: 1px solid #E4EAE1;
    border-radius: 12px;
    padding: 18px;
    margin-bottom: 10px;
}

.metric-label {
    color: #7A887D;
    font-size: 13px;
}

.metric-value {
    color: #263B30;
    font-size: 23px;
    font-weight: 700;
    margin-top: 7px;
}

div.stButton > button {
    background-color: #466B52;
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    min-height: 42px;
}

div.stButton > button:hover {
    background-color: #35563F;
    color: white;
    border: none;
}

div[data-testid="stChatMessage"] {
    background-color: white;
    border: 1px solid #E6EBE3;
    border-radius: 12px;
    padding: 12px;
}

input, textarea {
    border-radius: 8px !important;
}

hr {
    border-color: #E3E9E0;
}

.footer {
    text-align: center;
    color: #89958A;
    font-size: 12px;
    padding: 25px 0;
}
</style>
""", unsafe_allow_html=True)


# ---------------- SESSION STATE ----------------

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []


# ---------------- API FUNCTIONS ----------------

def get_crypto_price(symbol, currency):

    response = requests.post(
        f"{API_BASE}/crypto-price",
        json={
            "symbol": symbol,
            "currency": currency,
            "session_id": st.session_state.session_id
        },
        timeout=90
    )

    response.raise_for_status()
    return response.json()


def ask_ai(question):

    response = requests.post(
        f"{API_BASE}/ask",
        json={
            "question": question,
            "session_id": st.session_state.session_id
        },
        timeout=90
    )

    response.raise_for_status()
    return response.json()


def clear_backend_history():

    response = requests.delete(
        f"{API_BASE}/history/{st.session_state.session_id}",
        timeout=20
    )

    response.raise_for_status()


# ---------------- SIDEBAR ----------------

with st.sidebar:

    st.markdown("## 📈 CryptoAI")
    st.caption("Your cryptocurrency assistant")

    st.divider()

    st.markdown("### Market Price")

    coin = st.selectbox(
        "Select cryptocurrency",
        ["BTC", "ETH", "DOGE", "SOL", "XRP", "BNB"]
    )

    currency = st.selectbox(
        "Select currency",
        ["USD", "INR"]
    )

    if st.button("Check Market Price", use_container_width=True):

        with st.spinner("Fetching market information..."):

            try:
                data = get_crypto_price(coin, currency)

                answer = data.get("answer", "No response received.")

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": f"**{coin} price in {currency}**\n\n{answer}"
                })

            except requests.exceptions.RequestException as e:
                st.error(f"Backend request failed: {e}")

            except Exception as e:
                st.error(f"Something went wrong: {e}")

    st.divider()

    st.markdown("### About")

    st.caption(
        "CryptoAI provides cryptocurrency price information "
        "and AI-powered market assistance."
    )

    if st.button("Clear Conversation", use_container_width=True):

        try:
            clear_backend_history()
            st.session_state.messages = []
            st.rerun()

        except requests.exceptions.RequestException as e:
            st.error(f"Could not clear history: {e}")


# ---------------- MAIN PAGE ----------------

st.markdown("# Crypto Market Assistant")

st.markdown(
    '<p class="subtitle">Track cryptocurrency prices and ask questions '
    'about the crypto market.</p>',
    unsafe_allow_html=True
)

st.write("")

# ---------------- TOP METRICS ----------------

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    <div class="metric-card">
        <div class="metric-label">Supported Assets</div>
        <div class="metric-value">06</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="metric-card">
        <div class="metric-label">Currencies</div>
        <div class="metric-value">02</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="metric-card">
        <div class="metric-label">Assistant</div>
        <div class="metric-value">Available</div>
    </div>
    """, unsafe_allow_html=True)


st.write("")
st.markdown("### AI Assistant")

st.caption("Ask questions about cryptocurrency prices and the crypto market.")

# ---------------- CHAT HISTORY ----------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# ---------------- CHAT INPUT ----------------

question = st.chat_input(
    "Ask something about cryptocurrency..."
)

if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):

        with st.spinner("Preparing your answer..."):

            try:

                data = ask_ai(question)

                answer = data.get(
                    "answer",
                    "No answer received."
                )

                st.markdown(answer)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })

            except requests.exceptions.HTTPError as e:

                detail = e.response.text if e.response is not None else str(e)

                st.error(f"Backend error: {detail}")

            except requests.exceptions.RequestException as e:

                st.error(f"Connection error: {e}")

            except Exception as e:

                st.error(f"Unexpected error: {e}")


# ---------------- FOOTER ----------------

st.markdown("""
<div class="footer">
    CryptoAI · Cryptocurrency Information Assistant
</div>
""", unsafe_allow_html=True)
