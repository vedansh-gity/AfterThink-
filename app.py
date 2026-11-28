import os
import json
from pathlib import Path


import streamlit as st
import google.generativeai as genai
from dotenv import load_dotenv


# ------------------------------------------------------------
# 🌙 DARK MODE: put the included config.toml inside a folder named
# ".streamlit" next to this file, so Streamlit is always dark.
# (The CSS below also keeps the page dark.)
# ------------------------------------------------------------

# APP TITLE
st.set_page_config(
    page_title="AFTERTHINK AI",
    page_icon="🛡️"
)


# ------------------------------------------------------------
# 🔑 LOAD API KEY FROM .env FILE
# The .env file must be in the SAME folder as this Python file
# and contain a line like:  GOOGLE_API_KEY=your-key-here
# ------------------------------------------------------------
ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)


API_KEY = (
    os.getenv("GOOGLE_API_KEY")
    or os.getenv("GEMINI_API_KEY")
    or ""
).strip().strip('"').strip("'")


# Gemini model name (optional: add MODEL_NAME=... to .env to change it)
MODEL_NAME = os.getenv("MODEL_NAME", "gemini-3.5-flash-lite").strip()


# ------------------------------------------------------------
# SIDEBAR FILTERS
# ------------------------------------------------------------
st.sidebar.header("🎛️ Filters")


theme = st.sidebar.selectbox(
    "Gradient theme",
    ["Aurora", "Sunset", "Ocean", "Midnight",
     "Cyberpunk", "Emerald", "Galaxy", "Fire", "Candy Night"]
)


visual_filter = st.sidebar.selectbox(
    "Visual filter",
    ["None", "Soft glow", "Dreamy (hue shift)", "Calm (muted)", "Vivid"]
)


blur_cards = st.sidebar.checkbox("Frosted-glass cards (blur filter)", value=True)


st.sidebar.markdown("---")
st.sidebar.subheader("🔐 Digital DNA scan filter")


ALL_CATEGORIES = {
    "Passwords & codes": ["password", "otp", "pin"],
    "Contact details": ["phone number", "address", "email"],
    "School / place": ["school", "location", "college"],
}


selected_categories = st.sidebar.multiselect(
    "What should we look for?",
    list(ALL_CATEGORIES.keys()),
    default=list(ALL_CATEGORIES.keys())
)


# ------------------------------------------------------------
# GOOGLE GENERATIVE AI (GEMINI) SETUP
# ------------------------------------------------------------
st.sidebar.markdown("---")
st.sidebar.subheader("🤖 AI settings")


api_key = API_KEY
key_is_set = bool(api_key)


if key_is_set:
    st.sidebar.success("AI mode on ✨ (key loaded from .env)")
else:
    if not ENV_PATH.exists():
        st.sidebar.warning(
            "No .env file found next to this script. "
            "The app uses simple keyword mode."
        )
    else:
        st.sidebar.warning(
            "A .env file was found, but it has no GOOGLE_API_KEY line. "
            "The app uses simple keyword mode."
        )


SYSTEM_PROMPT = (
    "You are AFTERTHINK AI, a warm, calm digital safety and emotional "
    "well-being companion for teens and young people. Be supportive, "
    "non-judgmental and practical. Never shame the user. Encourage "
    "boundaries, pausing before acting, and talking to a trusted adult. "
    "If the situation suggests serious danger, harassment, blackmail or "
    "self-harm, clearly encourage contacting a trusted adult or local "
    "emergency or helpline services. Give possibilities, never certainties. "
    "Keep answers short and easy to read."
)


# ------------------------------------------------------------
# 🤖 KAI (chatbot) SETTINGS
# ------------------------------------------------------------
KAI_PROMPT = (
    "You are Kai, a friendly, calm AI buddy inside the AFTERTHINK AI "
    "website. You help kids and teens stay safe online: cyberbullying, "
    "scams, passwords, privacy, peer pressure, and feeling left out or "
    "upset. You are an AI, not a doctor or therapist; say so if asked. "
    "Use simple, kind English and short sentences that a 10-year-old can "
    "understand. First listen and say you understand. Never blame or shame. "
    "Give 1 or 2 small, safe ideas at a time (pause, do not reply, block "
    "and report, save a screenshot, talk to a trusted adult, say no "
    "politely). Ask only one gentle question at a time. Use a few emojis. "
    "If someone talks about being in danger, being hurt, blackmail, or "
    "hurting themselves, stay calm, say they matter, and clearly ask them "
    "to tell a trusted adult or a local helpline right now. Never ask for "
    "private info like passwords, address or school name. Keep replies "
    "under 120 words."
)

