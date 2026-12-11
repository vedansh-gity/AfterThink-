"""
AFTERTHINK AI (Gemini Edition)

FEATURES INCLUDED
  1. 🌐 Multi-language  (UI in English, Hindi, Kannada, Spanish, French;
                         AI replies in 11 languages)
  2. 📜 Usage history   (session history + optional save to a file + download)
  3. 🖼️ Picture upload  (screenshots / pictures are sent to Gemini)
  4. 🎙️ Audio           (record or upload audio; Kai can understand it directly)
  5. 💬 Kai Anywhere    (multilingual chat with image/audio attachments + Chrome helper)

Install:
    pip install "streamlit>=1.41" "google-genai>=3.9.0" pillow
"""

import io
import re
import json
import wave
import hashlib
import zipfile
from datetime import datetime
from pathlib import Path

import streamlit as st
from google import genai
from google.genai import types
from PIL import Image


# ------------------------------------------------------------
# 🌙 DARK MODE: put config.toml inside ".streamlit" next to app.py.
# ------------------------------------------------------------
st.set_page_config(
    page_title="AFTERTHINK AI",
    page_icon="🛡️"
)


# ------------------------------------------------------------
# 🔑 LOAD API KEY & MODEL SETTINGS FROM STREAMLIT SECRETS
# ------------------------------------------------------------
HISTORY_PATH = Path(__file__).resolve().parent / "afterthink_history.json"

API_KEY = st.secrets.get("GEMINI_API_KEY", "").strip()

MODEL_NAME = st.secrets.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
TTS_MODEL = st.secrets.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-lite-tts").strip()
TTS_VOICE = st.secrets.get("GEMINI_TTS_VOICE", "Aoede").strip()

MAX_AUDIO_MB = 10
MAX_HISTORY = 200


# ------------------------------------------------------------
# 🌐 LANGUAGES
# ------------------------------------------------------------
LANGUAGES = {
    "English": "English",
    "हिन्दी": "Hindi",
    "ಕನ್ನಡ": "Kannada",
    "Español": "Spanish",
    "Français": "French",
    "தமிழ்": "Tamil",
    "తెలుగు": "Telugu",
    "বাংলা": "Bengali",
    "मराठी": "Marathi",
    "Deutsch": "German",
    "Português": "Portuguese",
}

UI = {
    # ----------------------------------------------------- ENGLISH
    "English": {
        "lang_label": "🌐 Language",
        "filters": "🎛️ Filters",
        "gradient_theme": "Gradient theme",
        "visual_filter": "Visual filter",
        "frosted": "Frosted-glass cards (blur filter)",
        "dna_filter": "🔐 Digital DNA scan filter",
        "look_for": "What should we look for?",
        "cat_passwords": "Passwords & codes",
        "cat_contact": "Contact details",
        "cat_school": "School / place",
        "ai_settings": "🤖 AI settings",
        "ai_on": "AI mode on ✨ (Gemini key loaded from Streamlit secrets)",
        "ai_no_key": "No GEMINI_API_KEY found in Streamlit secrets. The app uses simple keyword mode.",
