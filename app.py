
import os
import tempfile
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv
import google.generativeai as genai
from PIL import Image

# ==========================================
# CONFIGURATION
# ==========================================

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

API_KEY = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")

st.set_page_config(
    page_title="AFTERTHINK AI",
    page_icon="🧠",
    layout="wide"
)

if not API_KEY:
    st.error("API key not found. Check your existing .env file.")
    st.stop()

genai.configure(api_key=API_KEY)
model = genai.GenerativeModel("gemini-2.5-flash")

# ==========================================
# SESSION STATE
# ==========================================

if "history" not in st.session_state:
    st.session_state.history = []

if "kai_messages" not in st.session_state:
    st.session_state.kai_messages = []

# ==========================================
# DESIGN
# ==========================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Poppins', sans-serif;
}

.stApp {
    background: linear-gradient(135deg, #080d1c, #15112b, #081c2c);
    color: white;
}

section[data-testid="stSidebar"] {
    background: #10182b;
}

h1, h2, h3 {
    color: white;
}

.stButton button {
    background: linear-gradient(90deg, #635bff, #00c6ff);
    color: white;
    border: none;
    border-radius: 12px;
    padding: 10px 22px;
    font-weight: 600;
}

.stTextArea textarea, .stTextInput input {
    background-color: #111b30;
    color: white;
    border: 1px solid #394b70;
    border-radius: 10px;
}

div[data-testid="stMetric"] {
    background: #111b30;
    padding: 15px;
    border-radius: 12px;
    border: 1px solid #293957;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# LANGUAGE SETTINGS
# ==========================================

LANGUAGES = [
    "English",
    "Hindi",
    "Tamil",
    "Telugu",
    "Kannada",
    "Malayalam",
    "Bengali",
    "Marathi",
    "Gujarati",
    "Punjabi",
    "French",
    "Spanish",
    "German",
    "Japanese",
    "Chinese",
    "Arabic"
]

# ==========================================
# AI FUNCTION
# ==========================================

def ask_ai(prompt, image_file=None, audio_file=None):
    try:
        language = st.session_state.selected_language

        full_prompt = f"""
        {prompt}

        IMPORTANT LANGUAGE INSTRUCTION:
        Respond in {language}.
        Keep the response clear, friendly and age-appropriate.
        """

        content = [full_prompt]

        # Image processing
        if image_file is not None:
            image_file.seek(0)
            picture = Image.open(image_file).convert("RGB")
            content.append(picture)

        # Audio processing
        if audio_file is not None:
            audio_file.seek(0)

            suffix = os.path.splitext(audio_file.name)[1] or ".wav"

            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=suffix
            ) as temp_audio:
                temp_audio.write(audio_file.read())
                audio_path = temp_audio.name

            try:
                uploaded_audio = genai.upload_file(
                    path=audio_path
                )

                content.append(uploaded_audio)

                response = model.generate_content(content)
                return response.text

            finally:
                try:
                    os.remove(audio_path)
                except OSError:
                    pass

        response = model.generate_content(content)
        return response.text

    except Exception as e:
        return f"Something went wrong: {e}"


# ==========================================
# HISTORY FUNCTION
# ==========================================

def save_history(section, user_input, response):
    st.session_state.history.insert(0, {
        "time": datetime.now().strftime("%d %b %Y, %I:%M %p"),
        "section": section,
        "input": user_input,
        "response": response
    })


# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.title("🧠 AFTERTHINK AI")
st.sidebar.caption("Your personal thinking companion")

st.sidebar.divider()

st.sidebar.subheader("🌍 Language")

if "selected_language" not in st.session_state:
    st.session_state.selected_language = "English"

st.session_state.selected_language = st.sidebar.selectbox(
    "Choose your response language",
    LANGUAGES,
    index=LANGUAGES.index(st.session_state.selected_language)
)

st.sidebar.divider()

# ==========================================
# MEDIA UPLOADS
# ==========================================

st.sidebar.subheader("📸 Picture Upload")

uploaded_image = st.sidebar.file_uploader(
    "Upload a picture",
    type=["png", "jpg", "jpeg", "webp"],
    key="image_upload"
)

if uploaded_image:
    st.sidebar.image(uploaded_image, caption="Image attached")

st.sidebar.divider()

st.sidebar.subheader("🎙️ Audio Recording")

recorded_audio = st.sidebar.audio_input(
    "Record your audio",
    key="audio_recording"
)

uploaded_audio = st.sidebar.file_uploader(
    "Or upload an audio file",
    type=["wav", "mp3", "m4a", "ogg", "flac"],
    key="audio_upload"
)

if recorded_audio:
    st.sidebar.audio(recorded_audio)

elif uploaded_audio:
    st.sidebar.audio(uploaded_audio)

# Prefer a recording if one exists; otherwise use uploaded audio.
selected_audio = recorded_audio if recorded_audio else uploaded_audio

st.sidebar.divider()

# ==========================================
# USAGE HISTORY
# ==========================================

with st.sidebar.expander("📜 Usage History", expanded=False):
    st.write(f"Total activities: {len(st.session_state.history)}")

    if st.session_state.history:
        for item in st.session_state.history[:20]:
            st.markdown(f"**{item['section']}**")
            st.caption(item["time"])
            st.write(item["input"][:100])
            st.divider()

        if st.button("Clear Usage History"):
            st.session_state.history = []
            st.rerun()
    else:
        st.info("Your activity will appear here.")

# ==========================================
# MAIN NAVIGATION
# ==========================================

section = st.sidebar.radio(
    "Explore",
    [
        "Emotion Radar",
        "LIFECAST AI",
        "Digital DNA",
        "Human Bridge",
        "Consent Lab",
        "Chat with Kai"
    ]
)

# ==========================================
# WELCOME
# ==========================================

st.title("🧠 AFTERTHINK AI")
st.caption("Think deeper. Understand better. Choose wisely.")

st.markdown("""
Welcome to AFTERTHINK AI — an AI-powered space designed to help
you understand emotions, make thoughtful decisions, protect
your digital identity and build healthier relationships.
""")

st.divider()

# ==========================================
# SHARED MEDIA INFORMATION
# ==========================================

st.info(
    "You can attach a picture or record/upload audio using "
    "the tools in the sidebar. These attachments are available "
    "to the analysis sections below."
)

# ==========================================
# EMOTION RADAR
# ==========================================

if section == "Emotion Radar":

    st.header("💗 Emotion Radar")
    st.write("Understand what you are feeling and why.")

    emotion = st.selectbox(
        "What are you feeling right now?",
        [
            "Happy", "Sad", "Angry", "Anxious",
            "Confused", "Lonely", "Stressed",
            "Excited", "Other"
        ]
    )

    situation = st.text_area(
        "What happened?",
        placeholder="Describe what is on your mind..."
    )

    if st.button("Analyse My Emotions"):

        if situation.strip() or uploaded_image or selected_audio:

            with st.spinner("Understanding your emotions..."):

                result = ask_ai(
                    f"""
                    You are Emotion Radar, a supportive emotional
                    wellbeing assistant for young people.

                    Selected emotion: {emotion}
                    Situation: {situation}

                    Analyse any attached picture or audio if provided.

                    Explain:
                    1. What the user might be feeling.
                    2. Why they might feel this way.
                    3. A healthy way to respond.
                    4. One small positive action.

                    Be kind and non-judgmental.
                    Do not diagnose mental health conditions.
                    """,
                    uploaded_image,
                    selected_audio
                )

            st.subheader("Your Emotion Report")
            st.write(result)

            save_history(
                "Emotion Radar",
                situation or "Picture/audio analysis",
                result
            )

        else:
            st.warning("Please describe your situation or attach media.")

# ==========================================
# LIFECAST AI
# ==========================================

elif section == "LIFECAST AI":

    st.header("🔮 LIFECAST AI")
    st.write("Explore possible outcomes before making a decision.")

    decision = st.text_area(
        "What decision are you thinking about?",
        placeholder="Describe the decision you need to make..."
    )

    if st.button("Explore My Choices"):

        if decision.strip() or uploaded_image or selected_audio:

            with st.spinner("Exploring possibilities..."):

                result = ask_ai(
                    f"""
                    You are LIFECAST AI.

                    Help a young person think through this decision:
                    {decision}

                    Analyse any attached picture or audio if provided.

                    Explain:
                    1. Possible positive outcomes.
                    2. Possible negative outcomes.
                    3. Things they should consider.
                    4. A thoughtful next step.

                    Do not pretend to predict the future.
                    Keep the answer balanced and understandable.
                    """,
                    uploaded_image,
                    selected_audio
                )

            st.subheader("Your LIFECAST Report")
            st.write(result)

            save_history(
                "LIFECAST AI",
                decision or "Picture/audio analysis",
                result
            )

        else:
            st.warning("Please enter your decision or attach media.")

# ==========================================
# DIGITAL DNA
# ==========================================

elif section == "Digital DNA":

    st.header("🧬 Digital DNA")
    st.write("Discover what your online words and behaviour communicate.")

    post = st.text_area(
        "Enter a post, comment or message:",
        placeholder="Paste your text here..."
    )

    if st.button("Analyse My Digital DNA"):

        if post.strip() or uploaded_image or selected_audio:

            with st.spinner("Analysing your digital footprint..."):

                result = ask_ai(
                    f"""
                    You are Digital DNA, a digital awareness assistant.

                    Analyse this online text:
                    {post}

                    Analyse any attached picture or audio if provided.

                    Explain:
                    1. The impression it may create.
                    2. Whether it reveals personal information.
                    3. Possible misunderstandings.
                    4. How to make it safer and more respectful.

                    Be constructive and never shame the user.
                    """,
                    uploaded_image,
                    selected_audio
                )

            st.subheader("Your Digital DNA Report")
            st.write(result)

            save_history(
                "Digital DNA",
                post or "Picture/audio analysis",
                result
            )

        else:
            st.warning("Please enter some text or attach media.")

# ==========================================
# HUMAN BRIDGE
# ==========================================

elif section == "Human Bridge":

    st.header("🤝 Human Bridge")
    st.write("Build stronger relationships through understanding.")

    situation = st.text_area(
        "Describe a situation with another person:",
        placeholder="What happened between you and the other person?"
    )

    if st.button("Build a Human Bridge"):

        if situation.strip() or uploaded_image or selected_audio:

            with st.spinner("Finding a helpful way forward..."):

                result = ask_ai(
                    f"""
                    You are Human Bridge, a relationship understanding
                    assistant for young people.

                    Situation:
                    {situation}

                    Analyse any attached picture or audio if provided.

                    Explain:
                    1. Different possible perspectives.
                    2. How each person might feel.
                    3. How to communicate calmly.
                    4. A possible solution.

                    Do not automatically blame either person.
                    """,
                    uploaded_image,
                    selected_audio
                )

            st.subheader("Your Human Bridge Guide")
            st.write(result)

            save_history(
                "Human Bridge",
                situation or "Picture/audio analysis",
                result
            )

        else:
            st.warning("Please describe the situation or attach media.")

# ==========================================
# CONSENT LAB
# ==========================================

elif section == "Consent Lab":

    st.header("🛡️ Consent Lab")
    st.write("Learn about boundaries, permission and respect.")

    situation = st.text_area(
        "Describe a situation:",
        placeholder="For example, someone shared your photo without asking..."
    )

    if st.button("Check the Boundaries"):

        if situation.strip() or uploaded_image or selected_audio:

            with st.spinner("Checking the situation..."):

                result = ask_ai(
                    f"""
                    You are Consent Lab, an educational assistant
                    that teaches consent and personal boundaries.

                    Situation:
                    {situation}

                    Analyse any attached picture or audio if provided.

                    Explain:
                    1. Whether boundaries may have been crossed.
                    2. Why permission matters.
                    3. What respectful behaviour looks like.
                    4. What the user can do next.

                    Use simple, age-appropriate language.
                    Encourage contacting a trusted adult if someone
                    feels unsafe.
                    """,
                    uploaded_image,
                    selected_audio
                )

            st.subheader("Your Consent Lab Report")
            st.write(result)

            save_history(
                "Consent Lab",
                situation or "Picture/audio analysis",
                result
            )

        else:
            st.warning("Please describe the situation or attach media.")

# ==========================================
# CHAT WITH KAI
# ==========================================

elif section == "Chat with Kai":

    st.header("🤖 Chat with Kai")
    st.write("Your friendly AI companion for everyday questions.")

    for message in st.session_state.kai_messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])

    user_message = st.chat_input("Talk to Kai...")

    if user_message:

        st.session_state.kai_messages.append({
            "role": "user",
            "content": user_message
        })

        with st.chat_message("user"):
            st.write(user_message)

        with st.chat_message("assistant"):

            with st.spinner("Kai is thinking..."):

                history = "\n".join(
                    [
                        f'{m["role"]}: {m["content"]}'
                        for m in st.session_state.kai_messages[-10:]
                    ]
                )

                reply = ask_ai(
                    f"""
                    You are Kai, a friendly and supportive AI companion
                    for young people.

                    Help with emotional wellbeing, digital safety,
                    friendships, online privacy and everyday questions.

                    Be kind, clear and age-appropriate.
                    Never ask for passwords, private addresses,
                    OTPs or other sensitive personal information.
                    Encourage a trusted adult when appropriate.

                    Conversation:
                    {history}

                    Reply in fewer than 150 words.
                    """
                )

                st.write(reply)

        st.session_state.kai_messages.append({
            "role": "assistant",
            "content": reply
        })

        save_history(
            "Chat with Kai",
            user_message,
            reply
        )

# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "AFTERTHINK AI | Think Before You Act."
)