KAI_GREETING = "Hi, I'm Kai! 🤖💜 What is on your mind today?"

KAI_STARTERS = [
    "Someone sent me a mean message",
    "A friend asked for my password",
    "I feel left out online",
    "Is this link safe to click?",
]

KAI_CRISIS_WORDS = [
    "hurt myself", "kill myself", "want to die", "suicide",
    "end my life", "cut myself", "no reason to live", "blackmail",
]




def get_model():
    if not key_is_set:
        return None
    genai.configure(api_key=api_key)
    return genai.GenerativeModel(
        model_name=MODEL_NAME,
        system_instruction=SYSTEM_PROMPT
    )




def ask_ai(prompt, as_json=False):
    """Send a prompt to Gemini. Returns text, or None if AI is unavailable."""
    model = get_model()
    if model is None:
        return None
    try:
        config = {"temperature": 0.7}
        if as_json:
            config["response_mime_type"] = "application/json"
        with st.spinner("AFTERTHINK AI is thinking..."):
            response = model.generate_content(prompt, generation_config=config)
        return response.text
    except Exception as error:
        st.warning(
            "AI is unavailable right now, so keyword mode was used instead. "
            f"({type(error).__name__})"
        )
        return None




def ask_ai_json(prompt):
    """Like ask_ai, but parses a JSON reply. Returns a dict or None."""
    text = ask_ai(prompt, as_json=True)
    if text is None:
        return None
    try:
        cleaned = text.strip().removeprefix("json").removesuffix("").strip()
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except Exception:
        return None




def ask_kai(history):
    """Send the whole chat to Gemini so Kai remembers the conversation.
    Returns Kai's reply as text, or None if something went wrong."""
    if not key_is_set:
        return None
    try:
        genai.configure(api_key=api_key)
        kai_model = genai.GenerativeModel(
            model_name=MODEL_NAME,
            system_instruction=KAI_PROMPT
        )
        past = [
            {
                "role": "user" if m["role"] == "user" else "model",
                "parts": [m["content"]],
            }
            for m in history[:-1]
        ]
        chat = kai_model.start_chat(history=past)
        with st.spinner("Kai is typing..."):
            response = chat.send_message(
                history[-1]["content"],
                generation_config={"temperature": 0.8}
            )
        return response.text
    except Exception as error:
        st.warning(f"Kai had a problem. ({type(error).__name__})")
        return None




def to_text(value):
    """Turn anything the AI returns (text, dict, list) into plain text."""
    if value is None:
        return ""
    if isinstance(value, dict):
        return " ".join(to_text(v) for v in value.values())
    if isinstance(value, list):
        return "; ".join(to_text(v) for v in value)
    return str(value)




def to_percent(value):
    """Safely turn the AI's risk value into a 0-100 number."""
    try:
        number = float(str(value).replace("%", "").strip())
    except Exception:
        return 0
    return max(0, min(int(number), 100))




# ------------------------------------------------------------
# GRADIENT THEMES + CSS FILTERS
# ------------------------------------------------------------
THEMES = {
    "Aurora":   ("#1e1b4b", "#6d28d9", "#ec4899"),
    "Sunset":   ("#7c2d12", "#ea580c", "#f472b6"),
    "Ocean":    ("#0c4a6e", "#0891b2", "#34d399"),
    "Midnight": ("#020617", "#1e293b", "#6366f1"),
    "Cyberpunk": ("#0f0c29", "#7b2ff7", "#f107a3"),
    "Emerald": ("#021b1a", "#0f766e", "#22d3ee"),
    "Galaxy": ("#0b0b2b", "#3a1c71", "#d76d77"),
    "Fire": ("#1a0000", "#b91c1c", "#f59e0b"),
    "Candy Night": ("#2d1b4e", "#c026d3", "#38bdf8"),
}


FILTERS = {
    "None": "none",
    "Soft glow": "drop-shadow(0 0 12px rgba(255,255,255,0.45)) brightness(1.05)",
    "Dreamy (hue shift)": "hue-rotate(35deg) saturate(1.2)",
    "Calm (muted)": "saturate(0.7) brightness(0.95)",
    "Vivid": "saturate(1.6) contrast(1.05)",
}


c1, c2, c3 = THEMES[theme]
card_blur = "blur(10px)" if blur_cards else "none"


css = """
<style>
/* ---------- ALWAYS DARK MODE ---------- */
:root { color-scheme: dark; }
html, body, .stApp { color-scheme: dark; }
header[data-testid="stHeader"] { background: transparent !important; }


/* ---------- ANIMATED GRADIENT BACKGROUND (with a dark layer on top) ---------- */
.stApp {
    background:
        linear-gradient(rgba(5, 5, 20, 0.55), rgba(5, 5, 20, 0.55)),
        linear-gradient(-45deg, __C1__, __C2__, __C3__, __C1__);
    background-size: 100% 100%, 400% 400%;
    background-attachment: fixed;
    animation: gradientShift 18s ease infinite;
}
@keyframes gradientShift {
    0%   { background-position: 0% 0%, 0% 50%; }
    50%  { background-position: 0% 0%, 100% 50%; }
    100% { background-position: 0% 0%, 0% 50%; }
}
@keyframes textShift {
    0%   { background-position: 0% 50%; }
    100% { background-position: 300% 50%; }
}


/* Sidebar gradient */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(0,0,0,0.80), __C2__AA, rgba(0,0,0,0.80));
    backdrop-filter: blur(8px);
    border-right: 1px solid rgba(255,255,255,0.12);
}


/* Hero banner: moving gradient + glow + CSS filter */
.hero {
    padding: 28px 24px;
    border-radius: 20px;
    background: linear-gradient(120deg, __C2__, __C3__, __C1__, __C2__);
    background-size: 300% 300%;
    animation: gradientShift 12s ease infinite;
    border: 1px solid rgba(255,255,255,0.25);
    box-shadow: 0 10px 30px rgba(0,0,0,0.45), 0 0 40px __C3__66;
    text-align: center;
    margin-bottom: 18px;
    filter: __FILTER__;
}
.hero h1 {
    margin: 0;
    font-size: 2.6rem;
    background: linear-gradient(90deg, #ffffff, #fde68a, #fbcfe8, #a5f3fc, #ffffff);
    background-size: 300% 100%;
    animation: textShift 8s linear infinite;
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
}
.hero p { color: #f5f3ff; margin: 6px 0 0 0; font-size: 1.05rem; }


/* Section headers with moving gradient text */
.stApp h2 {
    background: linear-gradient(90deg, #ffffff, __C3__, #fde68a, #ffffff);
    background-size: 300% 100%;
    animation: textShift 10s linear infinite;
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
}


/* Normal text readable on dark gradient */
.stApp, .stApp p, .stApp label, .stMarkdown, .stCaption {
    color: #f8fafc !important;
}


/* Dark glass text areas, text boxes and select boxes (blur filter) */
div[data-baseweb="textarea"], div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div {
    background: rgba(10, 10, 30, 0.55) !important;
    backdrop-filter: __BLUR__;
    border-radius: 12px !important;
    border: 1px solid rgba(255,255,255,0.22) !important;
    transition: box-shadow 0.2s ease, border-color 0.2s ease;
}
div[data-baseweb="textarea"]:focus-within, div[data-baseweb="input"] > div:focus-within,
div[data-baseweb="select"] > div:focus-within {
    border-color: __C3__ !important;
    box-shadow: 0 0 14px __C3__99;
}
textarea, input { color: #ffffff !important; }


/* Alert boxes as dark glass cards with a glowing gradient edge */
div[data-testid="stAlert"] {
    background: rgba(10, 10, 30, 0.50) !important;
    backdrop-filter: __BLUR__;
    border-radius: 14px;
    border: 1px solid rgba(255,255,255,0.22);
    box-shadow: 0 4px 18px rgba(0,0,0,0.35);
}


/* Kai chat bubbles as dark glass cards */
div[data-testid="stChatMessage"] {
    background: rgba(10, 10, 30, 0.50);
    backdrop-filter: __BLUR__;
    border-radius: 16px;
    border: 1px solid rgba(255,255,255,0.18);
}
div[data-testid="stForm"] {
    border-color: rgba(255,255,255,0.25) !important;
    border-radius: 16px;
}


/* Gradient progress bar (privacy risk meter) */
.stProgress > div > div > div > div,
div[data-testid="stProgress"] div[role="progressbar"] > div {
    background: linear-gradient(90deg, #34d399, #fbbf24, #f87171) !important;
}


/* Gradient buttons with moving colors + hover glow */
div.stButton > button, div[data-testid="stFormSubmitButton"] > button {
    background: linear-gradient(90deg, #8b5cf6, #ec4899, #f59e0b, #8b5cf6);
    background-size: 300% 100%;
    color: white;
    border: none;
    border-radius: 999px;
    padding: 0.55rem 1.4rem;
    font-weight: 600;
    box-shadow: 0 6px 16px rgba(0,0,0,0.4);
    transition: transform 0.15s ease, filter 0.15s ease, background-position 0.6s ease;
}
div.stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover {
    transform: translateY(-2px);
    background-position: 100% 0;
    filter: brightness(1.15) saturate(1.2) drop-shadow(0 0 8px rgba(236,72,153,0.8));
    color: white;
}


/* Gradient divider */
hr {
    border: 0 !important;
    height: 2px !important;
    background: linear-gradient(90deg, transparent, __C3__, __C2__, transparent) !important;
}


/* Gradient scrollbar */
::-webkit-scrollbar { width: 10px; }
::-webkit-scrollbar-track { background: rgba(0,0,0,0.3); }
::-webkit-scrollbar-thumb {
    background: linear-gradient(180deg, __C2__, __C3__);
    border-radius: 10px;
}
</style>
"""


css = (
    css.replace("__C1__", c1)
       .replace("__C2__", c2)
       .replace("__C3__", c3)
       .replace("__FILTER__", FILTERS[visual_filter])
       .replace("__BLUR__", card_blur)
)
st.markdown(css, unsafe_allow_html=True)


# ------------------------------------------------------------
# HERO
# ------------------------------------------------------------
st.markdown(
    """
    <div class="hero">
        <h1>🛡️ AFTERTHINK AI</h1>
        <p><b>Think Before You Click</b></p>
        <p>Your personal digital safety and emotional well-being companion.</p>
    </div>
    """,
    unsafe_allow_html=True
)


# USER INPUT
st.header("🌍 Tell us your situation")


situation = st.text_area(
    "Describe an online situation:",
    placeholder="Example: A friend is asking me for my password..."
)


# FEATURE 1: EMOTION RADAR
st.header("💜 1. Emotion Radar")


if st.button("Understand the situation"):
    if situation.strip() == "":
        st.warning("Please enter a situation first.")
    else:
        st.subheader("Possible emotional signals")


        result = ask_ai_json(
            "Analyse this online situation described by a young person:\n"
            f"\"{situation}\"\n\n"
            "Reply ONLY with JSON using these keys, where every value is "
            "plain text except \"pressure\":\n"
            "\"emotions\": a short sentence naming the emotions the person "
            "may be feeling,\n"
            "\"pressure\": true or false (is someone pressuring, "
            "manipulating, threatening or excluding them?),\n"
            "\"explanation\": 1-2 sentences on what is really going on,\n"
            "\"advice\": 1-2 sentences reminding them of their right to "
            "boundaries and a calm next step."
        )


        if result:
            if result.get("pressure") is True or \
                    str(result.get("pressure")).lower() == "true":
                st.write("⚠️ This situation may involve pressure.")
            st.write("💭 " + to_text(result.get("emotions")))
            st.write(to_text(result.get("explanation")))
            st.write(to_text(result.get("advice")))
        else:
            # Original keyword logic (fallback)
            message = situation.lower()


            if any(word in message for word in
                   ["pressure", "force", "must", "threat",
                    "exclude", "password"]):
                st.write("⚠️ This situation may involve pressure.")
                st.write(
                    "You have the right to say no "
                    "and set personal boundaries."
                )
            else:
                st.write(
                    "Think about how this situation makes "
                    "you feel. Your feelings matter."
                )


# FEATURE 2: LIFECAST AI
st.header("🔮 2. LIFECAST AI")


if st.button("Explore possible futures"):
    if situation.strip() == "":
        st.warning("Enter a situation first.")
    else:
        st.subheader("Three possible decision paths")


        result = ask_ai_json(
            "A young person describes this online situation:\n"
            f"\"{situation}\"\n\n"
            "Predict three possible decision paths and what could realistically "
            "happen next for each. Reply ONLY with JSON using these keys, "
            "where every value is a plain text string (not an object):\n"
            "\"path_a\": pause and think before responding, with the likely "
            "outcome (2 sentences),\n"
            "\"path_b\": set a respectful personal boundary, with the likely "
            "outcome (2 sentences),\n"
            "\"path_c\": ask a trusted adult for support, with the likely "
            "outcome (2 sentences)."
        )


        if result:
            st.success("PATH A: " + to_text(result.get("path_a")))
            st.info("PATH B: " + to_text(result.get("path_b")))
            st.warning("PATH C: " + to_text(result.get("path_c")))
        else:
            st.success(
                "PATH A: Pause and think before responding."
            )


            st.info(
                "PATH B: Set a respectful personal boundary."
            )


            st.warning(
                "PATH C: Ask a trusted adult for support."
            )


        st.caption(
            "These are possible scenarios, not predictions."
        )


# FEATURE 3: DIGITAL DNA (uses the sidebar scan filter + AI review)
st.header("🔐 3. Digital DNA")


post = st.text_area(
    "Enter a sample social media post:",
    placeholder="Example: I study at ABC School..."
)


if st.button("Check my digital footprint"):
    if post.strip() == "":
        st.warning("Please enter a sample post.")
    elif not selected_categories:
        st.warning("Pick at least one category in the sidebar filter.")
    else:
        found = []
        for category in selected_categories:
            for word in ALL_CATEGORIES[category]:
                if word in post.lower():
                    found.append(word)


        ai_result = ask_ai_json(
            "Review this sample social media post for privacy risks "
            "(personal info, location clues, school details, contact info, "
            "habits that could help a stranger find or manipulate the poster):\n"
            f"\"{post}\"\n\n"
            "Reply ONLY with JSON using these keys:\n"
            "\"risk_percent\": integer 0-100,\n"
            "\"concerns\": a list of short plain text strings describing each "
            "risk (empty list if none),\n"
            "\"safer_version\": a plain text rewrite of the post that keeps the "
            "meaning but removes the risks."
        )


        if found:
            st.warning(
                "Possible personal information detected: "
                + ", ".join(found)
            )


        if ai_result:
            concerns = to_text(ai_result.get("concerns"))
            if concerns:
                st.warning("AI review: " + concerns)
            elif not found:
                st.success(
                    "No obvious sensitive information detected by the AI. "
                    "This does not guarantee privacy."
                )
            percent = to_percent(ai_result.get("risk_percent"))
            st.progress(percent / 100, text=f"Privacy risk level: {percent}%")
            safer = to_text(ai_result.get("safer_version"))
            if safer:
                st.info("Safer version: " + safer)
        elif found:
            # Simple gradient risk meter (fallback)
            risk = min(len(found) / 4, 1.0)
            st.progress(risk, text=f"Privacy risk level: {int(risk * 100)}%")
        else:
            st.success(
                "No obvious sensitive keywords detected. "
                "This does not guarantee privacy."
            )


# FEATURE 4: HUMAN BRIDGE
st.header("🌉 4. Human Bridge")


if st.button("Create a respectful reply"):
    if situation.strip() == "":
        st.warning("Enter a situation first.")
    else:
        reply = ask_ai(
            "A young person is in this online situation:\n"
            f"\"{situation}\"\n\n"
            "Write ONE short, respectful, calm message they could send in "
            "reply that sets a clear boundary without being rude or "
            "escalating. Return only the message text."
        )


        if reply:
            st.write("Suggested reply: " + reply.strip())
        else:
            st.write(
                "Suggested reply: "
                "'I understand your point of view, "
                "but I would like my boundaries to be respected. "
                "Can we discuss this calmly?'"
            )


# FEATURE 5: CONSENT LAB
st.header("🎮 5. Consent Lab")


question = st.selectbox(
    "Your friend asks for your account password. What do you do?",
    [
        "Choose an answer",
        "Share my password",
        "Politely refuse",
        "Ask a trusted adult for help"
    ]
)


if st.button("Check my answer"):
    if question == "Choose an answer":
        st.warning("Please select an answer.")
    elif question == "Share my password":
        st.error(
            "Not a safe choice! Keep your password private."
        )
    elif question == "Politely refuse":
        st.success(
            "Excellent! You protected your account."
        )
    else:
        st.success(
            "Good decision! A trusted adult can help."
        )


    if question != "Choose an answer":
        feedback = ask_ai(
            "A young person was asked: 'Your friend asks for your account "
            f"password. What do you do?' and chose: '{question}'. "
            "In 2 short, kind sentences, explain why this choice is or isn't "
            "safe and what they could say to their friend."
        )
        if feedback:
            st.caption("🤖 " + feedback.strip())


# FEATURE 6: CHAT WITH KAI
st.header("💬 6. Chat with Kai")


st.info(
    "🤗 Hi! I am Kai, your friendly AI buddy for staying safe online. "
    "Ask me anything! I am an AI, not a doctor. If you feel unsafe, "
    "tell a grown-up you trust right now."
)


# Kai remembers the chat while the page is open
if "kai_chat" not in st.session_state:
    st.session_state.kai_chat = []
if "kai_alert" not in st.session_state:
    st.session_state.kai_alert = False


# Quick-start buttons
starter_choice = None
starter_cols = st.columns(2)
for i, starter_text in enumerate(KAI_STARTERS):
    if starter_cols[i % 2].button(starter_text, key=f"kai_starter_{i}"):
        starter_choice = starter_text


# Message box (clears after sending)
with st.form("kai_form", clear_on_submit=True):
    typed = st.text_input(
        "Talk to Kai...",
        placeholder="Example: Someone keeps leaving me out of our group chat"
    )
    sent = st.form_submit_button("Send 💬")


user_message = starter_choice or (typed.strip() if sent else "")


if user_message:
    if any(word in user_message.lower() for word in KAI_CRISIS_WORDS):
        st.session_state.kai_alert = True

    st.session_state.kai_chat.append(
        {"role": "user", "content": user_message}
    )

    if not key_is_set:
        kai_answer = (
            "I need the Gemini key from your .env file to chat. 🔑 "
            "Until then, remember: pause, do not reply, and tell a "
            "grown-up you trust. 💜"
        )
    else:
        kai_answer = ask_kai(st.session_state.kai_chat)
        if kai_answer is None:
            kai_answer = (
                "Oh no, I had a problem and could not answer. 😕 "
                "Please try again in a moment."
            )

    st.session_state.kai_chat.append(
        {"role": "assistant", "content": kai_answer.strip()}
    )


if st.session_state.kai_alert:
    st.error(
        "💜 You matter. Please tell a trusted grown-up right now, like a "
        "parent, teacher or school counselor."
    )


# Show the whole chat (Kai says hello first)
with st.chat_message("assistant", avatar="🤖"):
    st.write(KAI_GREETING)

for chat_message in st.session_state.kai_chat:
    is_user = chat_message["role"] == "user"
    with st.chat_message(
        "user" if is_user else "assistant",
        avatar="🧒" if is_user else "🤖"
    ):
        st.write(chat_message["content"])


if st.button("🧹 New chat with Kai"):
    st.session_state.kai_chat = []
    st.session_state.kai_alert = False
    st.rerun()


# FOOTER
st.divider()
st.write("💜 AFTERTHINK AI")
st.caption(
    "Think wisely. Stay safe. Protect your well-being.")
