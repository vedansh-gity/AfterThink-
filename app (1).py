""""""
AFTERTHINK AI 

LAYOUT
  Main screen : EmotiGuide (Human Bridge, LIFECAST AI, Emotion Radar)
                ChatWithKai (Kai)
                BeforeYouPost (Digital DNA)
                MyHistory (usage history)
                Shown as tiles; click one to open it.
  Sidebar     : Extension, Language, Web colour, Digital DNA words,
                Privacy shield (Presidio)

FILE ORDER
  1. Settings   2. Translations   3. Helpers   4. Gemini   5. Kai voice
  6. Chrome extension   7. Styling   8. Sidebar   9. Main screen

Install:
    pip install "streamlit>=1.68.0" "google-genai>=3.9.0" pillow deep-translator
    pip install presidio-analyzer presidio-anonymizer spacy
    python -m spacy download en_core_web_sm

requirements.txt (Streamlit Cloud):
    streamlit>=1.68.0
    google-genai>=3.9.0
    pillow
    deep-translator
    presidio-analyzer
    presidio-anonymizer
    spacy>=3.8.0,<3.9.0
    en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
"""


import io
from concurrent.futures import ThreadPoolExecutor
import re
import json
import time
import hashlib
import zipfile
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

import streamlit as st
from deep_translator import GoogleTranslator
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from PIL import Image


# ============================================================
# PRIVACY SHIELD (Microsoft Presidio: analyzer + anonymizer)
# ============================================================
try:
    from presidio_analyzer import (
        AnalyzerEngine, Pattern, PatternRecognizer, RecognizerRegistry,
    )
    from presidio_analyzer.nlp_engine import NlpEngineProvider
    from presidio_anonymizer import AnonymizerEngine
    from presidio_anonymizer.entities import OperatorConfig
    PRESIDIO_IMPORTED = True
except ImportError:
    PRESIDIO_IMPORTED = False

# The sidebar's Digital DNA categories -> Presidio entity types
ENTITIES_BY_CATEGORY = {
    "passwords": [
        "SECRET_CODE", "CREDIT_CARD", "IBAN_CODE", "CRYPTO", "US_BANK_NUMBER",
        "US_SSN", "US_PASSPORT", "IN_AADHAAR", "IN_PAN", "IN_PASSPORT",
    ],
    "contact": ["PHONE_NUMBER", "EMAIL_ADDRESS", "PERSON", "URL", "IP_ADDRESS"],
    "school": ["SCHOOL", "LOCATION"],
}

# Entity type -> translation key (the English texts live in the main file)
ENTITY_UI_KEY = {
    "SECRET_CODE": "pii_secret",
    "CREDIT_CARD": "pii_id", "IBAN_CODE": "pii_id", "CRYPTO": "pii_id",
    "US_BANK_NUMBER": "pii_id", "US_SSN": "pii_id", "US_PASSPORT": "pii_id",
    "IN_AADHAAR": "pii_id", "IN_PAN": "pii_id", "IN_PASSPORT": "pii_id",
    "PHONE_NUMBER": "pii_phone",
    "EMAIL_ADDRESS": "pii_email",
    "PERSON": "pii_name",
    "URL": "pii_url",
    "IP_ADDRESS": "pii_ip",
    "SCHOOL": "pii_school",
    "LOCATION": "pii_location",
}

# Custom recognizers, because Presidio has no built-in ones for these
_SCHOOL_REGEX = (
    r"\b(?:[A-Z][\w.'&-]*\s+){1,5}"
    r"(?:School|College|University|Academy|Institute|Vidyalaya|Public School)\b"
)
_SECRET_REGEX = r"\b(?:password|passcode|pass|pin|otp|cvv)\b\s*(?:is|=|:)\s*\S+"


def presidio_ready():
    return _engines() is not None


@st.cache_resource(show_spinner=False)
def _engines():
    """Build the analyzer and anonymizer once. Returns None if unavailable."""
    if not PRESIDIO_IMPORTED:
        return None
    model = str(st.secrets.get("PRESIDIO_SPACY_MODEL", "en_core_web_sm")).strip()
    try:
        nlp_engine = NlpEngineProvider(nlp_configuration={
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": model}],
        }).create_engine()

        registry = RecognizerRegistry()
        registry.load_predefined_recognizers(nlp_engine=nlp_engine,
                                             languages=["en"])
        registry.add_recognizer(PatternRecognizer(
            supported_entity="SCHOOL",
            patterns=[Pattern("school_name", _SCHOOL_REGEX, 0.6)],
            supported_language="en",
            global_regex_flags=re.DOTALL | re.MULTILINE,  # case-sensitive
        ))
        registry.add_recognizer(PatternRecognizer(
            supported_entity="SECRET_CODE",
            patterns=[Pattern("shared_secret", _SECRET_REGEX, 0.85)],
            supported_language="en",
        ))
        analyzer = AnalyzerEngine(registry=registry, nlp_engine=nlp_engine,
                                  supported_languages=["en"])
        return analyzer, AnonymizerEngine()
    except Exception:
        return None  # model missing or Presidio broken: the app keeps working


def find_pii(text, categories, min_score=0.4):
    """Detect personal information. `categories` are DNA_WORDS keys."""
    engines = _engines()
    if engines is None or not (text or "").strip():
        return []
    entities = sorted({entity for category in categories
                       for entity in ENTITIES_BY_CATEGORY.get(category, [])})
    if not entities:
        return []
    try:
        # Presidio's NLP is English; the pattern checks (phone, email, cards,
        # codes) still work inside text written in other languages.
        found = engines[0].analyze(text=text, language="en",
                                   entities=entities, score_threshold=min_score)
    except Exception:
        return []
    return sorted(found, key=lambda match: match.start)


def mask_text(text, matches, label=None):
    """Replace every match with a label like [phone number].

    `label` is a function: entity type -> text to show (for translation).
    """
    engines = _engines()
    if engines is None or not matches:
        return text
    label = label or (lambda entity: entity.lower())
    operators = {
        match.entity_type: OperatorConfig(
            "replace", {"new_value": f"[{label(match.entity_type)}]"})
        for match in matches
    }
    operators["DEFAULT"] = OperatorConfig("replace", {"new_value": "[hidden]"})
    try:
        return engines[1].anonymize(text=text, analyzer_results=matches,
                                    operators=operators).text
    except Exception:
        return text


# ============================================================
# 1. SETTINGS
# ============================================================
st.set_page_config(page_title="AfterThink AI", page_icon="🛡️", layout="wide")

HISTORY_PATH = Path(__file__).resolve().parent / "afterthink_history.json"
API_KEY = st.secrets.get("GEMINI_API_KEY", "").strip()
MODEL_NAME = st.secrets.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
MAX_AUDIO_MB = 10
MAX_HISTORY = 200
FEATURE_KEYS = ["f_bridge", "f_lifecast", "f_emotion", "f_kai", "f_dna"]

DNA_WORDS = {
    "passwords": ["password", "otp", "pin"],
    "contact": ["phone number", "address", "email"],
    "school": ["school", "location", "college"],
}

SYSTEM_PROMPT = (
    "You are AFTERTHINK AI, a warm, calm digital safety and emotional "
    "well-being companion for teens and young people. Be supportive, "
    "non-judgmental and practical. Never shame the user. Encourage "
    "boundaries, pausing before acting, and talking to a trusted adult. "
    "If the situation suggests serious danger, harassment, blackmail or "
    "self-harm, clearly encourage contacting a trusted adult or local "
    "emergency or helpline services. Give possibilities, never certainties. "
    "If a picture is attached, use it only as context about the online "
    "situation and never try to identify real people from their faces. "
    "Keep answers short and easy to read."
)

KAI_PROMPT = (
    "You are Kai, a friendly, calm AI buddy inside the AFTERTHINK AI "
    "website. You help kids and teens stay safe online: cyberbullying, "
    "scams, passwords, privacy, peer pressure, and feeling left out or "
    "upset. You are an AI, not a doctor or therapist; say so if asked. "
    "Use simple, kind language and short sentences that a 10-year-old can "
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

KAI_CRISIS_WORDS = [
    # English
    "hurt myself", "kill myself", "want to die", "suicide",
    "end my life", "cut myself", "no reason to live", "blackmail",
    # Hindi
    "आत्महत्या", "मरना चाहता", "मरना चाहती", "खुद को नुकसान", "ब्लैकमेल",
    # Kannada
    "ಆತ್ಮಹತ್ಯೆ", "ಸಾಯಬೇಕು", "ಬ್ಲ್ಯಾಕ್‌ಮೇಲ್",
    # Spanish
    "suicidio", "quiero morir", "hacerme daño", "chantaje",
    # French
    "veux mourir", "me faire du mal", "chantage", "me suicider",
]

# ============================================================
# 2. TRANSLATIONS
# ============================================================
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
        "colour": "🎨 Web colour",
        "ext_title": "🧩 Kai extension",
        "ext_caption": "Install the Chrome companion to use Kai on other websites.",
        "ext_button": "⬇️ Get Kai Chrome Extension",
        "ext_help": "After downloading, follow the included README to load it in Chrome.",
        "history": "📜 History",
        "kai_add_image": "🖼️ Add an image to Kai (optional)",
        "kai_record": "🎙️ Record audio for Kai (optional)",
        "kai_upload": "Or upload / drag and drop an audio file",
        "kai_image_caption": "Image attached to Kai",
        "gradient_theme": "Gradient theme",
        "visual_filter": "Visual filter",
        "frosted": "Frosted-glass cards (blur filter)",
        "dna_filter": "🔐 Digital DNA scan filter",
        "look_for": "What should we look for?",
        "cat_passwords": "Passwords & codes",
        "cat_contact": "Contact details",
        "cat_school": "School / place",
        "ai_no_key": "No GEMINI_API_KEY found in Streamlit secrets. The app uses simple keyword mode.",
        "auto_speak": "🔊 Kai speaks replies automatically",
        "auto_speak_help": "Kai reads each new reply out loud using your browser's voice. Nothing is recorded or saved.",
        "kai_speak": "🔊 Kai, speak",
        "kai_stop": "⏹️ Stop Kai's voice",
        "save_history": "Save history on this device (file)",
        "save_history_help": "Off by default. Only turn this on if you are the only person using this computer.",
        "h_situation": "🌍 Tell us your situation",
        "describe": "Describe an online situation:",
        "placeholder": "Example: A friend is asking me for my password...",
        "attach": "📎 Add a picture or your voice (optional)",
        "upload_img": "Upload a screenshot or picture",
        "img_caption": "Your picture",
        "img_privacy": "Tip: hide names, faces, phone numbers and addresses before uploading.",
        "record_audio": "🎙️ Record a voice note",
        "upload_audio": "Or upload / drag & drop an audio file",
        "rec_unavailable": "Recording needs Streamlit 1.39 or newer. You can still upload an audio file.",
        "audio_big": "That audio file is too big (max {mb} MB).",
        "transcribing": "Listening to your voice note...",
        "transcript": "📝 Voice note says:",
        "audio_fail": "Could not understand the audio. Please try again.",
        "voice_tag": "Voice note",
        "tag_image": "[picture attached]",
        "tag_voice": "[voice note]",
        "need_situation": "Please enter a situation, picture or voice note first.",
        "thinking": "AFTERTHINK AI is thinking...",
        "ai_unavailable": "AI is unavailable right now, so keyword mode was used instead. ({err})",
        "h1": "💜 Emotion Radar",
        "btn_understand": "Understand the situation",
        "signals": "Possible emotional signals",
        "pressure": "⚠️ This situation may involve pressure.",
        "right_no": "You have the right to say no and set personal boundaries.",
        "think_feel": "Think about how this situation makes you feel. Your feelings matter.",
        "h2": "🔮 LIFECAST AI",
        "btn_futures": "Explore possible futures",
        "three_paths": "Three possible decision paths",
        "path_a": "PATH A",
        "path_b": "PATH B",
        "path_c": "PATH C",
        "path_a_fb": "Pause and think before responding.",
        "path_b_fb": "Set a respectful personal boundary.",
        "path_c_fb": "Ask a trusted adult for support.",
        "caption_scen": "These are possible scenarios, not predictions.",
        "sample_post": "Enter a sample social media post:",
        "post_ph": "Example: I study at ABC School...",
        "upload_post_img": "Or upload a screenshot of a post",
        "btn_dna": "Check my digital footprint",
        "need_post": "Please enter a sample post or upload a screenshot.",
        "need_cat": "Pick at least one category in the sidebar filter.",
        "found_info": "Possible personal information detected: ",
        "ai_review": "AI review: ",
        "no_sens_ai": "No obvious sensitive information detected by the AI. This does not guarantee privacy.",
        "no_sens_kw": "No obvious sensitive keywords detected. This does not guarantee privacy.",
        "risk_level": "Privacy risk level: {pct}%",
        "safer": "Safer version: ",
        "h4": "🌉 Human Bridge",
        "btn_reply": "Create a respectful reply",
        "suggested": "Suggested reply: ",
        "reply_fb": "I understand your point of view, but I would like my boundaries to be respected. Can we discuss this calmly?",
        "kai_intro": "🤗 Hi! I am Kai, your friendly AI buddy for staying safe online. Ask me anything! I am an AI, not a doctor. If you feel unsafe, tell a grown-up you trust right now.",
        "kai_greeting": "Hi, I'm Kai! 🤖💜 What is on your mind today?",
        "starter_0": "Someone sent me a mean message",
        "starter_1": "A friend asked for my password",
        "starter_2": "I feel left out online",
        "starter_3": "Is this link safe to click?",
        "kai_input": "Talk to Kai...",
        "kai_ph": "Example: Someone keeps leaving me out of our group chat",
        "send": "Send 💬",
        "kai_need_key": "I need GEMINI_API_KEY in Streamlit secrets to chat. 🔑 Until then, remember: pause, do not reply, and tell a grown-up you trust. 💜",
        "kai_fail": "Oh no, I had a problem and could not answer. 😕 Please try again in a moment.",
        "kai_problem": "Kai had a problem. ({err})",
        "kai_typing": "Kai is typing...",
        "kai_alert": "💜 You matter. Please tell a trusted grown-up right now, like a parent, teacher or school counselor, or call your local helpline.",
        "new_chat": "🧹 New chat with Kai",
        "hist_empty": "Nothing here yet. Try a feature above!",
        "hist_show": "Show:",
        "hist_all": "All features",
        "hist_you": "You said",
        "hist_ai": "Result",
        "hist_download": "⬇️ Download history",
        "hist_clear": "🗑️ Clear history",
        "hist_privacy": "History stays only in this browser session, unless you turned on saving in the sidebar. Pictures and audio are never stored, only text.",
        "f_emotion": "Emotion Radar",
        "f_lifecast": "LIFECAST AI",
        "f_dna": "Digital DNA",
        "f_bridge": "Human Bridge",
        "f_kai": "Chat with Kai",
        "footer_cap": "Think wisely. Stay safe. Protect your well-being.",
    },
    # ----------------------------------------------------- HINDI
    "हिन्दी": {
        "colour": "🎨 वेब का रंग",
        "ext_title": "🧩 काई एक्सटेंशन",
        "history": "📜 इतिहास",
        "lang_label": "🌐 भाषा",
        "gradient_theme": "ग्रेडिएंट थीम",
        "visual_filter": "विज़ुअल फ़िल्टर",
        "frosted": "फ्रॉस्टेड-ग्लास कार्ड (ब्लर)",
        "dna_filter": "🔐 डिजिटल DNA स्कैन फ़िल्टर",
        "look_for": "हम क्या खोजें?",
        "cat_passwords": "पासवर्ड और कोड",
        "cat_contact": "संपर्क जानकारी",
        "cat_school": "स्कूल / जगह",
        "ai_no_key": "Streamlit secrets में GEMINI_API_KEY नहीं मिली। ऐप सरल कीवर्ड मोड में चलेगा।",
        "save_history": "इतिहास इस डिवाइस पर सेव करें (फ़ाइल)",
        "save_history_help": "डिफ़ॉल्ट रूप से बंद। इसे तभी चालू करें जब इस कंप्यूटर को सिर्फ़ आप इस्तेमाल करते हों।",
        "h_situation": "🌍 अपनी स्थिति बताइए",
        "describe": "किसी ऑनलाइन स्थिति के बारे में लिखिए:",
        "placeholder": "उदाहरण: एक दोस्त मुझसे मेरा पासवर्ड माँग रहा है...",
        "attach": "📎 तस्वीर या अपनी आवाज़ जोड़ें (वैकल्पिक)",
        "upload_img": "स्क्रीनशॉट या तस्वीर अपलोड करें",
        "img_caption": "आपकी तस्वीर",
        "img_privacy": "सुझाव: अपलोड करने से पहले नाम, चेहरे, फ़ोन नंबर और पते छिपा दें।",
        "record_audio": "🎙️ वॉइस नोट रिकॉर्ड करें",
        "upload_audio": "या ऑडियो फ़ाइल अपलोड करें / खींचकर छोड़ें",
        "rec_unavailable": "रिकॉर्डिंग के लिए Streamlit 1.39 या नया चाहिए। आप ऑडियो फ़ाइल अपलोड कर सकते हैं।",
        "audio_big": "यह ऑडियो फ़ाइल बहुत बड़ी है (अधिकतम {mb} MB)।",
        "transcribing": "आपका वॉइस नोट सुना जा रहा है...",
        "transcript": "📝 वॉइस नोट में कहा गया:",
        "audio_fail": "ऑडियो समझ नहीं आया। कृपया फिर से कोशिश करें।",
        "voice_tag": "वॉइस नोट",
        "tag_image": "[तस्वीर जुड़ी है]",
        "tag_voice": "[वॉइस नोट]",
        "need_situation": "कृपया पहले कोई स्थिति, तस्वीर या वॉइस नोट दें।",
        "thinking": "AFTERTHINK AI सोच रहा है...",
        "ai_unavailable": "AI अभी उपलब्ध नहीं है, इसलिए कीवर्ड मोड इस्तेमाल हुआ। ({err})",
        "h1": "💜 इमोशन रडार",
        "btn_understand": "स्थिति समझें",
        "signals": "संभावित भावनात्मक संकेत",
        "pressure": "⚠️ इस स्थिति में दबाव हो सकता है।",
        "right_no": "आपको ना कहने और अपनी सीमाएँ तय करने का अधिकार है।",
        "think_feel": "सोचिए कि यह स्थिति आपको कैसा महसूस कराती है। आपकी भावनाएँ मायने रखती हैं।",
        "h2": "🔮 लाइफकास्ट AI",
        "btn_futures": "संभावित भविष्य देखें",
        "three_paths": "निर्णय के तीन संभावित रास्ते",
        "path_a": "रास्ता A",
        "path_b": "रास्ता B",
        "path_c": "रास्ता C",
        "path_a_fb": "जवाब देने से पहले रुकें और सोचें।",
        "path_b_fb": "सम्मानपूर्वक अपनी सीमा तय करें।",
        "path_c_fb": "किसी भरोसेमंद बड़े से मदद माँगें।",
        "caption_scen": "ये संभावित परिदृश्य हैं, भविष्यवाणियाँ नहीं।",
        "sample_post": "सोशल मीडिया पोस्ट का नमूना लिखें:",
        "post_ph": "उदाहरण: मैं ABC स्कूल में पढ़ता हूँ...",
        "upload_post_img": "या पोस्ट का स्क्रीनशॉट अपलोड करें",
        "btn_dna": "मेरा डिजिटल फ़ुटप्रिंट जाँचें",
        "need_post": "कृपया पोस्ट लिखें या स्क्रीनशॉट अपलोड करें।",
        "need_cat": "साइडबार फ़िल्टर में कम से कम एक श्रेणी चुनें।",
        "found_info": "संभावित निजी जानकारी मिली: ",
        "ai_review": "AI समीक्षा: ",
        "no_sens_ai": "AI को कोई स्पष्ट संवेदनशील जानकारी नहीं मिली। इसका मतलब पूरी गोपनीयता की गारंटी नहीं है।",
        "no_sens_kw": "कोई स्पष्ट संवेदनशील कीवर्ड नहीं मिला। इसका मतलब पूरी गोपनीयता की गारंटी नहीं है।",
        "risk_level": "गोपनीयता जोखिम स्तर: {pct}%",
        "safer": "ज़्यादा सुरक्षित रूप: ",
        "h4": "🌉 ह्यूमन ब्रिज",
        "btn_reply": "सम्मानजनक जवाब बनाएँ",
        "suggested": "सुझाया गया जवाब: ",
        "reply_fb": "मैं आपकी बात समझता/समझती हूँ, लेकिन मैं चाहता/चाहती हूँ कि मेरी सीमाओं का सम्मान किया जाए। क्या हम इस पर शांति से बात कर सकते हैं?",
        "kai_intro": "🤗 नमस्ते! मैं काई हूँ, ऑनलाइन सुरक्षित रहने में आपका दोस्ताना AI साथी। कुछ भी पूछिए! मैं AI हूँ, डॉक्टर नहीं। अगर आप असुरक्षित महसूस करें, तो अभी किसी भरोसेमंद बड़े को बताइए।",
        "kai_greeting": "नमस्ते, मैं काई हूँ! 🤖💜 आज आपके मन में क्या है?",
        "starter_0": "किसी ने मुझे बुरा मैसेज भेजा",
        "starter_1": "एक दोस्त ने मेरा पासवर्ड माँगा",
        "starter_2": "मुझे ऑनलाइन अकेला महसूस होता है",
        "starter_3": "क्या यह लिंक खोलना सुरक्षित है?",
        "kai_input": "काई से बात करें...",
        "kai_ph": "उदाहरण: कोई मुझे हमारे ग्रुप चैट से बाहर रखता है",
        "send": "भेजें 💬",
        "kai_need_key": "बात करने के लिए मुझे Streamlit secrets में GEMINI_API_KEY चाहिए। 🔑 तब तक याद रखें: रुकें, जवाब न दें, और किसी भरोसेमंद बड़े को बताएँ। 💜",
        "kai_fail": "अरे, मुझसे कुछ गड़बड़ हो गई और मैं जवाब नहीं दे सका। 😕 कृपया थोड़ी देर में फिर कोशिश करें।",
        "kai_problem": "काई को समस्या हुई। ({err})",
        "kai_typing": "काई लिख रहा है...",
        "kai_alert": "💜 आप मायने रखते हैं। कृपया अभी किसी भरोसेमंद बड़े को बताइए, जैसे माता-पिता, शिक्षक या स्कूल काउंसलर, या अपनी स्थानीय हेल्पलाइन पर कॉल करें।",
        "new_chat": "🧹 काई के साथ नई चैट",
        "hist_empty": "अभी यहाँ कुछ नहीं है। ऊपर कोई फ़ीचर आज़माइए!",
        "hist_show": "दिखाएँ:",
        "hist_all": "सभी फ़ीचर",
        "hist_you": "आपने कहा",
        "hist_ai": "नतीजा",
        "hist_download": "⬇️ इतिहास डाउनलोड करें",
        "hist_clear": "🗑️ इतिहास मिटाएँ",
        "hist_privacy": "इतिहास सिर्फ़ इस ब्राउज़र सेशन में रहता है, जब तक आपने साइडबार में सेव करना चालू न किया हो। तस्वीरें और ऑडियो कभी सेव नहीं होते, सिर्फ़ टेक्स्ट।",
        "f_emotion": "इमोशन रडार",
        "f_lifecast": "लाइफकास्ट AI",
        "f_dna": "डिजिटल DNA",
        "f_bridge": "ह्यूमन ब्रिज",
        "f_kai": "काई से चैट",
        "footer_cap": "समझदारी से सोचें। सुरक्षित रहें। अपनी भलाई की रक्षा करें।",
    },
    # ----------------------------------------------------- KANNADA
    "ಕನ್ನಡ": {
        "colour": "🎨 ವೆಬ್ ಬಣ್ಣ",
        "ext_title": "🧩 ಕೈ ಎಕ್ಸ್‌ಟೆನ್ಶನ್",
        "history": "📜 ಇತಿಹಾಸ",
        "lang_label": "🌐 ಭಾಷೆ",
        "gradient_theme": "ಗ್ರೇಡಿಯಂಟ್ ಥೀಮ್",
        "visual_filter": "ವಿಷುಯಲ್ ಫಿಲ್ಟರ್",
        "frosted": "ಫ್ರಾಸ್ಟೆಡ್-ಗ್ಲಾಸ್ ಕಾರ್ಡ್‌ಗಳು (ಬ್ಲರ್)",
        "dna_filter": "🔐 ಡಿಜಿಟಲ್ DNA ಸ್ಕ್ಯಾನ್ ಫಿಲ್ಟರ್",
        "look_for": "ನಾವು ಏನನ್ನು ಹುಡುಕಬೇಕು?",
        "cat_passwords": "ಪಾಸ್‌ವರ್ಡ್ ಮತ್ತು ಕೋಡ್‌ಗಳು",
        "cat_contact": "ಸಂಪರ್ಕ ವಿವರಗಳು",
        "cat_school": "ಶಾಲೆ / ಸ್ಥಳ",
        "ai_no_key": "Streamlit secrets ನಲ್ಲಿ GEMINI_API_KEY ಇಲ್ಲ. ಆ್ಯಪ್ ಸರಳ ಕೀವರ್ಡ್ ಮೋಡ್‌ನಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತದೆ.",
        "save_history": "ಇತಿಹಾಸವನ್ನು ಈ ಸಾಧನದಲ್ಲಿ ಉಳಿಸಿ (ಫೈಲ್)",
        "save_history_help": "ಡೀಫಾಲ್ಟ್ ಆಗಿ ಆಫ್. ಈ ಕಂಪ್ಯೂಟರ್ ಅನ್ನು ನೀವೊಬ್ಬರೇ ಬಳಸಿದರೆ ಮಾತ್ರ ಆನ್ ಮಾಡಿ.",
        "h_situation": "🌍 ನಿಮ್ಮ ಪರಿಸ್ಥಿತಿ ಹೇಳಿ",
        "describe": "ಆನ್‌ಲೈನ್ ಪರಿಸ್ಥಿತಿಯನ್ನು ವಿವರಿಸಿ:",
        "placeholder": "ಉದಾಹರಣೆ: ಒಬ್ಬ ಸ್ನೇಹಿತ ನನ್ನ ಪಾಸ್‌ವರ್ಡ್ ಕೇಳುತ್ತಿದ್ದಾನೆ...",
        "attach": "📎 ಚಿತ್ರ ಅಥವಾ ನಿಮ್ಮ ಧ್ವನಿ ಸೇರಿಸಿ (ಐಚ್ಛಿಕ)",
        "upload_img": "ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಅಥವಾ ಚಿತ್ರ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ",
        "img_caption": "ನಿಮ್ಮ ಚಿತ್ರ",
        "img_privacy": "ಸಲಹೆ: ಅಪ್‌ಲೋಡ್ ಮಾಡುವ ಮುನ್ನ ಹೆಸರುಗಳು, ಮುಖಗಳು, ಫೋನ್ ಸಂಖ್ಯೆ ಮತ್ತು ವಿಳಾಸಗಳನ್ನು ಮರೆಮಾಡಿ.",
        "record_audio": "🎙️ ಧ್ವನಿ ಟಿಪ್ಪಣಿ ರೆಕಾರ್ಡ್ ಮಾಡಿ",
        "upload_audio": "ಅಥವಾ ಆಡಿಯೋ ಫೈಲ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ / ಎಳೆದು ಬಿಡಿ",
        "rec_unavailable": "ರೆಕಾರ್ಡಿಂಗ್‌ಗೆ Streamlit 1.39 ಅಥವಾ ಹೊಸದು ಬೇಕು. ನೀವು ಆಡಿಯೋ ಫೈಲ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಬಹುದು.",
        "audio_big": "ಆ ಆಡಿಯೋ ಫೈಲ್ ತುಂಬಾ ದೊಡ್ಡದಾಗಿದೆ (ಗರಿಷ್ಠ {mb} MB).",
        "transcribing": "ನಿಮ್ಮ ಧ್ವನಿ ಟಿಪ್ಪಣಿಯನ್ನು ಕೇಳಲಾಗುತ್ತಿದೆ...",
        "transcript": "📝 ಧ್ವನಿ ಟಿಪ್ಪಣಿಯಲ್ಲಿ ಹೇಳಿದ್ದು:",
        "audio_fail": "ಆಡಿಯೋ ಅರ್ಥವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        "voice_tag": "ಧ್ವನಿ ಟಿಪ್ಪಣಿ",
        "tag_image": "[ಚಿತ್ರ ಸೇರಿಸಲಾಗಿದೆ]",
        "tag_voice": "[ಧ್ವನಿ ಟಿಪ್ಪಣಿ]",
        "need_situation": "ದಯವಿಟ್ಟು ಮೊದಲು ಪರಿಸ್ಥಿತಿ, ಚಿತ್ರ ಅಥವಾ ಧ್ವನಿ ಟಿಪ್ಪಣಿ ನೀಡಿ.",
        "thinking": "AFTERTHINK AI ಯೋಚಿಸುತ್ತಿದೆ...",
        "ai_unavailable": "AI ಈಗ ಲಭ್ಯವಿಲ್ಲ, ಆದ್ದರಿಂದ ಕೀವರ್ಡ್ ಮೋಡ್ ಬಳಸಲಾಯಿತು. ({err})",
        "h1": "💜 ಎಮೋಷನ್ ರಾಡಾರ್",
        "btn_understand": "ಪರಿಸ್ಥಿತಿಯನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳಿ",
        "signals": "ಸಂಭಾವ್ಯ ಭಾವನಾತ್ಮಕ ಸೂಚನೆಗಳು",
        "pressure": "⚠️ ಈ ಪರಿಸ್ಥಿತಿಯಲ್ಲಿ ಒತ್ತಡ ಇರಬಹುದು.",
        "right_no": "ಇಲ್ಲ ಎನ್ನುವ ಮತ್ತು ನಿಮ್ಮ ಮಿತಿಗಳನ್ನು ಹೊಂದಿಸುವ ಹಕ್ಕು ನಿಮಗಿದೆ.",
        "think_feel": "ಈ ಪರಿಸ್ಥಿತಿ ನಿಮಗೆ ಹೇಗೆ ಅನಿಸುತ್ತದೆ ಎಂದು ಯೋಚಿಸಿ. ನಿಮ್ಮ ಭಾವನೆಗಳು ಮುಖ್ಯ.",
        "h2": "🔮 ಲೈಫ್‌ಕಾಸ್ಟ್ AI",
        "btn_futures": "ಸಂಭಾವ್ಯ ಭವಿಷ್ಯಗಳನ್ನು ನೋಡಿ",
        "three_paths": "ನಿರ್ಧಾರದ ಮೂರು ಸಂಭಾವ್ಯ ದಾರಿಗಳು",
        "path_a": "ದಾರಿ A",
        "path_b": "ದಾರಿ B",
        "path_c": "ದಾರಿ C",
        "path_a_fb": "ಪ್ರತಿಕ್ರಿಯಿಸುವ ಮುನ್ನ ನಿಲ್ಲಿ ಮತ್ತು ಯೋಚಿಸಿ.",
        "path_b_fb": "ಗೌರವದಿಂದ ನಿಮ್ಮ ಮಿತಿಯನ್ನು ಹೊಂದಿಸಿ.",
        "path_c_fb": "ನಂಬಿಕಸ್ಥ ದೊಡ್ಡವರ ಸಹಾಯ ಕೇಳಿ.",
        "caption_scen": "ಇವು ಸಂಭಾವ್ಯ ಸನ್ನಿವೇಶಗಳು, ಭವಿಷ್ಯವಾಣಿಗಳಲ್ಲ.",
        "sample_post": "ಸಾಮಾಜಿಕ ಮಾಧ್ಯಮ ಪೋಸ್ಟ್‌ನ ಮಾದರಿ ಬರೆಯಿರಿ:",
        "post_ph": "ಉದಾಹರಣೆ: ನಾನು ABC ಶಾಲೆಯಲ್ಲಿ ಓದುತ್ತೇನೆ...",
        "upload_post_img": "ಅಥವಾ ಪೋಸ್ಟ್‌ನ ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ",
        "btn_dna": "ನನ್ನ ಡಿಜಿಟಲ್ ಹೆಜ್ಜೆಗುರುತು ಪರಿಶೀಲಿಸಿ",
        "need_post": "ದಯವಿಟ್ಟು ಪೋಸ್ಟ್ ಬರೆಯಿರಿ ಅಥವಾ ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
        "need_cat": "ಸೈಡ್‌ಬಾರ್ ಫಿಲ್ಟರ್‌ನಲ್ಲಿ ಕನಿಷ್ಠ ಒಂದು ವರ್ಗ ಆರಿಸಿ.",
        "found_info": "ಸಂಭಾವ್ಯ ವೈಯಕ್ತಿಕ ಮಾಹಿತಿ ಪತ್ತೆಯಾಗಿದೆ: ",
        "ai_review": "AI ವಿಮರ್ಶೆ: ",
        "no_sens_ai": "AI ಗೆ ಸ್ಪಷ್ಟ ಸೂಕ್ಷ್ಮ ಮಾಹಿತಿ ಕಂಡುಬಂದಿಲ್ಲ. ಇದು ಗೌಪ್ಯತೆಯ ಖಾತರಿಯಲ್ಲ.",
        "no_sens_kw": "ಸ್ಪಷ್ಟ ಸೂಕ್ಷ್ಮ ಕೀವರ್ಡ್‌ಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ಇದು ಗೌಪ್ಯತೆಯ ಖಾತರಿಯಲ್ಲ.",
        "risk_level": "ಗೌಪ್ಯತೆ ಅಪಾಯ ಮಟ್ಟ: {pct}%",
        "safer": "ಹೆಚ್ಚು ಸುರಕ್ಷಿತ ರೂಪ: ",
        "h4": "🌉 ಹ್ಯೂಮನ್ ಬ್ರಿಡ್ಜ್",
        "btn_reply": "ಗೌರವಯುತ ಉತ್ತರ ರಚಿಸಿ",
        "suggested": "ಸೂಚಿತ ಉತ್ತರ: ",
        "reply_fb": "ನಿಮ್ಮ ಮಾತು ನನಗೆ ಅರ್ಥವಾಗುತ್ತದೆ, ಆದರೆ ನನ್ನ ಮಿತಿಗಳನ್ನು ಗೌರವಿಸಬೇಕೆಂದು ನಾನು ಬಯಸುತ್ತೇನೆ. ನಾವು ಇದರ ಬಗ್ಗೆ ಶಾಂತವಾಗಿ ಮಾತನಾಡಬಹುದೇ?",
        "kai_intro": "🤗 ನಮಸ್ಕಾರ! ನಾನು ಕೈ, ಆನ್‌ಲೈನ್‌ನಲ್ಲಿ ಸುರಕ್ಷಿತವಾಗಿರಲು ನಿಮ್ಮ ಸ್ನೇಹಪರ AI ಗೆಳೆಯ. ಏನು ಬೇಕಾದರೂ ಕೇಳಿ! ನಾನು AI, ವೈದ್ಯನಲ್ಲ. ನಿಮಗೆ ಅಸುರಕ್ಷಿತ ಅನಿಸಿದರೆ, ಈಗಲೇ ನಂಬಿಕಸ್ಥ ದೊಡ್ಡವರಿಗೆ ಹೇಳಿ.",
        "kai_greeting": "ನಮಸ್ಕಾರ, ನಾನು ಕೈ! 🤖💜 ಇಂದು ನಿಮ್ಮ ಮನಸ್ಸಿನಲ್ಲಿ ಏನಿದೆ?",
        "starter_0": "ಯಾರೋ ನನಗೆ ಕೆಟ್ಟ ಸಂದೇಶ ಕಳುಹಿಸಿದರು",
        "starter_1": "ಒಬ್ಬ ಸ್ನೇಹಿತ ನನ್ನ ಪಾಸ್‌ವರ್ಡ್ ಕೇಳಿದ",
        "starter_2": "ನನಗೆ ಆನ್‌ಲೈನ್‌ನಲ್ಲಿ ಒಂಟಿ ಅನಿಸುತ್ತಿದೆ",
        "starter_3": "ಈ ಲಿಂಕ್ ಕ್ಲಿಕ್ ಮಾಡಲು ಸುರಕ್ಷಿತವೇ?",
        "kai_input": "ಕೈ ಜೊತೆ ಮಾತಾಡಿ...",
        "kai_ph": "ಉದಾಹರಣೆ: ಯಾರೋ ನನ್ನನ್ನು ನಮ್ಮ ಗ್ರೂಪ್ ಚಾಟ್‌ನಿಂದ ಹೊರಗಿಡುತ್ತಿದ್ದಾರೆ",
        "send": "ಕಳುಹಿಸಿ 💬",
        "kai_need_key": "ಚಾಟ್ ಮಾಡಲು ನನಗೆ Streamlit secrets ನಲ್ಲಿ GEMINI_API_KEY ಬೇಕು. 🔑 ಅಲ್ಲಿಯವರೆಗೆ ನೆನಪಿಡಿ: ನಿಲ್ಲಿ, ಉತ್ತರಿಸಬೇಡಿ, ಮತ್ತು ನಂಬಿಕಸ್ಥ ದೊಡ್ಡವರಿಗೆ ಹೇಳಿ. 💜",
        "kai_fail": "ಅಯ್ಯೋ, ನನಗೆ ಸಮಸ್ಯೆಯಾಯಿತು, ಉತ್ತರಿಸಲು ಆಗಲಿಲ್ಲ. 😕 ದಯವಿಟ್ಟು ಸ್ವಲ್ಪ ಸಮಯದ ನಂತರ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        "kai_problem": "ಕೈ ಗೆ ಸಮಸ್ಯೆಯಾಯಿತು. ({err})",
        "kai_typing": "ಕೈ ಬರೆಯುತ್ತಿದೆ...",
        "kai_alert": "💜 ನೀವು ಮುಖ್ಯ. ದಯವಿಟ್ಟು ಈಗಲೇ ನಂಬಿಕಸ್ಥ ದೊಡ್ಡವರಿಗೆ ಹೇಳಿ, ಪೋಷಕರು, ಶಿಕ್ಷಕರು ಅಥವಾ ಶಾಲಾ ಸಲಹೆಗಾರರು, ಅಥವಾ ನಿಮ್ಮ ಸ್ಥಳೀಯ ಸಹಾಯವಾಣಿಗೆ ಕರೆ ಮಾಡಿ.",
        "new_chat": "🧹 ಕೈ ಜೊತೆ ಹೊಸ ಚಾಟ್",
        "hist_empty": "ಇನ್ನೂ ಏನೂ ಇಲ್ಲ. ಮೇಲಿನ ಯಾವುದಾದರೂ ವೈಶಿಷ್ಟ್ಯ ಪ್ರಯತ್ನಿಸಿ!",
        "hist_show": "ತೋರಿಸಿ:",
        "hist_all": "ಎಲ್ಲಾ ವೈಶಿಷ್ಟ್ಯಗಳು",
        "hist_you": "ನೀವು ಹೇಳಿದ್ದು",
        "hist_ai": "ಫಲಿತಾಂಶ",
        "hist_download": "⬇️ ಇತಿಹಾಸ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ",
        "hist_clear": "🗑️ ಇತಿಹಾಸ ಅಳಿಸಿ",
        "hist_privacy": "ಸೈಡ್‌ಬಾರ್‌ನಲ್ಲಿ ಉಳಿಸುವುದನ್ನು ಆನ್ ಮಾಡದಿದ್ದರೆ ಇತಿಹಾಸ ಈ ಬ್ರೌಸರ್ ಸೆಷನ್‌ನಲ್ಲಿ ಮಾತ್ರ ಇರುತ್ತದೆ. ಚಿತ್ರಗಳು ಮತ್ತು ಆಡಿಯೋ ಎಂದಿಗೂ ಉಳಿಸಲ್ಪಡುವುದಿಲ್ಲ, ಕೇವಲ ಪಠ್ಯ.",
        "f_emotion": "ಎಮೋಷನ್ ರಾಡಾರ್",
        "f_lifecast": "ಲೈಫ್‌ಕಾಸ್ಟ್ AI",
        "f_dna": "ಡಿಜಿಟಲ್ DNA",
        "f_bridge": "ಹ್ಯೂಮನ್ ಬ್ರಿಡ್ಜ್",
        "f_kai": "ಕೈ ಜೊತೆ ಚಾಟ್",
        "footer_cap": "ಬುದ್ಧಿವಂತಿಕೆಯಿಂದ ಯೋಚಿಸಿ. ಸುರಕ್ಷಿತವಾಗಿರಿ. ನಿಮ್ಮ ಯೋಗಕ್ಷೇಮ ರಕ್ಷಿಸಿ.",
    },
    # ----------------------------------------------------- SPANISH
    "Español": {
        "colour": "🎨 Color de la web",
        "ext_title": "🧩 Extensión de Kai",
        "history": "📜 Historial",
        "lang_label": "🌐 Idioma",
        "gradient_theme": "Tema de degradado",
        "visual_filter": "Filtro visual",
        "frosted": "Tarjetas de cristal esmerilado (desenfoque)",
        "dna_filter": "🔐 Filtro de escaneo de ADN digital",
        "look_for": "¿Qué debemos buscar?",
        "cat_passwords": "Contraseñas y códigos",
        "cat_contact": "Datos de contacto",
        "cat_school": "Escuela / lugar",
        "ai_no_key": "No se encontró GEMINI_API_KEY en Streamlit secrets. La app usa el modo simple de palabras clave.",
        "save_history": "Guardar historial en este dispositivo (archivo)",
        "save_history_help": "Desactivado por defecto. Actívalo solo si eres la única persona que usa este ordenador.",
        "h_situation": "🌍 Cuéntanos tu situación",
        "describe": "Describe una situación en línea:",
        "placeholder": "Ejemplo: Un amigo me está pidiendo mi contraseña...",
        "attach": "📎 Añade una imagen o tu voz (opcional)",
        "upload_img": "Sube una captura o imagen",
        "img_caption": "Tu imagen",
        "img_privacy": "Consejo: oculta nombres, caras, teléfonos y direcciones antes de subirla.",
        "record_audio": "🎙️ Graba una nota de voz",
        "upload_audio": "O sube / arrastra un archivo de audio",
        "rec_unavailable": "La grabación necesita Streamlit 1.39 o superior. Aún puedes subir un archivo de audio.",
        "audio_big": "Ese archivo de audio es demasiado grande (máx. {mb} MB).",
        "transcribing": "Escuchando tu nota de voz...",
        "transcript": "📝 La nota de voz dice:",
        "audio_fail": "No se pudo entender el audio. Inténtalo de nuevo.",
        "voice_tag": "Nota de voz",
        "tag_image": "[imagen adjunta]",
        "tag_voice": "[nota de voz]",
        "need_situation": "Primero escribe una situación, sube una imagen o graba una nota de voz.",
        "thinking": "AFTERTHINK AI está pensando...",
        "ai_unavailable": "La IA no está disponible ahora, así que se usó el modo de palabras clave. ({err})",
        "h1": "💜 Radar de emociones",
        "btn_understand": "Entender la situación",
        "signals": "Posibles señales emocionales",
        "pressure": "⚠️ Esta situación podría implicar presión.",
        "right_no": "Tienes derecho a decir que no y a poner límites personales.",
        "think_feel": "Piensa en cómo te hace sentir esta situación. Tus sentimientos importan.",
        "h2": "🔮 LIFECAST AI",
        "btn_futures": "Explorar posibles futuros",
        "three_paths": "Tres posibles caminos de decisión",
        "path_a": "CAMINO A",
        "path_b": "CAMINO B",
        "path_c": "CAMINO C",
        "path_a_fb": "Haz una pausa y piensa antes de responder.",
        "path_b_fb": "Pon un límite personal con respeto.",
        "path_c_fb": "Pide apoyo a un adulto de confianza.",
        "caption_scen": "Son escenarios posibles, no predicciones.",
        "sample_post": "Escribe una publicación de ejemplo de redes sociales:",
        "post_ph": "Ejemplo: Estudio en la escuela ABC...",
        "upload_post_img": "O sube una captura de una publicación",
        "btn_dna": "Revisar mi huella digital",
        "need_post": "Escribe una publicación de ejemplo o sube una captura.",
        "need_cat": "Elige al menos una categoría en el filtro de la barra lateral.",
        "found_info": "Posible información personal detectada: ",
        "ai_review": "Revisión de la IA: ",
        "no_sens_ai": "La IA no detectó información sensible evidente. Esto no garantiza la privacidad.",
        "no_sens_kw": "No se detectaron palabras clave sensibles evidentes. Esto no garantiza la privacidad.",
        "risk_level": "Nivel de riesgo de privacidad: {pct}%",
        "safer": "Versión más segura: ",
        "h4": "🌉 Puente humano",
        "btn_reply": "Crear una respuesta respetuosa",
        "suggested": "Respuesta sugerida: ",
        "reply_fb": "Entiendo tu punto de vista, pero me gustaría que se respeten mis límites. ¿Podemos hablarlo con calma?",
        "kai_intro": "🤗 ¡Hola! Soy Kai, tu amigo de IA para mantenerte seguro en línea. ¡Pregúntame lo que quieras! Soy una IA, no un médico. Si te sientes inseguro, díselo ahora mismo a un adulto de confianza.",
        "kai_greeting": "¡Hola, soy Kai! 🤖💜 ¿Qué tienes en mente hoy?",
        "starter_0": "Alguien me envió un mensaje cruel",
        "starter_1": "Un amigo me pidió mi contraseña",
        "starter_2": "Me siento excluido en línea",
        "starter_3": "¿Es seguro hacer clic en este enlace?",
        "kai_input": "Habla con Kai...",
        "kai_ph": "Ejemplo: Alguien me deja fuera del chat del grupo",
        "send": "Enviar 💬",
        "kai_need_key": "Necesito GEMINI_API_KEY en Streamlit secrets para chatear. 🔑 Mientras tanto, recuerda: haz una pausa, no respondas y cuéntaselo a un adulto de confianza. 💜",
        "kai_fail": "Oh no, tuve un problema y no pude responder. 😕 Inténtalo de nuevo en un momento.",
        "kai_problem": "Kai tuvo un problema. ({err})",
        "kai_typing": "Kai está escribiendo...",
        "kai_alert": "💜 Tú importas. Cuéntaselo ahora mismo a un adulto de confianza, como tus padres, un profesor o el orientador escolar, o llama a tu línea de ayuda local.",
        "new_chat": "🧹 Nuevo chat con Kai",
        "hist_empty": "Aún no hay nada. ¡Prueba una función de arriba!",
        "hist_show": "Mostrar:",
        "hist_all": "Todas las funciones",
        "hist_you": "Tú dijiste",
        "hist_ai": "Resultado",
        "hist_download": "⬇️ Descargar historial",
        "hist_clear": "🗑️ Borrar historial",
        "hist_privacy": "El historial solo permanece en esta sesión del navegador, salvo que actives el guardado en la barra lateral. Las imágenes y el audio nunca se guardan, solo el texto.",
        "f_emotion": "Radar de emociones",
        "f_lifecast": "LIFECAST AI",
        "f_dna": "ADN digital",
        "f_bridge": "Puente humano",
        "f_kai": "Chat con Kai",
        "footer_cap": "Piensa con sabiduría. Mantente seguro. Protege tu bienestar.",
    },
    # ----------------------------------------------------- FRENCH
    "Français": {
        "colour": "🎨 Couleur du site",
        "ext_title": "🧩 Extension Kai",
        "history": "📜 Historique",
        "lang_label": "🌐 Langue",
        "gradient_theme": "Thème dégradé",
        "visual_filter": "Filtre visuel",
        "frosted": "Cartes en verre dépoli (flou)",
        "dna_filter": "🔐 Filtre d'analyse ADN numérique",
        "look_for": "Que devons-nous chercher ?",
        "cat_passwords": "Mots de passe et codes",
        "cat_contact": "Coordonnées",
        "cat_school": "École / lieu",
        "ai_no_key": "Aucune clé GEMINI_API_KEY trouvée dans Streamlit secrets. L'application utilise le mode simple par mots-clés.",
        "save_history": "Enregistrer l'historique sur cet appareil (fichier)",
        "save_history_help": "Désactivé par défaut. Activez-le seulement si vous êtes la seule personne à utiliser cet ordinateur.",
        "h_situation": "🌍 Raconte-nous ta situation",
        "describe": "Décris une situation en ligne :",
        "placeholder": "Exemple : Un ami me demande mon mot de passe...",
        "attach": "📎 Ajoute une image ou ta voix (facultatif)",
        "upload_img": "Téléverse une capture d'écran ou une image",
        "img_caption": "Ton image",
        "img_privacy": "Astuce : cache les noms, visages, numéros de téléphone et adresses avant de téléverser.",
        "record_audio": "🎙️ Enregistre un message vocal",
        "upload_audio": "Ou téléverse / glisse un fichier audio",
        "rec_unavailable": "L'enregistrement demande Streamlit 1.39 ou plus récent. Tu peux quand même téléverser un fichier audio.",
        "audio_big": "Ce fichier audio est trop volumineux (max {mb} Mo).",
        "transcribing": "J'écoute ton message vocal...",
        "transcript": "📝 Le message vocal dit :",
        "audio_fail": "Impossible de comprendre l'audio. Réessaie.",
        "voice_tag": "Message vocal",
        "tag_image": "[image jointe]",
        "tag_voice": "[message vocal]",
        "need_situation": "Saisis d'abord une situation, une image ou un message vocal.",
        "thinking": "AFTERTHINK AI réfléchit...",
        "ai_unavailable": "L'IA n'est pas disponible pour le moment, le mode mots-clés a donc été utilisé. ({err})",
        "h1": "💜 Radar des émotions",
        "btn_understand": "Comprendre la situation",
        "signals": "Signaux émotionnels possibles",
        "pressure": "⚠️ Cette situation peut impliquer de la pression.",
        "right_no": "Tu as le droit de dire non et de fixer tes limites personnelles.",
        "think_feel": "Pense à ce que cette situation te fait ressentir. Tes sentiments comptent.",
        "h2": "🔮 LIFECAST AI",
        "btn_futures": "Explorer les futurs possibles",
        "three_paths": "Trois chemins de décision possibles",
        "path_a": "CHEMIN A",
        "path_b": "CHEMIN B",
        "path_c": "CHEMIN C",
        "path_a_fb": "Fais une pause et réfléchis avant de répondre.",
        "path_b_fb": "Fixe une limite personnelle avec respect.",
        "path_c_fb": "Demande l'aide d'un adulte de confiance.",
        "caption_scen": "Ce sont des scénarios possibles, pas des prédictions.",
        "sample_post": "Saisis un exemple de publication sur les réseaux sociaux :",
        "post_ph": "Exemple : J'étudie à l'école ABC...",
        "upload_post_img": "Ou téléverse une capture d'une publication",
        "btn_dna": "Vérifier mon empreinte numérique",
        "need_post": "Saisis une publication ou téléverse une capture d'écran.",
        "need_cat": "Choisis au moins une catégorie dans le filtre de la barre latérale.",
        "found_info": "Informations personnelles possibles détectées : ",
        "ai_review": "Analyse de l'IA : ",
        "no_sens_ai": "L'IA n'a détecté aucune information sensible évidente. Cela ne garantit pas la confidentialité.",
        "no_sens_kw": "Aucun mot-clé sensible évident détecté. Cela ne garantit pas la confidentialité.",
        "risk_level": "Niveau de risque pour la vie privée : {pct}%",
        "safer": "Version plus sûre : ",
        "h4": "🌉 Pont humain",
        "btn_reply": "Créer une réponse respectueuse",
        "suggested": "Réponse suggérée : ",
        "reply_fb": "Je comprends ton point de vue, mais j'aimerais que mes limites soient respectées. Pouvons-nous en discuter calmement ?",
        "kai_intro": "🤗 Salut ! Je suis Kai, ton copain IA pour rester en sécurité en ligne. Pose-moi toutes tes questions ! Je suis une IA, pas un médecin. Si tu te sens en danger, parle tout de suite à un adulte de confiance.",
        "kai_greeting": "Salut, je suis Kai ! 🤖💜 À quoi penses-tu aujourd'hui ?",
        "starter_0": "Quelqu'un m'a envoyé un message méchant",
        "starter_1": "Un ami m'a demandé mon mot de passe",
        "starter_2": "Je me sens exclu en ligne",
        "starter_3": "Ce lien est-il sûr ?",
        "kai_input": "Parle à Kai...",
        "kai_ph": "Exemple : Quelqu'un me laisse toujours de côté dans notre groupe de discussion",
        "send": "Envoyer 💬",
        "kai_need_key": "J'ai besoin de GEMINI_API_KEY dans Streamlit secrets pour discuter. 🔑 En attendant, souviens-toi : fais une pause, ne réponds pas et parle à un adulte de confiance. 💜",
        "kai_fail": "Oh non, j'ai eu un problème et je n'ai pas pu répondre. 😕 Réessaie dans un instant.",
        "kai_problem": "Kai a eu un problème. ({err})",
        "kai_typing": "Kai écrit...",
        "kai_alert": "💜 Tu comptes. Parle tout de suite à un adulte de confiance, comme un parent, un enseignant ou le conseiller de l'école, ou appelle ta ligne d'aide locale.",
        "new_chat": "🧹 Nouvelle discussion avec Kai",
        "hist_empty": "Rien ici pour l'instant. Essaie une fonction ci-dessus !",
        "hist_show": "Afficher :",
        "hist_all": "Toutes les fonctions",
        "hist_you": "Tu as dit",
        "hist_ai": "Résultat",
        "hist_download": "⬇️ Télécharger l'historique",
        "hist_clear": "🗑️ Effacer l'historique",
        "hist_privacy": "L'historique reste uniquement dans cette session du navigateur, sauf si tu as activé l'enregistrement dans la barre latérale. Les images et l'audio ne sont jamais conservés, seulement le texte.",
        "f_emotion": "Radar des émotions",
        "f_lifecast": "LIFECAST AI",
        "f_dna": "ADN numérique",
        "f_bridge": "Pont humain",
        "f_kai": "Discussion avec Kai",
        "footer_cap": "Réfléchis bien. Reste en sécurité. Protège ton bien-être.",
    },
}


# Strings that are translated automatically for every language
UI["English"].update({
    "name_emoti": "EmotiGuide",
    "name_kai": "ChatWithKai",
    "name_post": "BeforeYouPost",
    "name_history": "MyHistory",
    "name_dna": "Digital DNA",
    "tr_busy": "Translating...",
    "tr_warn": "Translation is unavailable right now, so some text is in English.",
    "motto": "Think Safer. Surf Safer. Be Safer.",
    "btn_home": "⬅️ Home",
    "tile_emoti": "Human Bridge, LIFECAST AI, Emotion Radar",
    "tile_kai": "Talk to Kai, your AI buddy",
    "tile_post": "Digital DNA",
    "tile_history": "See what you checked earlier",
})

CRISIS_ENGLISH = 8  # the first entries of KAI_CRISIS_WORDS are English
UI["English"].update({f"crisis_{i}": phrase for i, phrase
                      in enumerate(KAI_CRISIS_WORDS[:CRISIS_ENGLISH])})

# Every language Google Translate supports, after the hand-written ones
GOOGLE_CODES = GoogleTranslator().get_supported_languages(as_dict=True)
for _name in sorted(GOOGLE_CODES):
    if _name.title() not in LANGUAGES.values():
        LANGUAGES[_name.title()] = _name.title()

# Words that must stay as they are during translation
KEEP = re.compile(r"\{\w+\}|AfterThink AI|LIFECAST AI|Kai\b|Gemini|Chrome")


def translate_one(text, code):
    """Translate one string while protecting names and {placeholders}."""
    kept = []

    def hide(match):
        kept.append(match.group(0))
        return "{%d}" % (len(kept) - 1)

    result = GoogleTranslator(source="en", target=code).translate(
        KEEP.sub(hide, text))
    for number, original in enumerate(kept):
        token = "{%d}" % number
        if not result or token not in result:
            return text  # damaged in translation: keep English
        result = result.replace(token, original)
    return result or text


@st.cache_resource
def translation_store():
    """Finished translations, shared by all visitors: {language: {key: text}}."""
    return {}


def gemini_translate(language, missing):
    """First choice: Gemini sees whole groups of text, so it reads naturally."""
    client = get_client()
    if client is None:
        return {}
    # Safety phrases go separately, so a refusal there cannot block the menus
    ui = [item for item in missing if not item[0].startswith("crisis_")]
    safety = [item for item in missing if item[0].startswith("crisis_")]
    groups = [ui[n:n + 70] for n in range(0, len(ui), 70)] + [safety]

    result = {}
    for group in groups:
        if not group:
            continue
        english = dict(group)
        try:
            reply = client.models.generate_content(
                model=MODEL_NAME,
                contents=(
                    f"You are localising an online-safety app for young people "
                    f"into {language}. Translate every value of this JSON into "
                    f"simple, natural, everyday {language}, as a native speaker "
                    "would say it, not word for word. The keys show where each "
                    "text is used: btn_ is a button, ph_ or _ph is an example "
                    "hint, w_ is a word to detect in posts, crisis_ is a phrase "
                    "to detect so that help can be offered. Keep keys, emojis, "
                    "markdown, numbers, {placeholders} and the names AfterThink "
                    "AI and Kai unchanged. Reply with JSON only.\n"
                    + json.dumps(english, ensure_ascii=False)),
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"),
            )
            data = json.loads(reply.text)
            result.update({
                key: text for key, text in data.items()
                if key in english and isinstance(text, str) and text.strip()
                and all(mark in text
                        for mark in re.findall(r"\{\w+\}", english[key]))
            })
        except Exception:
            continue  # the backup translator fills this group
    return result


def google_translate(code, missing):
    """Backup: deep-translator. Keeps whatever succeeds."""
    def attempt(item):
        try:
            text = translate_one(item[1], code)
        except Exception:
            return item[0], None
        return item[0], text

    # Test one string first, so a blocked service does not cost many requests
    first = attempt(missing[0])
    if first[1] is None:
        return {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = [first, *pool.map(attempt, missing[1:])]
    return {key: text for key, text in results if text}


def load_translations():
    """Fill in whatever the chosen language does not already have."""
    lang = st.session_state.get("lang_display", "English")
    st.session_state.auto_ui = {}
    if lang == "English":
        return
    done = translation_store().setdefault(lang, {})
    st.session_state.auto_ui = done
    missing = [(key, text) for key, text in UI["English"].items()
               if key not in UI.get(lang, {}) and key not in done
               and not key.startswith("crisis_")]
    missing += [(key, text) for key, text in UI["English"].items()
                if key.startswith("crisis_") and key not in done]
    failed = translation_store().setdefault("_failed", {})
    if missing and time.time() - failed.get(lang, 0) < 60:  # don't hammer
        st.warning(UI.get(lang, {}).get("tr_warn") or UI["English"]["tr_warn"])
        return
    if not missing:
        return

    with st.spinner(UI.get(lang, {}).get("tr_busy", "Translating...")):
        language = LANGUAGES[lang]
        done.update(gemini_translate(language, missing))
        rest = [item for item in missing if item[0] not in done]
        if rest:
            done.update(google_translate(GOOGLE_CODES[language.lower()], rest))

    # Warn only if something people can actually see is still in English
    if any(key not in done and not key.startswith(("crisis_", "w_"))
           for key, _ in missing):
        failed[lang] = time.time()
        st.warning(UI.get(lang, {}).get("tr_warn") or UI["English"]["tr_warn"])


# ============================================================
# 3. HELPERS: language, safety, history, text, media
# ============================================================
def t(key, **kwargs):
    """Translate a UI string (falls back to English if missing)."""
    lang = st.session_state.get("lang_display", "English")
    text = (UI.get(lang, {}).get(key)
            or st.session_state.get("auto_ui", {}).get(key)
            or UI["English"].get(key, key))
    return text.format(**kwargs) if kwargs else text


def ai_language():
    return LANGUAGES[st.session_state.get("lang_display", "English")]


def lang_note():
    """Tells Gemini which language to write in."""
    return (f"Write every text value / reply in {ai_language()}. "
            "Keep JSON keys exactly as given (in English).")


def is_crisis(text):
    low = (text or "").lower()
    # also check the phrases auto-translated into the chosen language
    extra = [t(f"crisis_{i}").lower() for i in range(CRISIS_ENGLISH)]
    return any(word in low for word in KAI_CRISIS_WORDS + extra)


def show_crisis_if_needed(text):
    if is_crisis(text):
        st.error(t("kai_alert"))


# ---------------- Presidio privacy shield ----------------
def pii_label(entity):
    """Readable (translated) name for a Presidio entity type."""
    return t(ENTITY_UI_KEY.get(entity, "pii_id"))


def pii_labels(matches):
    """Unique readable names for a list of Presidio matches."""
    seen = []
    for match in matches:
        label = pii_label(match.entity_type)
        if label not in seen:
            seen.append(label)
    return seen


def redact_for_ai(text):
    """Hide personal details before text goes to Gemini or the history."""
    if not text or not st.session_state.get("redact_ai", True):
        return text
    matches = find_pii(text, list(DNA_WORDS))
    return mask_text(text, matches, pii_label) if matches else text


def load_history_file():
    try:
        if HISTORY_PATH.exists():
            data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return [e for e in data
                        if e.get("feature") in FEATURE_KEYS][-MAX_HISTORY:]
    except Exception:
        pass
    return []


def save_history_file():
    if not st.session_state.get("persist_history"):
        return
    try:
        HISTORY_PATH.write_text(
            json.dumps(st.session_state.history, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def init_history():
    persist = st.session_state.get("persist_history", False)
    if "history" not in st.session_state:
        st.session_state.history = []
    if persist and not st.session_state.get("history_loaded_from_file"):
        old = load_history_file()
        st.session_state.history = (old + st.session_state.history)[-MAX_HISTORY:]
        st.session_state.history_loaded_from_file = True


def local_now():
    """Current time where the visitor is (the server itself runs on UTC)."""
    try:
        zone = ZoneInfo(st.context.timezone or "Asia/Kolkata")
    except Exception:
        zone = timezone(timedelta(hours=5, minutes=30))  # India time
    return datetime.now(zone)


def log_history(feature, user_input, output):
    """Store a text-only record of what the user did."""
    st.session_state.history.append({
        "time": local_now().strftime("%Y-%m-%d %H:%M"),
        "feature": feature,
        "language": st.session_state.get("lang_display", "English"),
        "input": (user_input or "")[:400],
        "output": (output or "")[:800],
    })
    st.session_state.history = st.session_state.history[-MAX_HISTORY:]
    save_history_file()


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


AUDIO_MIME = {
    "wav": "audio/wav",
    "mp3": "audio/mp3",
    "ogg": "audio/ogg",
    "flac": "audio/flac",
    "aac": "audio/aac",
    "m4a": "audio/mp4",
    "webm": "audio/webm",
}


@st.cache_data(show_spinner=False)
def _load_image_from_bytes(raw_bytes: bytes):
    try:
        img = Image.open(io.BytesIO(raw_bytes))
        img.thumbnail((1280, 1280))
        return img.convert("RGB")
    except Exception:
        return None


def load_image(uploaded):
    """Open an uploaded picture, shrink it, and return a cached PIL image."""
    if uploaded is None:
        return None
    return _load_image_from_bytes(uploaded.getvalue())


def describe_input(text, image):
    """Short text-only summary for the history log."""
    summary = text or ""
    if image is not None:
        summary += " " + t("tag_image")
    return summary.strip()


# ============================================================
# 4. GEMINI
# ============================================================
@st.cache_resource
def _cached_gemini_client(key: str):
    return genai.Client(
        api_key=key,
        http_options=types.HttpOptions(api_version="v1beta"),
    )


def get_client():
    """Return a cached v1beta Gemini client when an API key is configured."""
    if not API_KEY:
        return None
    return _cached_gemini_client(API_KEY)


def _image_to_part(image):
    """Convert a PIL image into a Gemini inline bytes Part."""
    if image is None:
        return None
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="JPEG", quality=88)
    return types.Part.from_bytes(data=buffer.getvalue(), mime_type="image/jpeg")


def plain_text(reply):
    """Remove code fences / JSON wrapping the AI sometimes adds to a reply."""
    text = (reply or "").strip()
    if "{" in text and (text.startswith(("{", "```")) or "```json" in text):
        start, end = text.find("{"), text.rfind("}")
        body = text[start:end + 1]
        try:
            data = json.loads(body, strict=False)
            values = [v for v in data.values() if isinstance(v, str)]
            if values:
                return "\n\n".join(values).strip()
        except (ValueError, AttributeError):
            found = re.search(r':\s*"((?:\\.|[^"\\])*)"', text)
            if found:
                return found.group(1).strip()
    return re.sub(r"^```\w*\s*|\s*```$", "", text).strip()


def ask_ai(prompt, as_json=False, image=None):
    """Send a prompt and optional picture to Gemini. Returns text or None."""
    client = get_client()
    if client is None:
        return None
    try:
        contents = []
        image_part = _image_to_part(image)
        if image_part is not None:
            contents.append(image_part)
        contents.append(prompt)

        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT + " " + lang_note(),
            temperature=0.7,
            response_mime_type="application/json" if as_json else "text/plain",
        )
        with st.spinner(t("thinking")):
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=contents,
                config=config,
            )
        if as_json:
            return (response.text or "").strip()
        return plain_text(response.text)
    except Exception as error:
        st.warning(t("ai_unavailable", err=type(error).__name__))
        return None


def ask_ai_json(prompt, image=None):
    """Ask Gemini for JSON and parse the returned object."""
    response_text = ask_ai(prompt, as_json=True, image=image)
    if response_text is None:
        return None
    try:
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", response_text.strip())
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def ask_kai(history, image=None, audio_bytes=None, audio_mime=None):
    """Send Kai's multi-turn conversation and optional image/audio to Gemini."""
    client = get_client()
    if client is None:
        return None
    try:
        gemini_contents = []
        for index, item in enumerate(history):
            role = "model" if item.get("role") == "assistant" else "user"
            parts = [types.Part.from_text(text=item.get("content", ""))]
            # Attach media only to the newest user turn.
            if index == len(history) - 1 and role == "user":
                image_part = _image_to_part(image)
                if image_part is not None:
                    parts.append(image_part)
                if audio_bytes:
                    parts.append(types.Part.from_bytes(
                        data=audio_bytes,
                        mime_type=audio_mime or "audio/wav",
                    ))
                    parts.append(types.Part.from_text(
                        text="Understand the attached audio directly. Detect the language being spoken. "
                             "Reply in that same language. Do not require an English transcript."
                    ))
            gemini_contents.append(types.Content(role=role, parts=parts))

        language_rule = (
            "Automatically identify the language of the latest user message. "
            "Reply in exactly that same language, including when it is Hindi, Kannada, "
            "Tamil, Telugu, Bengali, Marathi, Spanish, French, German, Portuguese, "
            "English, or a mixture. If the message is mixed-language, naturally mirror "
            "the user's mix. Do not force the app's selected interface language. "
            "If the latest message is an image or audio, infer the language from any "
            "text or speech in it when possible."
        )
        config = types.GenerateContentConfig(
            system_instruction=KAI_PROMPT + " " + language_rule,
            temperature=0.8,
        )
        with st.spinner(t("kai_typing")):
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=gemini_contents,
                config=config,
            )
        return plain_text(response.text)
    except Exception as error:
        st.warning(t("kai_problem", err=type(error).__name__))
        return None


def transcribe(audio_bytes, mime):
    """Transcribe a voice note with Gemini. Cached per recording."""
    client = get_client()
    if client is None:
        return ""
    cache = st.session_state.setdefault("transcripts", {})
    digest = hashlib.md5(audio_bytes).hexdigest()
    if digest in cache:
        return cache[digest]
    try:
        with st.spinner(t("transcribing")):
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=[
                    types.Part.from_bytes(data=audio_bytes, mime_type=mime),
                    "Transcribe this voice note accurately. Return only the spoken words with no extra commentary.",
                ],
            )
        transcript = (response.text or "").strip()
    except Exception:
        st.warning(t("audio_fail"))
        transcript = ""
    cache[digest] = transcript
    return transcript


# ============================================================
# 5. KAI VOICE (browser speech, no audio files)
# ============================================================
_SCRIPT_LANGS = [
    (r"[\u0900-\u097F]", "hi-IN"),   # Devanagari (Hindi / Marathi)
    (r"[\u0C80-\u0CFF]", "kn-IN"),   # Kannada
    (r"[\u0B80-\u0BFF]", "ta-IN"),   # Tamil
    (r"[\u0C00-\u0C7F]", "te-IN"),   # Telugu
    (r"[\u0980-\u09FF]", "bn-IN"),   # Bengali
]

_LATIN_LANG_BY_UI = {
    "Spanish": "es-ES",
    "French": "fr-FR",
    "German": "de-DE",
    "Portuguese": "pt-BR",
}


def _clean_for_speech(text):
    """Remove emojis and markdown symbols so the voice sounds natural."""
    text = re.sub(r"[\U00010000-\U0010FFFF\u2600-\u27BF\uFE0F\u200d]", "", text or "")
    text = re.sub(r"[*_`#>~]+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:3800]


def _guess_speech_lang(text):
    for pattern, code in _SCRIPT_LANGS:
        if re.search(pattern, text):
            if code == "hi-IN" and ai_language() == "Marathi":
                return "mr-IN"
            return code
    if ai_language() in _LATIN_LANG_BY_UI and re.search(r"[A-Za-z]", text):
        # Latin-script text: use the selected language only if the text
        # looks like it (accented letters), otherwise default to English.
        if re.search(r"[áéíóúñüàâçèêëîïôùûäöß¿¡ãõ]", text.lower()):
            return _LATIN_LANG_BY_UI[ai_language()]
    if ai_language() not in ("English", "Hindi", "Kannada", "Tamil", "Telugu",
                             "Bengali", "Marathi", *_LATIN_LANG_BY_UI):
        return GOOGLE_CODES[ai_language().lower()]
    return "en-US"


def speak_in_browser(text):
    """Speak `text` using the browser's own voice. Empty text = stop talking."""
    clean = _clean_for_speech(text)
    payload = json.dumps({
        "text": clean,
        "lang": _guess_speech_lang(clean) if clean else "en-US",
        "run": time.time(),
    })
    components.html(
        """
<script>
(function () {
  const d = __PAYLOAD__;
  let w = window;
  try { if (window.parent && window.parent.speechSynthesis) { w = window.parent; } } catch (e) {}
  const synth = w.speechSynthesis;
  if (!synth) { return; }
  synth.cancel();
  if (!d.text) { return; }
  let started = false;
  function go() {
    if (started) { return; }
    started = true;
    const u = new w.SpeechSynthesisUtterance(d.text);
    u.lang = d.lang;
    const base = d.lang.split('-')[0].toLowerCase();
    const voices = synth.getVoices();
    const v = voices.find(x => x.lang === d.lang) ||
              voices.find(x => x.lang.toLowerCase().startsWith(base));
    if (v) { u.voice = v; }
    u.rate = 1.0;
    u.pitch = 1.0;
    synth.speak(u);
  }
  if (synth.getVoices().length === 0) {
    synth.onvoiceschanged = function () { synth.onvoiceschanged = null; go(); };
    setTimeout(go, 700);
  } else {
    go();
  }
})();
</script>
""".replace("__PAYLOAD__", payload),
        height=0,
    )


# ============================================================
# 6. CHROME EXTENSION
# ============================================================
def build_kai_extension_zip():
    manifest = {
        "manifest_version": 3,
        "name": "Kai Anywhere - AFTERTHINK AI",
        "version": "1.2.0",
        "description": "Open Kai from supported webpages with an optional Website Access Mode toggle.",
        "permissions": ["storage", "tabs"],
        "host_permissions": ["<all_urls>"],
        "background": {
            "service_worker": "background.js"
        },
        "content_scripts": [{
            "matches": ["<all_urls>"],
            "js": ["content.js"],
            "run_at": "document_idle"
        }]
    }

    background_js = r'''chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message && message.type === 'OPEN_KAI_TAB' && typeof message.url === 'string') {
    chrome.tabs.create({ url: message.url, active: true }, (tab) => {
      if (chrome.runtime.lastError || !tab) {
        sendResponse({ ok: false, error: chrome.runtime.lastError?.message || 'Could not open tab' });
      } else {
        sendResponse({ ok: true, tabId: tab.id });
      }
    });
    return true;
  }
});'''

    content_js = r'''(() => {
  if (window.__afterthinkKaiInstalled) return;
  window.__afterthinkKaiInstalled = true;

  const getPrefs = () => new Promise(resolve => {
    chrome.storage.local.get(['kaiAppUrl', 'kaiWebsiteAccessMode'], data => {
      resolve({
        appUrl: data.kaiAppUrl || '',
        websiteAccessMode: Boolean(data.kaiWebsiteAccessMode)
      });
    });
  });

  const setPrefs = (patch) => new Promise(resolve => {
    chrome.storage.local.set(patch, () => resolve());
  });

  const dock = document.createElement('div');
  dock.setAttribute('data-afterthink-kai-dock', 'true');
  Object.assign(dock.style, {
    position: 'fixed', right: '22px', bottom: '22px', zIndex: '2147483647',
    display: 'flex', alignItems: 'center', gap: '8px',
    padding: '6px 10px', borderRadius: '999px',
    background: 'rgba(15, 10, 35, 0.92)',
    border: '1px solid rgba(255, 255, 255, 0.24)',
    boxShadow: '0 6px 24px rgba(0, 0, 0, 0.4)',
    font: '600 13px system-ui, -apple-system, sans-serif', color: '#fff'
  });

  const modeBtn = document.createElement('button');
  modeBtn.type = 'button';
  Object.assign(modeBtn.style, {
    border: '1px solid rgba(255, 255, 255, 0.25)',
    borderRadius: '999px', padding: '7px 12px',
    cursor: 'pointer', font: '600 12px system-ui, -apple-system, sans-serif',
    color: '#fff', transition: 'background 0.15s ease, opacity 0.15s ease'
  });

  const askBtn = document.createElement('button');
  askBtn.type = 'button';
  askBtn.textContent = '💜 Ask Kai';
  askBtn.setAttribute('aria-label', 'Ask Kai');
  Object.assign(askBtn.style, {
    border: '0', borderRadius: '999px', padding: '10px 16px',
    background: 'linear-gradient(120deg,#6d28d9,#ec4899)', color: '#fff',
    font: '600 14px system-ui, -apple-system, sans-serif', cursor: 'pointer',
    boxShadow: '0 4px 16px rgba(0, 0, 0, 0.3)'
  });

  let websiteAccessMode = false;

  const renderModeBtn = () => {
    if (websiteAccessMode) {
      modeBtn.textContent = '🌐 Site Access: ON';
      modeBtn.title = 'Website Access Mode is ON: Kai can read selected/page text and URL when you click Ask Kai. Click to turn OFF.';
      modeBtn.style.background = 'rgba(16, 185, 129, 0.28)';
      modeBtn.style.borderColor = 'rgba(52, 211, 153, 0.7)';
    } else {
      modeBtn.textContent = '🔒 Site Access: OFF';
      modeBtn.title = 'Website Access Mode is OFF: Kai will NOT access website text or URLs. Click to enable when you want.';
      modeBtn.style.background = 'rgba(255, 255, 255, 0.10)';
      modeBtn.style.borderColor = 'rgba(255, 255, 255, 0.22)';
    }
  };

  getPrefs().then(({ websiteAccessMode: savedMode }) => {
    websiteAccessMode = savedMode;
    renderModeBtn();
  });

  modeBtn.addEventListener('click', async (e) => {
    e.stopPropagation();
    websiteAccessMode = !websiteAccessMode;
    await setPrefs({ kaiWebsiteAccessMode: websiteAccessMode });
    renderModeBtn();
  });

  const buildTargetUrl = (rawUrl, canAccessSite, selected) => {
    const target = new URL(rawUrl.trim());
    if (canAccessSite) {
      if (selected) {
        target.searchParams.set(
          'kai_prompt',
          'Help me understand this selected website text safely: ' + selected.slice(0, 5000)
        );
      } else {
        const pageSnippet = (document.body?.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 3500);
        target.searchParams.set(
          'kai_prompt',
          'Help me understand this webpage safely: ' + document.title + ' (' + location.href + ')' +
          (pageSnippet ? ' — Excerpt: ' + pageSnippet : '')
        );
      }
    } else {
      target.searchParams.set(
        'kai_prompt',
        'Hi Kai! Website Access Mode is currently OFF, so I am chatting without sharing this webpage.'
      );
    }
    return target.toString();
  };

  askBtn.addEventListener('click', async () => {
    const prefs = await getPrefs();
    const canAccessSite = Boolean(prefs.websiteAccessMode);
    const selected = canAccessSite ? (window.getSelection()?.toString() || '').trim() : '';

    let appUrl = (prefs.appUrl || '').trim();
    if (!appUrl) {
      const entered = prompt('Paste your deployed AFTERTHINK AI app URL (https://...):', '');
      if (!entered) return;
      appUrl = entered.trim();
      if (!/^https?:\/\//i.test(appUrl)) {
        alert('Please enter a full URL beginning with https:// or http://');
        return;
      }
      await setPrefs({ kaiAppUrl: appUrl });
    }

    let finalUrl = '';
    try {
      finalUrl = buildTargetUrl(appUrl, canAccessSite, selected);
    } catch (e) {
      alert('The saved app URL is not valid. Updating URL...');
      const resetUrl = prompt('Paste your valid deployed AFTERTHINK AI app URL (https://...):', appUrl);
      if (!resetUrl || !/^https?:\/\//i.test(resetUrl.trim())) return;
      appUrl = resetUrl.trim();
      await setPrefs({ kaiAppUrl: appUrl });
      try {
        finalUrl = buildTargetUrl(appUrl, canAccessSite, selected);
      } catch (e2) {
        alert('Could not open URL.');
        return;
      }
    }

    try {
      chrome.runtime.sendMessage({ type: 'OPEN_KAI_TAB', url: finalUrl }, (res) => {
        if (chrome.runtime.lastError || !res || !res.ok) {
          const link = document.createElement('a');
          link.href = finalUrl;
          link.target = '_blank';
          link.rel = 'noopener noreferrer';
          document.body.appendChild(link);
          link.click();
          link.remove();
        }
      });
    } catch (e) {
      window.open(finalUrl, '_blank', 'noopener,noreferrer');
    }
  });

  dock.appendChild(modeBtn);
  dock.appendChild(askBtn);
  document.documentElement.appendChild(dock);
})();'''

    readme = """KAI ANYWHERE - INSTALLATION & WEBSITE ACCESS MODE

1. Extract this ZIP to a folder.
2. Open chrome://extensions in Google Chrome.
3. Turn on Developer mode.
4. Choose Load unpacked and select the extracted folder.
5. Open a normal webpage. A floating bar appears with:
   - 🔒 Site Access: OFF / 🌐 Site Access: ON (toggle Website Access Mode whenever you want)
   - 💜 Ask Kai (opens your deployed AFTERTHINK AI app in a new tab)
6. When Website Access Mode is OFF, no webpage text, selection, or URL is sent to Kai.
7. When Website Access Mode is ON, clicking Ask Kai sends your selected text (or page title, URL, and page excerpt if nothing is selected) to your deployed AFTERTHINK AI app.

The extension opens your own deployed AFTERTHINK AI app in a new tab; it does not contain your Gemini API key. The app must be deployed and reachable. Browser-internal pages (chrome://), Chrome Web Store pages, and some protected pages do not allow extensions to inject controls.
"""

    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, indent=2))
        archive.writestr("background.js", background_js)
        archive.writestr("content.js", content_js)
        archive.writestr("README.txt", readme)
    return output.getvalue()


# ============================================================
# 7. STYLING
# ============================================================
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

def apply_style(theme, visual_filter, blur_cards):
    c1, c2, c3 = THEMES[theme]
    card_blur = "blur(10px)" if blur_cards else "none"
    css = """
<style>
:root { color-scheme: dark; }
html, body, .stApp { color-scheme: dark; }
header[data-testid="stHeader"] { background: transparent !important; }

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

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(0,0,0,0.80), __C2__AA, rgba(0,0,0,0.80));
    backdrop-filter: blur(8px);
    border-right: 1px solid rgba(255,255,255,0.12);
}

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
.hero p { color: #f5f3ff; margin: 8px 0 0 0; font-size: 1.2rem; font-weight: 600; }

/* three main categories */
div[data-baseweb="tab-list"] { gap: 8px; }
button[data-baseweb="tab"] {
    flex: 1;
    min-height: 3.2rem;
    border-radius: 14px;
    background: rgba(10, 10, 30, 0.55);
    border: 1px solid rgba(255,255,255,0.22);
}
button[data-baseweb="tab"] p { font-size: 1.05rem; font-weight: 700; }
button[data-baseweb="tab"][aria-selected="true"] { background: __C2__; }

.stApp h2 {
    background: linear-gradient(90deg, #ffffff, __C3__, #fde68a, #ffffff);
    background-size: 300% 100%;
    animation: textShift 10s linear infinite;
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
}

.stApp, .stApp p, .stApp label, .stMarkdown, .stCaption {
    color: #f8fafc !important;
}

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

div[data-testid="stFileUploader"] section,
div[data-testid="stAudioInput"] {
    background: rgba(10, 10, 30, 0.50) !important;
    backdrop-filter: __BLUR__;
    border-radius: 14px !important;
    border: 1px dashed rgba(255,255,255,0.30) !important;
}
div[data-testid="stExpander"] {
    background: rgba(10, 10, 30, 0.45);
    backdrop-filter: __BLUR__;
    border-radius: 14px;
    border: 1px solid rgba(255,255,255,0.18);
}

div[data-testid="stAlert"] {
    background: rgba(10, 10, 30, 0.50) !important;
    backdrop-filter: __BLUR__;
    border-radius: 14px;
    border: 1px solid rgba(255,255,255,0.22);
    box-shadow: 0 4px 18px rgba(0,0,0,0.35);
}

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

.stProgress > div > div > div > div,
div[data-testid="stProgress"] div[role="progressbar"] > div {
    background: linear-gradient(90deg, #34d399, #fbbf24, #f87171) !important;
}

div.stButton > button, div[data-testid="stFormSubmitButton"] > button,
div[data-testid="stDownloadButton"] > button {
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
div.stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover,
div[data-testid="stDownloadButton"] > button:hover {
    transform: translateY(-2px);
    background-position: 100% 0;
    filter: brightness(1.15) saturate(1.2) drop-shadow(0 0 8px rgba(236,72,153,0.8));
    color: white;
}

hr {
    border: 0 !important;
    height: 2px !important;
    background: linear-gradient(90deg, transparent, __C3__, __C2__, transparent) !important;
}

::-webkit-scrollbar { width: 10px; }
::-webkit-scrollbar-track { background: rgba(0,0,0,0.3); }
::-webkit-scrollbar-thumb {
    background: linear-gradient(180deg, __C2__, __C3__);
    border-radius: 10px;
}

/* keep the invisible voice component from taking up space */
iframe[height="0"] { display: none; }
div[data-testid="stElementContainer"]:has(> iframe[height="0"]) { display: none; }

.block-container { padding-top: 3.5rem !important; padding-bottom: 1rem !important;
    padding-left: 1.5rem !important; padding-right: 1.5rem !important; }
.hero { padding: 12px 20px; margin-bottom: 14px; }
.hero h1 { padding: 0; font-size: 2.3rem; }

/* home screen tiles */
div[class*="st-key-tile_"] button {
    width: 100%;
    min-height: max(160px, calc((100vh - 270px) / 2));
    border-radius: 18px !important;
    border: 1px solid rgba(255,255,255,0.35) !important;
    background: linear-gradient(135deg, __C2__, __C1__) !important;
}
.st-key-tile_kai button, .st-key-tile_post button {
    background: linear-gradient(225deg, __C2__, __C1__) !important;
}
div[class*="st-key-tile_"] button p { font-size: 1.05rem; line-height: 2; }
div[class*="st-key-tile_"] button strong { font-size: 2rem; }
@media (max-width: 640px) {
    div[class*="st-key-tile_"] button { min-height: 130px; }
}

/* bottom strip behind the chat bar matches the theme */
div[data-testid="stBottom"] > div { background: __C1__ !important; }
</style>
"""
    for key, value in {"__C1__": c1, "__C2__": c2, "__C3__": c3,
                       "__FILTER__": FILTERS[visual_filter],
                       "__BLUR__": card_blur}.items():
        css = css.replace(key, value)
    st.markdown(css, unsafe_allow_html=True)


# ============================================================
# 8. SIDEBAR
# ============================================================
UI["English"].update({"opt_" + n: n for n in [*THEMES, *FILTERS]})
UI["English"].update({"w_" + w: w for words in DNA_WORDS.values() for w in words})

# Presidio privacy shield texts (auto-translated for other languages)
UI["English"].update({
    "pii_secret": "password or code",
    "pii_id": "ID or bank number",
    "pii_phone": "phone number",
    "pii_email": "email address",
    "pii_name": "name",
    "pii_url": "web link",
    "pii_ip": "IP address",
    "pii_school": "school name",
    "pii_location": "place",
    "safer_local": "Hidden-details version: ",
    "pii_missing": "Presidio is not installed, so only basic keyword checks are used.",
    "redact_ai": "🛡️ Hide personal details before the AI sees them",
    "redact_ai_help": "Phone numbers, emails, names, codes and school names are replaced with labels before text goes to Gemini.",
})


# Ready-made translations: these need no internet at all
UI["ಕನ್ನಡ"].update({
    'ext_caption': 'ಇತರ ವೆಬ್\u200cಸೈಟ್\u200cಗಳಲ್ಲಿ ಕೈ ಬಳಸಲು ಕ್ರೋಮ್ ಸಂಗಾತಿಯನ್ನು ಸ್ಥಾಪಿಸಿ.',
    'ext_button': '⬇️ ಕೈ ಕ್ರೋಮ್ ಎಕ್ಸ್\u200cಟೆನ್ಶನ್ ಪಡೆಯಿರಿ',
    'ext_help': 'ಡೌನ್\u200cಲೋಡ್ ಮಾಡಿದ ನಂತರ, ಕ್ರೋಮ್\u200cನಲ್ಲಿ ಲೋಡ್ ಮಾಡಲು ಜೊತೆಗಿರುವ README ಅನುಸರಿಸಿ.',
    'kai_add_image': '🖼️ ಕೈಗೆ ಚಿತ್ರ ಸೇರಿಸಿ (ಐಚ್ಛಿಕ)',
    'kai_record': '🎙️ ಕೈಗಾಗಿ ಧ್ವನಿ ರೆಕಾರ್ಡ್ ಮಾಡಿ (ಐಚ್ಛಿಕ)',
    'kai_upload': 'ಅಥವಾ ಆಡಿಯೋ ಫೈಲ್ ಅಪ್\u200cಲೋಡ್ ಮಾಡಿ / ಎಳೆದು ಬಿಡಿ',
    'kai_image_caption': 'ಕೈಗೆ ಸೇರಿಸಿದ ಚಿತ್ರ',
    'auto_speak': '🔊 ಕೈ ಉತ್ತರಗಳನ್ನು ತಾನಾಗಿಯೇ ಓದಲಿ',
    'auto_speak_help': 'ಕೈ ಪ್ರತಿ ಹೊಸ ಉತ್ತರವನ್ನು ನಿಮ್ಮ ಬ್ರೌಸರ್ ಧ್ವನಿಯಲ್ಲಿ ಓದುತ್ತದೆ. ಏನನ್ನೂ ರೆಕಾರ್ಡ್ ಅಥವಾ ಉಳಿಸಲಾಗುವುದಿಲ್ಲ.',
    'kai_speak': '🔊 ಕೈ, ಮಾತನಾಡು',
    'kai_stop': '⏹️ ಕೈ ಧ್ವನಿ ನಿಲ್ಲಿಸಿ',
    'motto': 'ಸುರಕ್ಷಿತವಾಗಿ ಯೋಚಿಸಿ. ಸುರಕ್ಷಿತವಾಗಿ ಬ್ರೌಸ್ ಮಾಡಿ. ಸುರಕ್ಷಿತವಾಗಿರಿ.',
    'btn_home': '⬅️ ಮುಖಪುಟ',
    'name_emoti': 'ಭಾವನಾ ಮಾರ್ಗದರ್ಶಿ',
    'name_kai': 'ಕೈ ಜೊತೆ ಮಾತು',
    'name_post': 'ಪೋಸ್ಟ್ ಮಾಡುವ ಮುನ್ನ',
    'name_history': 'ನನ್ನ ಇತಿಹಾಸ',
    'name_dna': 'ಡಿಜಿಟಲ್ ಡಿಎನ್ಎ',
    'tile_emoti': 'ಹ್ಯೂಮನ್ ಬ್ರಿಡ್ಜ್, ಲೈಫ್\u200cಕಾಸ್ಟ್ AI, ಎಮೋಷನ್ ರಾಡಾರ್',
    'tile_kai': 'ನಿಮ್ಮ AI ಗೆಳೆಯ ಕೈ ಜೊತೆ ಮಾತನಾಡಿ',
    'tile_post': 'ಡಿಜಿಟಲ್ ಡಿಎನ್ಎ',
    'tile_history': 'ನೀವು ಮೊದಲು ಪರಿಶೀಲಿಸಿದ್ದನ್ನು ನೋಡಿ',
    'tr_busy': 'ಅನುವಾದಿಸಲಾಗುತ್ತಿದೆ...',
    'tr_warn': 'ಅನುವಾದ ಈಗ ಲಭ್ಯವಿಲ್ಲ, ಆದ್ದರಿಂದ ಕೆಲವು ಪಠ್ಯ ಇಂಗ್ಲಿಷ್\u200cನಲ್ಲಿದೆ.',
    'opt_Aurora': 'ಅರೋರಾ',
    'opt_Sunset': 'ಸೂರ್ಯಾಸ್ತ',
    'opt_Ocean': 'ಸಾಗರ',
    'opt_Midnight': 'ಮಧ್ಯರಾತ್ರಿ',
    'opt_Cyberpunk': 'ಸೈಬರ್\u200cಪಂಕ್',
    'opt_Emerald': 'ಪಚ್ಚೆ',
    'opt_Galaxy': 'ನಕ್ಷತ್ರಪುಂಜ',
    'opt_Fire': 'ಅಗ್ನಿ',
    'opt_Candy Night': 'ಕ್ಯಾಂಡಿ ರಾತ್ರಿ',
    'opt_None': 'ಯಾವುದೂ ಇಲ್ಲ',
    'opt_Soft glow': 'ಮೃದು ಹೊಳಪು',
    'opt_Dreamy (hue shift)': 'ಕನಸಿನಂತೆ (ಬಣ್ಣ ಬದಲಾವಣೆ)',
    'opt_Calm (muted)': 'ಶಾಂತ (ಮಂದ)',
    'opt_Vivid': 'ಗಾಢ',
    'w_password': 'ಪಾಸ್\u200cವರ್ಡ್',
    'w_otp': 'ಒಟಿಪಿ',
    'w_pin': 'ಪಿನ್',
    'w_phone number': 'ಫೋನ್ ನಂಬರ್',
    'w_address': 'ವಿಳಾಸ',
    'w_email': 'ಇಮೇಲ್',
    'w_school': 'ಶಾಲೆ',
    'w_location': 'ಸ್ಥಳ',
    'w_college': 'ಕಾಲೇಜು',
})
UI["हिन्दी"].update({
    'ext_caption': 'दूसरी वेबसाइटों पर काई का उपयोग करने के लिए क्रोम साथी इंस्टॉल करें।',
    'ext_button': '⬇️ काई क्रोम एक्सटेंशन पाएँ',
    'ext_help': 'डाउनलोड के बाद, क्रोम में लोड करने के लिए साथ दी गई README का पालन करें।',
    'kai_add_image': '🖼️ काई के लिए चित्र जोड़ें (वैकल्पिक)',
    'kai_record': '🎙️ काई के लिए आवाज़ रिकॉर्ड करें (वैकल्पिक)',
    'kai_upload': 'या ऑडियो फ़ाइल अपलोड करें / खींचकर छोड़ें',
    'kai_image_caption': 'काई से जुड़ा चित्र',
    'auto_speak': '🔊 काई जवाब अपने-आप बोले',
    'auto_speak_help': 'काई हर नया जवाब आपके ब्राउज़र की आवाज़ में पढ़ता है। कुछ भी रिकॉर्ड या सेव नहीं होता।',
    'kai_speak': '🔊 काई, बोलो',
    'kai_stop': '⏹️ काई की आवाज़ रोकें',
    'motto': 'सुरक्षित सोचें। सुरक्षित सर्फ़ करें। सुरक्षित रहें।',
    'btn_home': '⬅️ होम',
    'name_emoti': 'भावना मार्गदर्शक',
    'name_kai': 'काई से बातचीत',
    'name_post': 'पोस्ट करने से पहले',
    'name_history': 'मेरा इतिहास',
    'name_dna': 'डिजिटल डीएनए',
    'tile_emoti': 'ह्यूमन ब्रिज, लाइफ़कास्ट AI, इमोशन रडार',
    'tile_kai': 'अपने AI दोस्त काई से बात करें',
    'tile_post': 'डिजिटल डीएनए',
    'tile_history': 'देखें आपने पहले क्या जाँचा था',
    'tr_busy': 'अनुवाद हो रहा है...',
    'tr_warn': 'अनुवाद अभी उपलब्ध नहीं है, इसलिए कुछ पाठ अंग्रेज़ी में है।',
    'opt_Aurora': 'ऑरोरा',
    'opt_Sunset': 'सूर्यास्त',
    'opt_Ocean': 'महासागर',
    'opt_Midnight': 'आधी रात',
    'opt_Cyberpunk': 'साइबरपंक',
    'opt_Emerald': 'पन्ना',
    'opt_Galaxy': 'आकाशगंगा',
    'opt_Fire': 'अग्नि',
    'opt_Candy Night': 'कैंडी रात',
    'opt_None': 'कोई नहीं',
    'opt_Soft glow': 'हल्की चमक',
    'opt_Dreamy (hue shift)': 'स्वप्निल (रंग बदलाव)',
    'opt_Calm (muted)': 'शांत (हल्का)',
    'opt_Vivid': 'चटकीला',
    'w_password': 'पासवर्ड',
    'w_otp': 'ओटीपी',
    'w_pin': 'पिन',
    'w_phone number': 'फ़ोन नंबर',
    'w_address': 'पता',
    'w_email': 'ईमेल',
    'w_school': 'स्कूल',
    'w_location': 'स्थान',
    'w_college': 'कॉलेज',
})
UI["Español"].update({
    'ext_caption': 'Instala el complemento de Chrome para usar Kai en otros sitios web.',
    'ext_button': '⬇️ Obtener la extensión Kai para Chrome',
    'ext_help': 'Después de descargarla, sigue el README incluido para cargarla en Chrome.',
    'kai_add_image': '🖼️ Añadir una imagen para Kai (opcional)',
    'kai_record': '🎙️ Grabar audio para Kai (opcional)',
    'kai_upload': 'O sube / arrastra un archivo de audio',
    'kai_image_caption': 'Imagen adjunta para Kai',
    'auto_speak': '🔊 Kai lee las respuestas automáticamente',
    'auto_speak_help': 'Kai lee cada respuesta nueva con la voz de tu navegador. No se graba ni se guarda nada.',
    'kai_speak': '🔊 Kai, habla',
    'kai_stop': '⏹️ Detener la voz de Kai',
    'motto': 'Piensa seguro. Navega seguro. Mantente seguro.',
    'btn_home': '⬅️ Inicio',
    'name_emoti': 'Guía Emocional',
    'name_kai': 'Chatea con Kai',
    'name_post': 'Antes de publicar',
    'name_history': 'Mi historial',
    'name_dna': 'ADN digital',
    'tile_emoti': 'Puente Humano, LIFECAST AI, Radar de Emociones',
    'tile_kai': 'Habla con Kai, tu compañero de IA',
    'tile_post': 'ADN digital',
    'tile_history': 'Mira lo que revisaste antes',
    'tr_busy': 'Traduciendo...',
    'tr_warn': 'La traducción no está disponible ahora, así que parte del texto está en inglés.',
    'opt_Aurora': 'Aurora boreal',
    'opt_Sunset': 'Atardecer',
    'opt_Ocean': 'Océano',
    'opt_Midnight': 'Medianoche',
    'opt_Cyberpunk': 'Ciberpunk',
    'opt_Emerald': 'Esmeralda',
    'opt_Galaxy': 'Galaxia',
    'opt_Fire': 'Fuego',
    'opt_Candy Night': 'Noche de caramelo',
    'opt_None': 'Ninguno',
    'opt_Soft glow': 'Brillo suave',
    'opt_Dreamy (hue shift)': 'De ensueño (cambio de tono)',
    'opt_Calm (muted)': 'Calma (atenuado)',
    'opt_Vivid': 'Vívido',
    'w_password': 'contraseña',
    'w_otp': 'código OTP',
    'w_pin': 'PIN',
    'w_phone number': 'número de teléfono',
    'w_address': 'dirección',
    'w_email': 'correo electrónico',
    'w_school': 'escuela',
    'w_location': 'ubicación',
    'w_college': 'universidad',
})
UI["Français"].update({
    'ext_caption': "Installez le compagnon Chrome pour utiliser Kai sur d'autres sites web.",
    'ext_button': "⬇️ Obtenir l'extension Kai pour Chrome",
    'ext_help': 'Après le téléchargement, suivez le fichier README inclus pour la charger dans Chrome.',
    'kai_add_image': '🖼️ Ajouter une image pour Kai (facultatif)',
    'kai_record': '🎙️ Enregistrer un audio pour Kai (facultatif)',
    'kai_upload': 'Ou importez / glissez-déposez un fichier audio',
    'kai_image_caption': 'Image jointe pour Kai',
    'auto_speak': '🔊 Kai lit les réponses automatiquement',
    'auto_speak_help': "Kai lit chaque nouvelle réponse avec la voix de votre navigateur. Rien n'est enregistré ni sauvegardé.",
    'kai_speak': '🔊 Kai, parle',
    'kai_stop': '⏹️ Arrêter la voix de Kai',
    'motto': 'Pensez prudemment. Naviguez prudemment. Restez en sécurité.',
    'btn_home': '⬅️ Accueil',
    'name_emoti': 'Guide des émotions',
    'name_kai': 'Discuter avec Kai',
    'name_post': 'Avant de publier',
    'name_history': 'Mon historique',
    'name_dna': 'ADN numérique',
    'tile_emoti': 'Pont Humain, LIFECAST AI, Radar des émotions',
    'tile_kai': 'Parlez à Kai, votre compagnon IA',
    'tile_post': 'ADN numérique',
    'tile_history': 'Revoyez ce que vous avez vérifié',
    'tr_busy': 'Traduction en cours...',
    'tr_warn': 'La traduction est indisponible pour le moment, une partie du texte reste en anglais.',
    'opt_Aurora': 'Aurore',
    'opt_Sunset': 'Coucher de soleil',
    'opt_Ocean': 'Océan',
    'opt_Midnight': 'Minuit',
    'opt_Cyberpunk': 'Cyberpunk',
    'opt_Emerald': 'Émeraude',
    'opt_Galaxy': 'Galaxie',
    'opt_Fire': 'Feu',
    'opt_Candy Night': 'Nuit bonbon',
    'opt_None': 'Aucun',
    'opt_Soft glow': 'Lueur douce',
    'opt_Dreamy (hue shift)': 'Onirique (teinte décalée)',
    'opt_Calm (muted)': 'Calme (atténué)',
    'opt_Vivid': 'Éclatant',
    'w_password': 'mot de passe',
    'w_otp': 'code OTP',
    'w_pin': 'code PIN',
    'w_phone number': 'numéro de téléphone',
    'w_address': 'adresse',
    'w_email': 'e-mail',
    'w_school': 'école',
    'w_location': 'localisation',
    'w_college': 'université',
})


def render_history():
    st.header(t("history"))
    st.checkbox(t("save_history"), key="persist_history",
                help=t("save_history_help"))
    st.caption(t("hist_privacy"))
    if not st.session_state.history:
        st.info(t("hist_empty"))
        return
    chosen = st.selectbox(
        t("hist_show"), ["all"] + FEATURE_KEYS,
        format_func=lambda k: t("hist_all") if k == "all" else t(k),
        key="hist_filter",
    )
    with st.container(height=420):
        for entry in list(reversed(st.session_state.history))[:50]:
            if chosen not in ("all", entry.get("feature")):
                continue
            with st.expander(f"{entry.get('time', '')}  ·  {t(entry.get('feature', ''))}"):
                st.markdown(f"**{t('hist_you')}:** {entry.get('input', '')}")
                st.markdown(f"**{t('hist_ai')}:** {entry.get('output', '')}")
    st.download_button(
        t("hist_download"),
        data=json.dumps(st.session_state.history, ensure_ascii=False, indent=2),
        file_name="afterthink_history.json",
        mime="application/json",
    )
    if st.button(t("hist_clear")):
        st.session_state.history = []
        save_history_file()
        st.rerun()


def render_sidebar():
    """Draws the sidebar and returns the chosen Digital DNA categories."""
    with st.sidebar:
        extension_box = st.container()
        language_box = st.container()
        colour_box = st.container()
        dna_box = st.container()

    with language_box:  # chosen first so all other text is translated
        st.selectbox(t("lang_label"), list(LANGUAGES), key="lang_display")

    with extension_box:
        st.subheader(t("ext_title"))
        st.caption(t("ext_caption"))
        st.download_button(
            t("ext_button"), data=build_kai_extension_zip(),
            file_name="kai_anywhere_chrome_extension.zip",
            mime="application/zip", help=t("ext_help"),
        )
        st.divider()

    with colour_box:
        st.divider()
        st.subheader(t("colour"))
        theme = st.selectbox(t("gradient_theme"), list(THEMES),
                             format_func=lambda n: t("opt_" + n))
        visual_filter = st.selectbox(t("visual_filter"), list(FILTERS),
                                     format_func=lambda n: t("opt_" + n))
        blur_cards = st.checkbox(t("frosted"), value=True)
    apply_style(theme, visual_filter, blur_cards)

    with dna_box:
        st.divider()
        st.subheader(t("dna_filter"))
        categories = st.multiselect(
            t("look_for"), list(DNA_WORDS), default=list(DNA_WORDS),
            format_func=lambda k: t("cat_" + k),
        )
        for category in categories:
            st.caption(f"**{t('cat_' + category)}:** {', '.join(t('w_' + w) for w in DNA_WORDS[category])}")

        # Presidio: hide personal details before the AI sees them
        st.checkbox(t("redact_ai"), value=True, key="redact_ai",
                    help=t("redact_ai_help"))

    return categories


# ============================================================
# 9. MAIN SCREEN
# ============================================================
def get_audio(recorded, uploaded):
    """Returns (bytes, mime) of the recording or uploaded file, or None."""
    if recorded is not None:
        return recorded.getvalue(), "audio/wav"
    if uploaded is not None:
        data = uploaded.getvalue()
        if len(data) > MAX_AUDIO_MB * 1024 * 1024:
            st.warning(t("audio_big", mb=MAX_AUDIO_MB))
            return None
        ext = uploaded.name.rsplit(".", 1)[-1].lower() if "." in uploaded.name else "wav"
        return data, AUDIO_MIME.get(ext, "audio/wav")
    return None


def build_situation(situation, recorded, uploaded):
    """Typed text + the transcript of any voice note, as one string.

    Personal details are hidden by Presidio (if the sidebar switch is on)
    before the text goes to Gemini or the history.
    """
    text = (situation or "").strip()
    audio = get_audio(recorded, uploaded)
    if audio:
        spoken = transcribe(*audio)
        if spoken:
            st.caption(f"{t('transcript')} {spoken}")
            text = (text + "\n" if text else "") + f"[{t('voice_tag')}] {spoken}"
    return redact_for_ai(text)


def human_bridge(situation, situation_image, recorded, uploaded):
    st.subheader(t("h4"))
    full_situation = build_situation(situation, recorded, uploaded)
    if full_situation == "" and situation_image is None:
        st.warning(t("need_situation"))
    else:
        show_crisis_if_needed(full_situation)
        reply = ask_ai(
            "A young person is in this online situation:\n"
            f"\"{full_situation}\"\n\n"
            "Write ONE short, respectful, calm message they could send in "
            "reply that sets a clear boundary without being rude or "
            f"escalating. {lang_note()} Return only the message text, with no JSON and no code blocks.",
            image=situation_image,
        )

        text_out = reply.strip() if reply else t("reply_fb")
        st.write(t("suggested") + text_out)
        log_history("f_bridge", describe_input(full_situation, situation_image), text_out)


def lifecast(situation, situation_image, recorded, uploaded):
    st.subheader(t("h2"))
    full_situation = build_situation(situation, recorded, uploaded)
    if full_situation == "" and situation_image is None:
        st.warning(t("need_situation"))
    else:
        show_crisis_if_needed(full_situation)
        st.subheader(t("three_paths"))

        result = ask_ai_json(
            "A young person describes this online situation:\n"
            f"\"{full_situation}\"\n\n"
            f"{lang_note()}\n"
            "Predict three possible decision paths and what could realistically "
            "happen next for each. Reply ONLY with JSON using these keys, "
            "where every value is a plain text string (not an object):\n"
            "\"path_a\": pause and think before responding, with the likely "
            "outcome (2 sentences),\n"
            "\"path_b\": set a respectful personal boundary, with the likely "
            "outcome (2 sentences),\n"
            "\"path_c\": ask a trusted adult for support, with the likely "
            "outcome (2 sentences).",
            image=situation_image,
        )

        if result:
            a = f"{t('path_a')}: " + to_text(result.get("path_a"))
            b = f"{t('path_b')}: " + to_text(result.get("path_b"))
            c = f"{t('path_c')}: " + to_text(result.get("path_c"))
        else:
            a = f"{t('path_a')}: " + t("path_a_fb")
            b = f"{t('path_b')}: " + t("path_b_fb")
            c = f"{t('path_c')}: " + t("path_c_fb")

        st.success(a)
        st.info(b)
        st.warning(c)
        st.caption(t("caption_scen"))

        log_history("f_lifecast", describe_input(full_situation, situation_image),
                    " | ".join([a, b, c]))


def emotion_radar(situation, situation_image, recorded, uploaded):
    st.subheader(t("h1"))
    full_situation = build_situation(situation, recorded, uploaded)
    if full_situation == "" and situation_image is None:
        st.warning(t("need_situation"))
    else:
        show_crisis_if_needed(full_situation)
        st.subheader(t("signals"))

        result = ask_ai_json(
            "Analyse this online situation described by a young person:\n"
            f"\"{full_situation}\"\n\n"
            f"{lang_note()}\n"
            "Reply ONLY with JSON using these keys, where every value is "
            "plain text except \"pressure\":\n"
            "\"emotions\": a short sentence naming the emotions the person "
            "may be feeling,\n"
            "\"pressure\": true or false (is someone pressuring, "
            "manipulating, threatening or excluding them?),\n"
            "\"explanation\": 1-2 sentences on what is really going on,\n"
            "\"advice\": 1-2 sentences reminding them of their right to "
            "boundaries and a calm next step.",
            image=situation_image,
        )

        if result:
            lines = []
            if result.get("pressure") is True or \
                    str(result.get("pressure")).lower() == "true":
                st.write(t("pressure"))
                lines.append(t("pressure"))
            for part in (
                "💭 " + to_text(result.get("emotions")),
                to_text(result.get("explanation")),
                to_text(result.get("advice")),
            ):
                st.write(part)
                lines.append(part)
            output = " ".join(lines)
        else:
            message = full_situation.lower()
            if any(word in message for word in
                   ["pressure", "force", "must", "threat",
                    "exclude", "password"]):
                st.write(t("pressure"))
                st.write(t("right_no"))
                output = t("pressure") + " " + t("right_no")
            else:
                st.write(t("think_feel"))
                output = t("think_feel")

        log_history("f_emotion", describe_input(full_situation, situation_image), output)


def render_emotiguide():
    st.header(t("h_situation"))

    situation = st.text_area(
        t("describe"),
        placeholder=t("placeholder"),
        key="situation_text",
    )

    with st.expander(t("attach")):
        st.caption(t("img_privacy"))
        uploaded_image = st.file_uploader(
            t("upload_img"),
            type=["png", "jpg", "jpeg", "webp"],
            key="situation_image",
        )
        situation_image = load_image(uploaded_image)
        if situation_image is not None:
            st.image(situation_image, caption=t("img_caption"), width=320)

        recorded = None
        if hasattr(st, "audio_input"):
            recorded = st.audio_input(t("record_audio"), key="voice_rec")
        else:
            st.caption(t("rec_unavailable"))

        uploaded = st.file_uploader(
            t("upload_audio"),
            type=list(AUDIO_MIME.keys()),
            key="voice_upload",
        )

    # Order: Human Bridge, LIFECAST AI, Emotion Radar
    tools = [("h4", "btn_reply", human_bridge),
             ("h2", "btn_futures", lifecast),
             ("h1", "btn_understand", emotion_radar)]
    chosen = None
    for column, (title, button, action) in zip(st.columns(3), tools):
        column.markdown(f"**{t(title)}**")
        if column.button(t(button), use_container_width=True):
            chosen = action
    if chosen:  # result uses the full page width
        chosen(situation, situation_image, recorded, uploaded)


def render_kai():
    chat = st.session_state.setdefault("kai_chat", [])
    st.session_state.setdefault("kai_alert", False)
    st.session_state.setdefault("kai_auto_speak", True)

    # A prompt passed from the Kai Anywhere extension is placed into the chat bar.
    extension_prompt = st.query_params.get("kai_prompt", "")
    if extension_prompt and not st.session_state.get("kai_extension_prompt_loaded"):
        st.session_state.kai_bar = str(extension_prompt)[:5000]
        st.session_state.kai_extension_prompt_loaded = True

    # Outside any column or container, so Streamlit pins it to the bottom.
    # The + button adds a picture or audio file; the mic records.
    sent = st.chat_input(
        t("kai_input"),
        key="kai_bar",
        accept_file="multiple",
        file_type=KAI_IMAGE_TYPES + KAI_AUDIO_TYPES,
        accept_audio=True,
        max_upload_size=MAX_AUDIO_MB,
    )

    with st.chat_message("assistant", avatar="🤖"):
        st.write(t("kai_greeting"))

    # Suggestions are shown only before the conversation starts
    starter_choice = None
    starters = st.empty()
    if not chat and not sent:
        with starters.container():
            st.info(t("kai_intro"))
            columns = st.columns(2)
            for i in range(4):
                text = t(f"starter_{i}")
                if columns[i % 2].button(text, key=f"kai_starter_{i}",
                                         use_container_width=True):
                    starter_choice = text
    if starter_choice:
        starters.empty()

    speak_now = None  # text to read aloud ("" = stop talking)
    for index, message in enumerate(chat):
        speak_now = show_kai_message(index, message) or speak_now

    # ---------------- a new message ----------------
    text, image, image_bytes, audio = starter_choice or "", None, None, None
    if sent:
        text = (sent.text or "").strip()
        audio = sent.audio
        for file in sent.files:
            extension = file.name.rsplit(".", 1)[-1].lower()
            if extension in KAI_IMAGE_TYPES:
                image, image_bytes = load_image(file), file.getvalue()
            else:
                audio = audio or file

    audio_bytes = audio.getvalue() if audio is not None else None
    audio_mime = getattr(audio, "type", None) or "audio/wav"
    if audio_bytes and len(audio_bytes) > MAX_AUDIO_MB * 1024 * 1024:
        st.warning(t("audio_big", mb=MAX_AUDIO_MB))
        audio_bytes = None

    if text or image is not None or audio_bytes:
        if is_crisis(text):
            st.session_state.kai_alert = True

        tags = [t("tag_image")] if image is not None else []
        tags += [f"[{t('voice_tag')}]"] if audio_bytes else []
        question = {
            "role": "user",
            # What Gemini sees: personal details hidden by Presidio.
            "content": redact_for_ai(text) or (
                "Please look at the attached image and/or "
                "understand the attached audio, then help me."),
            # What the person sees in their own bubble: exactly what they typed.
            "shown": text,
            "image": image_bytes,
            "tags": tags,
        }
        chat.append(question)
        show_kai_message(len(chat) - 1, question)

        if not API_KEY:
            answer = t("kai_need_key")
        else:
            answer = ask_kai(chat, image=image, audio_bytes=audio_bytes,
                             audio_mime=audio_mime) or t("kai_fail")

        reply = {"role": "assistant", "content": answer.strip()}
        chat.append(reply)
        show_kai_message(len(chat) - 1, reply)
        log_history("f_kai", " ".join([redact_for_ai(text), *tags]).strip(),
                    reply["content"])
        if st.session_state.get("kai_auto_speak", True):
            speak_now = reply["content"]

    if st.session_state.kai_alert:
        st.error(t("kai_alert"))

    col_new, col_stop, col_auto = st.columns([1, 1, 2])
    col_new.button(t("new_chat"), on_click=new_kai_chat)
    if col_stop.button(t("kai_stop")):
        speak_now = ""
    col_auto.checkbox(t("auto_speak"), key="kai_auto_speak",
                      help=t("auto_speak_help"))

    if st.session_state.pop("kai_silence", False) and speak_now is None:
        speak_now = ""
    if speak_now is not None:
        speak_in_browser(speak_now)


def show_kai_message(index, message):
    """Draw one bubble. Returns the text if its speak button was pressed."""
    is_user = message["role"] == "user"
    with st.chat_message(message["role"], avatar="🧒" if is_user else "🤖"):
        if message.get("image"):
            st.image(message["image"], width=260)
        shown = message.get("shown", message["content"])
        if shown:
            st.write(shown)
        if message.get("tags"):
            st.caption(" · ".join(message["tags"]))
        if not is_user and st.button(t("kai_speak"), key=f"kai_speak_{index}"):
            return message["content"]
    return None


def new_kai_chat():
    st.session_state.kai_chat = []
    st.session_state.kai_alert = False
    st.session_state.kai_silence = True


KAI_IMAGE_TYPES = ["png", "jpg", "jpeg", "webp"]
KAI_AUDIO_TYPES = ["wav", "mp3", "ogg", "flac", "aac", "m4a", "webm"]


def render_digital_dna(categories):
    st.header("🔐 " + t("name_dna"))

    post = st.text_area(
        t("sample_post"),
        placeholder=t("post_ph"),
        key="dna_post",
    )

    dna_upload = st.file_uploader(
        t("upload_post_img"),
        type=["png", "jpg", "jpeg", "webp"],
        key="dna_image",
    )
    dna_image = load_image(dna_upload)
    if dna_image is not None:
        st.image(dna_image, caption=t("img_caption"), width=320)

    if st.button(t("btn_dna")):
        if post.strip() == "" and dna_image is None:
            st.warning(t("need_post"))
        elif not categories:
            st.warning(t("need_cat"))
        else:
            # 1) simple keyword check
            found = []
            for category in categories:
                for word in DNA_WORDS[category]:
                    local = t("w_" + word)
                    if word in post.lower() or local.lower() in post.lower():
                        found.append(local)

            # 2) Presidio analyzer: phone numbers, emails, names, codes, schools...
            pii = find_pii(post, categories)
            for label in pii_labels(pii):
                if label not in found:
                    found.append(label)
            if not presidio_ready():
                st.caption(t("pii_missing"))

            ai_result = ask_ai_json(
                "Review this sample social media post and/or attached screenshot "
                "for privacy risks (personal info, location clues, school details, "
                "contact info, habits that could help a stranger find or "
                "manipulate the poster). Note that typed text may be empty if "
                "only a screenshot was uploaded:\n"
                f"\"{post}\"\n\n"
                f"{lang_note()}\n"
                "Reply ONLY with JSON using these keys:\n"
                "\"risk_percent\": integer 0-100,\n"
                "\"concerns\": a list of short plain text strings describing each "
                "risk (empty list if none),\n"
                "\"safer_version\": a plain text rewrite of the post that keeps the "
                "meaning but removes the risks.",
                image=dna_image,
            )

            output_parts = []

            if found:
                msg = t("found_info") + ", ".join(found)
                st.warning(msg)
                output_parts.append(msg)

            if ai_result:
                concerns = to_text(ai_result.get("concerns"))
                if concerns:
                    st.warning(t("ai_review") + concerns)
                    output_parts.append(t("ai_review") + concerns)
                elif not found:
                    st.success(t("no_sens_ai"))
                    output_parts.append(t("no_sens_ai"))
                # Risk is at least as high as what Presidio found
                percent = max(to_percent(ai_result.get("risk_percent")),
                              min(len(pii) * 25, 100))
                label = t("risk_level", pct=percent)
                st.progress(percent / 100, text=label)
                output_parts.append(label)
                safer = to_text(ai_result.get("safer_version"))
                if safer:
                    st.info(t("safer") + safer)
                    output_parts.append(t("safer") + safer)
            elif found:
                risk = min(len(found) / 4, 1.0)
                label = t("risk_level", pct=int(risk * 100))
                st.progress(risk, text=label)
                output_parts.append(label)
            else:
                st.success(t("no_sens_kw"))
                output_parts.append(t("no_sens_kw"))

            # 3) Presidio anonymizer: offline version with the details hidden
            if pii:
                masked = mask_text(post, pii, pii_label)
                st.info(t("safer_local") + masked)
                output_parts.append(t("safer_local") + masked)

            log_history("f_dna", describe_input(post, dna_image), " | ".join(output_parts))


def open_page(page):
    st.session_state.page = page


def render_home():
    """Four large tiles: two on each row."""
    tiles = [
        ("emoti", "💜 " + t("name_emoti"), t("tile_emoti")),
        ("kai", "💬 " + t("name_kai"), t("tile_kai")),
        ("post", "🔐 " + t("name_post"), t("tile_post")),
        ("history", "📜 " + t("name_history"), t("tile_history")),
    ]
    for row in (tiles[:2], tiles[2:]):
        for column, (page, name, about) in zip(st.columns(2), row):
            column.button(f"**{name}**  \n{about}", key=f"tile_{page}",
                          on_click=open_page, args=(page,),
                          use_container_width=True)


def main():
    # Keep these values when their page is closed (Streamlit drops them otherwise).
    for key in ("situation_text", "dna_post", "persist_history",
                "kai_auto_speak", "redact_ai"):
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]

    # Visitors arriving from the Chrome extension land straight on Kai.
    if "page" not in st.session_state:
        st.session_state.page = "kai" if st.query_params.get("kai_prompt") else "home"

    load_translations()
    categories = render_sidebar()
    init_history()

    st.markdown(
        '<div class="hero"><h1>🛡️ AfterThink AI</h1>'
        f'<p>{t("motto")}</p></div>',
        unsafe_allow_html=True,
    )
    if not API_KEY:
        st.warning(t("ai_no_key"))

    page = st.session_state.page
    if page == "kai":
        st.session_state.kai_was_open = True
    elif st.session_state.pop("kai_was_open", False):
        speak_in_browser("")

    if page == "home":
        render_home()
        return

    st.button(t("btn_home"), key="back_home", on_click=open_page, args=("home",))
    if page == "emoti":
        render_emotiguide()
    elif page == "kai":
        render_kai()
    elif page == "post":
        render_digital_dna(categories)
    else:
        render_history()

    if page != "kai":  # the chat bar takes the bottom of Kai's page
        st.divider()
        st.caption(t("footer_cap"))


main()


AFTERTHINK AI 

LAYOUT
  Main screen : EmotiGuide (Human Bridge, LIFECAST AI, Emotion Radar)
                ChatWithKai (Kai)
                BeforeYouPost (Digital DNA)
                MyHistory (usage history)
                Shown as tiles; click one to open it.
  Sidebar     : Extension, Language, Web colour, Digital DNA words,
                Privacy shield (Presidio)

FILE ORDER
  1. Settings   2. Translations   3. Helpers   4. Gemini   5. Kai voice
  6. Chrome extension   7. Styling   8. Sidebar   9. Main screen

Install:
    pip install "streamlit>=1.68.0" "google-genai>=3.9.0" pillow deep-translator
    pip install presidio-analyzer presidio-anonymizer spacy
    python -m spacy download en_core_web_sm

requirements.txt (Streamlit Cloud):
    streamlit>=1.68.0
    google-genai>=3.9.0
    pillow
    deep-translator
    presidio-analyzer
    presidio-anonymizer
    spacy>=3.8.0,<3.9.0
    en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
"""


import io
from concurrent.futures import ThreadPoolExecutor
import re
import json
import time
import hashlib
import zipfile
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

import streamlit as st
from deep_translator import GoogleTranslator
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from PIL import Image


# ============================================================
# PRIVACY SHIELD (Microsoft Presidio: analyzer + anonymizer)
# ============================================================
try:
    from presidio_analyzer import (
        AnalyzerEngine, Pattern, PatternRecognizer, RecognizerRegistry,
    )
    from presidio_analyzer.nlp_engine import NlpEngineProvider
    from presidio_anonymizer import AnonymizerEngine
    from presidio_anonymizer.entities import OperatorConfig
    PRESIDIO_IMPORTED = True
except ImportError:
    PRESIDIO_IMPORTED = False

# The sidebar's Digital DNA categories -> Presidio entity types
ENTITIES_BY_CATEGORY = {
    "passwords": [
        "SECRET_CODE", "CREDIT_CARD", "IBAN_CODE", "CRYPTO", "US_BANK_NUMBER",
        "US_SSN", "US_PASSPORT", "IN_AADHAAR", "IN_PAN", "IN_PASSPORT",
    ],
    "contact": ["PHONE_NUMBER", "EMAIL_ADDRESS", "PERSON", "URL", "IP_ADDRESS"],
    "school": ["SCHOOL", "LOCATION"],
}

# Entity type -> translation key (the English texts live in the main file)
ENTITY_UI_KEY = {
    "SECRET_CODE": "pii_secret",
    "CREDIT_CARD": "pii_id", "IBAN_CODE": "pii_id", "CRYPTO": "pii_id",
    "US_BANK_NUMBER": "pii_id", "US_SSN": "pii_id", "US_PASSPORT": "pii_id",
    "IN_AADHAAR": "pii_id", "IN_PAN": "pii_id", "IN_PASSPORT": "pii_id",
    "PHONE_NUMBER": "pii_phone",
    "EMAIL_ADDRESS": "pii_email",
    "PERSON": "pii_name",
    "URL": "pii_url",
    "IP_ADDRESS": "pii_ip",
    "SCHOOL": "pii_school",
    "LOCATION": "pii_location",
}

# Custom recognizers, because Presidio has no built-in ones for these
_SCHOOL_REGEX = (
    r"\b(?:[A-Z][\w.'&-]*\s+){1,5}"
    r"(?:School|College|University|Academy|Institute|Vidyalaya|Public School)\b"
)
_SECRET_REGEX = r"\b(?:password|passcode|pass|pin|otp|cvv)\b\s*(?:is|=|:)\s*\S+"


def presidio_ready():
    return _engines() is not None


@st.cache_resource(show_spinner=False)
def _engines():
    """Build the analyzer and anonymizer once. Returns None if unavailable."""
    if not PRESIDIO_IMPORTED:
        return None
    model = str(st.secrets.get("PRESIDIO_SPACY_MODEL", "en_core_web_sm")).strip()
    try:
        nlp_engine = NlpEngineProvider(nlp_configuration={
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": model}],
        }).create_engine()

        registry = RecognizerRegistry()
        registry.load_predefined_recognizers(nlp_engine=nlp_engine,
                                             languages=["en"])
        registry.add_recognizer(PatternRecognizer(
            supported_entity="SCHOOL",
            patterns=[Pattern("school_name", _SCHOOL_REGEX, 0.6)],
            supported_language="en",
            global_regex_flags=re.DOTALL | re.MULTILINE,  # case-sensitive
        ))
        registry.add_recognizer(PatternRecognizer(
            supported_entity="SECRET_CODE",
            patterns=[Pattern("shared_secret", _SECRET_REGEX, 0.85)],
            supported_language="en",
        ))
        analyzer = AnalyzerEngine(registry=registry, nlp_engine=nlp_engine,
                                  supported_languages=["en"])
        return analyzer, AnonymizerEngine()
    except Exception:
        return None  # model missing or Presidio broken: the app keeps working


def find_pii(text, categories, min_score=0.4):
    """Detect personal information. `categories` are DNA_WORDS keys."""
    engines = _engines()
    if engines is None or not (text or "").strip():
        return []
    entities = sorted({entity for category in categories
                       for entity in ENTITIES_BY_CATEGORY.get(category, [])})
    if not entities:
        return []
    try:
        # Presidio's NLP is English; the pattern checks (phone, email, cards,
        # codes) still work inside text written in other languages.
        found = engines[0].analyze(text=text, language="en",
                                   entities=entities, score_threshold=min_score)
    except Exception:
        return []
    return sorted(found, key=lambda match: match.start)


def mask_text(text, matches, label=None):
    """Replace every match with a label like [phone number].

    `label` is a function: entity type -> text to show (for translation).
    """
    engines = _engines()
    if engines is None or not matches:
        return text
    label = label or (lambda entity: entity.lower())
    operators = {
        match.entity_type: OperatorConfig(
            "replace", {"new_value": f"[{label(match.entity_type)}]"})
        for match in matches
    }
    operators["DEFAULT"] = OperatorConfig("replace", {"new_value": "[hidden]"})
    try:
        return engines[1].anonymize(text=text, analyzer_results=matches,
                                    operators=operators).text
    except Exception:
        return text


# ============================================================
# 1. SETTINGS
# ============================================================
st.set_page_config(page_title="AfterThink AI", page_icon="🛡️", layout="wide")

HISTORY_PATH = Path(__file__).resolve().parent / "afterthink_history.json"
API_KEY = st.secrets.get("GEMINI_API_KEY", "").strip()
MODEL_NAME = st.secrets.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
MAX_AUDIO_MB = 10
MAX_HISTORY = 200
FEATURE_KEYS = ["f_bridge", "f_lifecast", "f_emotion", "f_kai", "f_dna"]

DNA_WORDS = {
    "passwords": ["password", "otp", "pin"],
    "contact": ["phone number", "address", "email"],
    "school": ["school", "location", "college"],
}

SYSTEM_PROMPT = (
    "You are AFTERTHINK AI, a warm, calm digital safety and emotional "
    "well-being companion for teens and young people. Be supportive, "
    "non-judgmental and practical. Never shame the user. Encourage "
    "boundaries, pausing before acting, and talking to a trusted adult. "
    "If the situation suggests serious danger, harassment, blackmail or "
    "self-harm, clearly encourage contacting a trusted adult or local "
    "emergency or helpline services. Give possibilities, never certainties. "
    "If a picture is attached, use it only as context about the online "
    "situation and never try to identify real people from their faces. "
    "Keep answers short and easy to read."
)

KAI_PROMPT = (
    "You are Kai, a friendly, calm AI buddy inside the AFTERTHINK AI "
    "website. You help kids and teens stay safe online: cyberbullying, "
    "scams, passwords, privacy, peer pressure, and feeling left out or "
    "upset. You are an AI, not a doctor or therapist; say so if asked. "
    "Use simple, kind language and short sentences that a 10-year-old can "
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

KAI_CRISIS_WORDS = [
    # English
    "hurt myself", "kill myself", "want to die", "suicide",
    "end my life", "cut myself", "no reason to live", "blackmail",
    # Hindi
    "आत्महत्या", "मरना चाहता", "मरना चाहती", "खुद को नुकसान", "ब्लैकमेल",
    # Kannada
    "ಆತ್ಮಹತ್ಯೆ", "ಸಾಯಬೇಕು", "ಬ್ಲ್ಯಾಕ್‌ಮೇಲ್",
    # Spanish
    "suicidio", "quiero morir", "hacerme daño", "chantaje",
    # French
    "veux mourir", "me faire du mal", "chantage", "me suicider",
]

# ============================================================
# 2. TRANSLATIONS
# ============================================================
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
        "colour": "🎨 Web colour",
        "ext_title": "🧩 Kai extension",
        "ext_caption": "Install the Chrome companion to use Kai on other websites.",
        "ext_button": "⬇️ Get Kai Chrome Extension",
        "ext_help": "After downloading, follow the included README to load it in Chrome.",
        "history": "📜 History",
        "kai_add_image": "🖼️ Add an image to Kai (optional)",
        "kai_record": "🎙️ Record audio for Kai (optional)",
        "kai_upload": "Or upload / drag and drop an audio file",
        "kai_image_caption": "Image attached to Kai",
        "gradient_theme": "Gradient theme",
        "visual_filter": "Visual filter",
        "frosted": "Frosted-glass cards (blur filter)",
        "dna_filter": "🔐 Digital DNA scan filter",
        "look_for": "What should we look for?",
        "cat_passwords": "Passwords & codes",
        "cat_contact": "Contact details",
        "cat_school": "School / place",
        "ai_no_key": "No GEMINI_API_KEY found in Streamlit secrets. The app uses simple keyword mode.",
        "auto_speak": "🔊 Kai speaks replies automatically",
        "auto_speak_help": "Kai reads each new reply out loud using your browser's voice. Nothing is recorded or saved.",
        "kai_speak": "🔊 Kai, speak",
        "kai_stop": "⏹️ Stop Kai's voice",
        "save_history": "Save history on this device (file)",
        "save_history_help": "Off by default. Only turn this on if you are the only person using this computer.",
        "h_situation": "🌍 Tell us your situation",
        "describe": "Describe an online situation:",
        "placeholder": "Example: A friend is asking me for my password...",
        "attach": "📎 Add a picture or your voice (optional)",
        "upload_img": "Upload a screenshot or picture",
        "img_caption": "Your picture",
        "img_privacy": "Tip: hide names, faces, phone numbers and addresses before uploading.",
        "record_audio": "🎙️ Record a voice note",
        "upload_audio": "Or upload / drag & drop an audio file",
        "rec_unavailable": "Recording needs Streamlit 1.39 or newer. You can still upload an audio file.",
        "audio_big": "That audio file is too big (max {mb} MB).",
        "transcribing": "Listening to your voice note...",
        "transcript": "📝 Voice note says:",
        "audio_fail": "Could not understand the audio. Please try again.",
        "voice_tag": "Voice note",
        "tag_image": "[picture attached]",
        "tag_voice": "[voice note]",
        "need_situation": "Please enter a situation, picture or voice note first.",
        "thinking": "AFTERTHINK AI is thinking...",
        "ai_unavailable": "AI is unavailable right now, so keyword mode was used instead. ({err})",
        "h1": "💜 Emotion Radar",
        "btn_understand": "Understand the situation",
        "signals": "Possible emotional signals",
        "pressure": "⚠️ This situation may involve pressure.",
        "right_no": "You have the right to say no and set personal boundaries.",
        "think_feel": "Think about how this situation makes you feel. Your feelings matter.",
        "h2": "🔮 LIFECAST AI",
        "btn_futures": "Explore possible futures",
        "three_paths": "Three possible decision paths",
        "path_a": "PATH A",
        "path_b": "PATH B",
        "path_c": "PATH C",
        "path_a_fb": "Pause and think before responding.",
        "path_b_fb": "Set a respectful personal boundary.",
        "path_c_fb": "Ask a trusted adult for support.",
        "caption_scen": "These are possible scenarios, not predictions.",
        "sample_post": "Enter a sample social media post:",
        "post_ph": "Example: I study at ABC School...",
        "upload_post_img": "Or upload a screenshot of a post",
        "btn_dna": "Check my digital footprint",
        "need_post": "Please enter a sample post or upload a screenshot.",
        "need_cat": "Pick at least one category in the sidebar filter.",
        "found_info": "Possible personal information detected: ",
        "ai_review": "AI review: ",
        "no_sens_ai": "No obvious sensitive information detected by the AI. This does not guarantee privacy.",
        "no_sens_kw": "No obvious sensitive keywords detected. This does not guarantee privacy.",
        "risk_level": "Privacy risk level: {pct}%",
        "safer": "Safer version: ",
        "h4": "🌉 Human Bridge",
        "btn_reply": "Create a respectful reply",
        "suggested": "Suggested reply: ",
        "reply_fb": "I understand your point of view, but I would like my boundaries to be respected. Can we discuss this calmly?",
        "kai_intro": "🤗 Hi! I am Kai, your friendly AI buddy for staying safe online. Ask me anything! I am an AI, not a doctor. If you feel unsafe, tell a grown-up you trust right now.",
        "kai_greeting": "Hi, I'm Kai! 🤖💜 What is on your mind today?",
        "starter_0": "Someone sent me a mean message",
        "starter_1": "A friend asked for my password",
        "starter_2": "I feel left out online",
        "starter_3": "Is this link safe to click?",
        "kai_input": "Talk to Kai...",
        "kai_ph": "Example: Someone keeps leaving me out of our group chat",
        "send": "Send 💬",
        "kai_need_key": "I need GEMINI_API_KEY in Streamlit secrets to chat. 🔑 Until then, remember: pause, do not reply, and tell a grown-up you trust. 💜",
        "kai_fail": "Oh no, I had a problem and could not answer. 😕 Please try again in a moment.",
        "kai_problem": "Kai had a problem. ({err})",
        "kai_typing": "Kai is typing...",
        "kai_alert": "💜 You matter. Please tell a trusted grown-up right now, like a parent, teacher or school counselor, or call your local helpline.",
        "new_chat": "🧹 New chat with Kai",
        "hist_empty": "Nothing here yet. Try a feature above!",
        "hist_show": "Show:",
        "hist_all": "All features",
        "hist_you": "You said",
        "hist_ai": "Result",
        "hist_download": "⬇️ Download history",
        "hist_clear": "🗑️ Clear history",
        "hist_privacy": "History stays only in this browser session, unless you turned on saving in the sidebar. Pictures and audio are never stored, only text.",
        "f_emotion": "Emotion Radar",
        "f_lifecast": "LIFECAST AI",
        "f_dna": "Digital DNA",
        "f_bridge": "Human Bridge",
        "f_kai": "Chat with Kai",
        "footer_cap": "Think wisely. Stay safe. Protect your well-being.",
    },
    # ----------------------------------------------------- HINDI
    "हिन्दी": {
        "colour": "🎨 वेब का रंग",
        "ext_title": "🧩 काई एक्सटेंशन",
        "history": "📜 इतिहास",
        "lang_label": "🌐 भाषा",
        "gradient_theme": "ग्रेडिएंट थीम",
        "visual_filter": "विज़ुअल फ़िल्टर",
        "frosted": "फ्रॉस्टेड-ग्लास कार्ड (ब्लर)",
        "dna_filter": "🔐 डिजिटल DNA स्कैन फ़िल्टर",
        "look_for": "हम क्या खोजें?",
        "cat_passwords": "पासवर्ड और कोड",
        "cat_contact": "संपर्क जानकारी",
        "cat_school": "स्कूल / जगह",
        "ai_no_key": "Streamlit secrets में GEMINI_API_KEY नहीं मिली। ऐप सरल कीवर्ड मोड में चलेगा।",
        "save_history": "इतिहास इस डिवाइस पर सेव करें (फ़ाइल)",
        "save_history_help": "डिफ़ॉल्ट रूप से बंद। इसे तभी चालू करें जब इस कंप्यूटर को सिर्फ़ आप इस्तेमाल करते हों।",
        "h_situation": "🌍 अपनी स्थिति बताइए",
        "describe": "किसी ऑनलाइन स्थिति के बारे में लिखिए:",
        "placeholder": "उदाहरण: एक दोस्त मुझसे मेरा पासवर्ड माँग रहा है...",
        "attach": "📎 तस्वीर या अपनी आवाज़ जोड़ें (वैकल्पिक)",
        "upload_img": "स्क्रीनशॉट या तस्वीर अपलोड करें",
        "img_caption": "आपकी तस्वीर",
        "img_privacy": "सुझाव: अपलोड करने से पहले नाम, चेहरे, फ़ोन नंबर और पते छिपा दें।",
        "record_audio": "🎙️ वॉइस नोट रिकॉर्ड करें",
        "upload_audio": "या ऑडियो फ़ाइल अपलोड करें / खींचकर छोड़ें",
        "rec_unavailable": "रिकॉर्डिंग के लिए Streamlit 1.39 या नया चाहिए। आप ऑडियो फ़ाइल अपलोड कर सकते हैं।",
        "audio_big": "यह ऑडियो फ़ाइल बहुत बड़ी है (अधिकतम {mb} MB)।",
        "transcribing": "आपका वॉइस नोट सुना जा रहा है...",
        "transcript": "📝 वॉइस नोट में कहा गया:",
        "audio_fail": "ऑडियो समझ नहीं आया। कृपया फिर से कोशिश करें।",
        "voice_tag": "वॉइस नोट",
        "tag_image": "[तस्वीर जुड़ी है]",
        "tag_voice": "[वॉइस नोट]",
        "need_situation": "कृपया पहले कोई स्थिति, तस्वीर या वॉइस नोट दें।",
        "thinking": "AFTERTHINK AI सोच रहा है...",
        "ai_unavailable": "AI अभी उपलब्ध नहीं है, इसलिए कीवर्ड मोड इस्तेमाल हुआ। ({err})",
        "h1": "💜 इमोशन रडार",
        "btn_understand": "स्थिति समझें",
        "signals": "संभावित भावनात्मक संकेत",
        "pressure": "⚠️ इस स्थिति में दबाव हो सकता है।",
        "right_no": "आपको ना कहने और अपनी सीमाएँ तय करने का अधिकार है।",
        "think_feel": "सोचिए कि यह स्थिति आपको कैसा महसूस कराती है। आपकी भावनाएँ मायने रखती हैं।",
        "h2": "🔮 लाइफकास्ट AI",
        "btn_futures": "संभावित भविष्य देखें",
        "three_paths": "निर्णय के तीन संभावित रास्ते",
        "path_a": "रास्ता A",
        "path_b": "रास्ता B",
        "path_c": "रास्ता C",
        "path_a_fb": "जवाब देने से पहले रुकें और सोचें।",
        "path_b_fb": "सम्मानपूर्वक अपनी सीमा तय करें।",
        "path_c_fb": "किसी भरोसेमंद बड़े से मदद माँगें।",
        "caption_scen": "ये संभावित परिदृश्य हैं, भविष्यवाणियाँ नहीं।",
        "sample_post": "सोशल मीडिया पोस्ट का नमूना लिखें:",
        "post_ph": "उदाहरण: मैं ABC स्कूल में पढ़ता हूँ...",
        "upload_post_img": "या पोस्ट का स्क्रीनशॉट अपलोड करें",
        "btn_dna": "मेरा डिजिटल फ़ुटप्रिंट जाँचें",
        "need_post": "कृपया पोस्ट लिखें या स्क्रीनशॉट अपलोड करें।",
        "need_cat": "साइडबार फ़िल्टर में कम से कम एक श्रेणी चुनें।",
        "found_info": "संभावित निजी जानकारी मिली: ",
        "ai_review": "AI समीक्षा: ",
        "no_sens_ai": "AI को कोई स्पष्ट संवेदनशील जानकारी नहीं मिली। इसका मतलब पूरी गोपनीयता की गारंटी नहीं है।",
        "no_sens_kw": "कोई स्पष्ट संवेदनशील कीवर्ड नहीं मिला। इसका मतलब पूरी गोपनीयता की गारंटी नहीं है।",
        "risk_level": "गोपनीयता जोखिम स्तर: {pct}%",
        "safer": "ज़्यादा सुरक्षित रूप: ",
        "h4": "🌉 ह्यूमन ब्रिज",
        "btn_reply": "सम्मानजनक जवाब बनाएँ",
        "suggested": "सुझाया गया जवाब: ",
        "reply_fb": "मैं आपकी बात समझता/समझती हूँ, लेकिन मैं चाहता/चाहती हूँ कि मेरी सीमाओं का सम्मान किया जाए। क्या हम इस पर शांति से बात कर सकते हैं?",
        "kai_intro": "🤗 नमस्ते! मैं काई हूँ, ऑनलाइन सुरक्षित रहने में आपका दोस्ताना AI साथी। कुछ भी पूछिए! मैं AI हूँ, डॉक्टर नहीं। अगर आप असुरक्षित महसूस करें, तो अभी किसी भरोसेमंद बड़े को बताइए।",
        "kai_greeting": "नमस्ते, मैं काई हूँ! 🤖💜 आज आपके मन में क्या है?",
        "starter_0": "किसी ने मुझे बुरा मैसेज भेजा",
        "starter_1": "एक दोस्त ने मेरा पासवर्ड माँगा",
        "starter_2": "मुझे ऑनलाइन अकेला महसूस होता है",
        "starter_3": "क्या यह लिंक खोलना सुरक्षित है?",
        "kai_input": "काई से बात करें...",
        "kai_ph": "उदाहरण: कोई मुझे हमारे ग्रुप चैट से बाहर रखता है",
        "send": "भेजें 💬",
        "kai_need_key": "बात करने के लिए मुझे Streamlit secrets में GEMINI_API_KEY चाहिए। 🔑 तब तक याद रखें: रुकें, जवाब न दें, और किसी भरोसेमंद बड़े को बताएँ। 💜",
        "kai_fail": "अरे, मुझसे कुछ गड़बड़ हो गई और मैं जवाब नहीं दे सका। 😕 कृपया थोड़ी देर में फिर कोशिश करें।",
        "kai_problem": "काई को समस्या हुई। ({err})",
        "kai_typing": "काई लिख रहा है...",
        "kai_alert": "💜 आप मायने रखते हैं। कृपया अभी किसी भरोसेमंद बड़े को बताइए, जैसे माता-पिता, शिक्षक या स्कूल काउंसलर, या अपनी स्थानीय हेल्पलाइन पर कॉल करें।",
        "new_chat": "🧹 काई के साथ नई चैट",
        "hist_empty": "अभी यहाँ कुछ नहीं है। ऊपर कोई फ़ीचर आज़माइए!",
        "hist_show": "दिखाएँ:",
        "hist_all": "सभी फ़ीचर",
        "hist_you": "आपने कहा",
        "hist_ai": "नतीजा",
        "hist_download": "⬇️ इतिहास डाउनलोड करें",
        "hist_clear": "🗑️ इतिहास मिटाएँ",
        "hist_privacy": "इतिहास सिर्फ़ इस ब्राउज़र सेशन में रहता है, जब तक आपने साइडबार में सेव करना चालू न किया हो। तस्वीरें और ऑडियो कभी सेव नहीं होते, सिर्फ़ टेक्स्ट।",
        "f_emotion": "इमोशन रडार",
        "f_lifecast": "लाइफकास्ट AI",
        "f_dna": "डिजिटल DNA",
        "f_bridge": "ह्यूमन ब्रिज",
        "f_kai": "काई से चैट",
        "footer_cap": "समझदारी से सोचें। सुरक्षित रहें। अपनी भलाई की रक्षा करें।",
    },
    # ----------------------------------------------------- KANNADA
    "ಕನ್ನಡ": {
        "colour": "🎨 ವೆಬ್ ಬಣ್ಣ",
        "ext_title": "🧩 ಕೈ ಎಕ್ಸ್‌ಟೆನ್ಶನ್",
        "history": "📜 ಇತಿಹಾಸ",
        "lang_label": "🌐 ಭಾಷೆ",
        "gradient_theme": "ಗ್ರೇಡಿಯಂಟ್ ಥೀಮ್",
        "visual_filter": "ವಿಷುಯಲ್ ಫಿಲ್ಟರ್",
        "frosted": "ಫ್ರಾಸ್ಟೆಡ್-ಗ್ಲಾಸ್ ಕಾರ್ಡ್‌ಗಳು (ಬ್ಲರ್)",
        "dna_filter": "🔐 ಡಿಜಿಟಲ್ DNA ಸ್ಕ್ಯಾನ್ ಫಿಲ್ಟರ್",
        "look_for": "ನಾವು ಏನನ್ನು ಹುಡುಕಬೇಕು?",
        "cat_passwords": "ಪಾಸ್‌ವರ್ಡ್ ಮತ್ತು ಕೋಡ್‌ಗಳು",
        "cat_contact": "ಸಂಪರ್ಕ ವಿವರಗಳು",
        "cat_school": "ಶಾಲೆ / ಸ್ಥಳ",
        "ai_no_key": "Streamlit secrets ನಲ್ಲಿ GEMINI_API_KEY ಇಲ್ಲ. ಆ್ಯಪ್ ಸರಳ ಕೀವರ್ಡ್ ಮೋಡ್‌ನಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತದೆ.",
        "save_history": "ಇತಿಹಾಸವನ್ನು ಈ ಸಾಧನದಲ್ಲಿ ಉಳಿಸಿ (ಫೈಲ್)",
        "save_history_help": "ಡೀಫಾಲ್ಟ್ ಆಗಿ ಆಫ್. ಈ ಕಂಪ್ಯೂಟರ್ ಅನ್ನು ನೀವೊಬ್ಬರೇ ಬಳಸಿದರೆ ಮಾತ್ರ ಆನ್ ಮಾಡಿ.",
        "h_situation": "🌍 ನಿಮ್ಮ ಪರಿಸ್ಥಿತಿ ಹೇಳಿ",
        "describe": "ಆನ್‌ಲೈನ್ ಪರಿಸ್ಥಿತಿಯನ್ನು ವಿವರಿಸಿ:",
        "placeholder": "ಉದಾಹರಣೆ: ಒಬ್ಬ ಸ್ನೇಹಿತ ನನ್ನ ಪಾಸ್‌ವರ್ಡ್ ಕೇಳುತ್ತಿದ್ದಾನೆ...",
        "attach": "📎 ಚಿತ್ರ ಅಥವಾ ನಿಮ್ಮ ಧ್ವನಿ ಸೇರಿಸಿ (ಐಚ್ಛಿಕ)",
        "upload_img": "ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಅಥವಾ ಚಿತ್ರ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ",
        "img_caption": "ನಿಮ್ಮ ಚಿತ್ರ",
        "img_privacy": "ಸಲಹೆ: ಅಪ್‌ಲೋಡ್ ಮಾಡುವ ಮುನ್ನ ಹೆಸರುಗಳು, ಮುಖಗಳು, ಫೋನ್ ಸಂಖ್ಯೆ ಮತ್ತು ವಿಳಾಸಗಳನ್ನು ಮರೆಮಾಡಿ.",
        "record_audio": "🎙️ ಧ್ವನಿ ಟಿಪ್ಪಣಿ ರೆಕಾರ್ಡ್ ಮಾಡಿ",
        "upload_audio": "ಅಥವಾ ಆಡಿಯೋ ಫೈಲ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ / ಎಳೆದು ಬಿಡಿ",
        "rec_unavailable": "ರೆಕಾರ್ಡಿಂಗ್‌ಗೆ Streamlit 1.39 ಅಥವಾ ಹೊಸದು ಬೇಕು. ನೀವು ಆಡಿಯೋ ಫೈಲ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಬಹುದು.",
        "audio_big": "ಆ ಆಡಿಯೋ ಫೈಲ್ ತುಂಬಾ ದೊಡ್ಡದಾಗಿದೆ (ಗರಿಷ್ಠ {mb} MB).",
        "transcribing": "ನಿಮ್ಮ ಧ್ವನಿ ಟಿಪ್ಪಣಿಯನ್ನು ಕೇಳಲಾಗುತ್ತಿದೆ...",
        "transcript": "📝 ಧ್ವನಿ ಟಿಪ್ಪಣಿಯಲ್ಲಿ ಹೇಳಿದ್ದು:",
        "audio_fail": "ಆಡಿಯೋ ಅರ್ಥವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        "voice_tag": "ಧ್ವನಿ ಟಿಪ್ಪಣಿ",
        "tag_image": "[ಚಿತ್ರ ಸೇರಿಸಲಾಗಿದೆ]",
        "tag_voice": "[ಧ್ವನಿ ಟಿಪ್ಪಣಿ]",
        "need_situation": "ದಯವಿಟ್ಟು ಮೊದಲು ಪರಿಸ್ಥಿತಿ, ಚಿತ್ರ ಅಥವಾ ಧ್ವನಿ ಟಿಪ್ಪಣಿ ನೀಡಿ.",
        "thinking": "AFTERTHINK AI ಯೋಚಿಸುತ್ತಿದೆ...",
        "ai_unavailable": "AI ಈಗ ಲಭ್ಯವಿಲ್ಲ, ಆದ್ದರಿಂದ ಕೀವರ್ಡ್ ಮೋಡ್ ಬಳಸಲಾಯಿತು. ({err})",
        "h1": "💜 ಎಮೋಷನ್ ರಾಡಾರ್",
        "btn_understand": "ಪರಿಸ್ಥಿತಿಯನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳಿ",
        "signals": "ಸಂಭಾವ್ಯ ಭಾವನಾತ್ಮಕ ಸೂಚನೆಗಳು",
        "pressure": "⚠️ ಈ ಪರಿಸ್ಥಿತಿಯಲ್ಲಿ ಒತ್ತಡ ಇರಬಹುದು.",
        "right_no": "ಇಲ್ಲ ಎನ್ನುವ ಮತ್ತು ನಿಮ್ಮ ಮಿತಿಗಳನ್ನು ಹೊಂದಿಸುವ ಹಕ್ಕು ನಿಮಗಿದೆ.",
        "think_feel": "ಈ ಪರಿಸ್ಥಿತಿ ನಿಮಗೆ ಹೇಗೆ ಅನಿಸುತ್ತದೆ ಎಂದು ಯೋಚಿಸಿ. ನಿಮ್ಮ ಭಾವನೆಗಳು ಮುಖ್ಯ.",
        "h2": "🔮 ಲೈಫ್‌ಕಾಸ್ಟ್ AI",
        "btn_futures": "ಸಂಭಾವ್ಯ ಭವಿಷ್ಯಗಳನ್ನು ನೋಡಿ",
        "three_paths": "ನಿರ್ಧಾರದ ಮೂರು ಸಂಭಾವ್ಯ ದಾರಿಗಳು",
        "path_a": "ದಾರಿ A",
        "path_b": "ದಾರಿ B",
        "path_c": "ದಾರಿ C",
        "path_a_fb": "ಪ್ರತಿಕ್ರಿಯಿಸುವ ಮುನ್ನ ನಿಲ್ಲಿ ಮತ್ತು ಯೋಚಿಸಿ.",
        "path_b_fb": "ಗೌರವದಿಂದ ನಿಮ್ಮ ಮಿತಿಯನ್ನು ಹೊಂದಿಸಿ.",
        "path_c_fb": "ನಂಬಿಕಸ್ಥ ದೊಡ್ಡವರ ಸಹಾಯ ಕೇಳಿ.",
        "caption_scen": "ಇವು ಸಂಭಾವ್ಯ ಸನ್ನಿವೇಶಗಳು, ಭವಿಷ್ಯವಾಣಿಗಳಲ್ಲ.",
        "sample_post": "ಸಾಮಾಜಿಕ ಮಾಧ್ಯಮ ಪೋಸ್ಟ್‌ನ ಮಾದರಿ ಬರೆಯಿರಿ:",
        "post_ph": "ಉದಾಹರಣೆ: ನಾನು ABC ಶಾಲೆಯಲ್ಲಿ ಓದುತ್ತೇನೆ...",
        "upload_post_img": "ಅಥವಾ ಪೋಸ್ಟ್‌ನ ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ",
        "btn_dna": "ನನ್ನ ಡಿಜಿಟಲ್ ಹೆಜ್ಜೆಗುರುತು ಪರಿಶೀಲಿಸಿ",
        "need_post": "ದಯವಿಟ್ಟು ಪೋಸ್ಟ್ ಬರೆಯಿರಿ ಅಥವಾ ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
        "need_cat": "ಸೈಡ್‌ಬಾರ್ ಫಿಲ್ಟರ್‌ನಲ್ಲಿ ಕನಿಷ್ಠ ಒಂದು ವರ್ಗ ಆರಿಸಿ.",
        "found_info": "ಸಂಭಾವ್ಯ ವೈಯಕ್ತಿಕ ಮಾಹಿತಿ ಪತ್ತೆಯಾಗಿದೆ: ",
        "ai_review": "AI ವಿಮರ್ಶೆ: ",
        "no_sens_ai": "AI ಗೆ ಸ್ಪಷ್ಟ ಸೂಕ್ಷ್ಮ ಮಾಹಿತಿ ಕಂಡುಬಂದಿಲ್ಲ. ಇದು ಗೌಪ್ಯತೆಯ ಖಾತರಿಯಲ್ಲ.",
        "no_sens_kw": "ಸ್ಪಷ್ಟ ಸೂಕ್ಷ್ಮ ಕೀವರ್ಡ್‌ಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ಇದು ಗೌಪ್ಯತೆಯ ಖಾತರಿಯಲ್ಲ.",
        "risk_level": "ಗೌಪ್ಯತೆ ಅಪಾಯ ಮಟ್ಟ: {pct}%",
        "safer": "ಹೆಚ್ಚು ಸುರಕ್ಷಿತ ರೂಪ: ",
        "h4": "🌉 ಹ್ಯೂಮನ್ ಬ್ರಿಡ್ಜ್",
        "btn_reply": "ಗೌರವಯುತ ಉತ್ತರ ರಚಿಸಿ",
        "suggested": "ಸೂಚಿತ ಉತ್ತರ: ",
        "reply_fb": "ನಿಮ್ಮ ಮಾತು ನನಗೆ ಅರ್ಥವಾಗುತ್ತದೆ, ಆದರೆ ನನ್ನ ಮಿತಿಗಳನ್ನು ಗೌರವಿಸಬೇಕೆಂದು ನಾನು ಬಯಸುತ್ತೇನೆ. ನಾವು ಇದರ ಬಗ್ಗೆ ಶಾಂತವಾಗಿ ಮಾತನಾಡಬಹುದೇ?",
        "kai_intro": "🤗 ನಮಸ್ಕಾರ! ನಾನು ಕೈ, ಆನ್‌ಲೈನ್‌ನಲ್ಲಿ ಸುರಕ್ಷಿತವಾಗಿರಲು ನಿಮ್ಮ ಸ್ನೇಹಪರ AI ಗೆಳೆಯ. ಏನು ಬೇಕಾದರೂ ಕೇಳಿ! ನಾನು AI, ವೈದ್ಯನಲ್ಲ. ನಿಮಗೆ ಅಸುರಕ್ಷಿತ ಅನಿಸಿದರೆ, ಈಗಲೇ ನಂಬಿಕಸ್ಥ ದೊಡ್ಡವರಿಗೆ ಹೇಳಿ.",
        "kai_greeting": "ನಮಸ್ಕಾರ, ನಾನು ಕೈ! 🤖💜 ಇಂದು ನಿಮ್ಮ ಮನಸ್ಸಿನಲ್ಲಿ ಏನಿದೆ?",
        "starter_0": "ಯಾರೋ ನನಗೆ ಕೆಟ್ಟ ಸಂದೇಶ ಕಳುಹಿಸಿದರು",
        "starter_1": "ಒಬ್ಬ ಸ್ನೇಹಿತ ನನ್ನ ಪಾಸ್‌ವರ್ಡ್ ಕೇಳಿದ",
        "starter_2": "ನನಗೆ ಆನ್‌ಲೈನ್‌ನಲ್ಲಿ ಒಂಟಿ ಅನಿಸುತ್ತಿದೆ",
        "starter_3": "ಈ ಲಿಂಕ್ ಕ್ಲಿಕ್ ಮಾಡಲು ಸುರಕ್ಷಿತವೇ?",
        "kai_input": "ಕೈ ಜೊತೆ ಮಾತಾಡಿ...",
        "kai_ph": "ಉದಾಹರಣೆ: ಯಾರೋ ನನ್ನನ್ನು ನಮ್ಮ ಗ್ರೂಪ್ ಚಾಟ್‌ನಿಂದ ಹೊರಗಿಡುತ್ತಿದ್ದಾರೆ",
        "send": "ಕಳುಹಿಸಿ 💬",
        "kai_need_key": "ಚಾಟ್ ಮಾಡಲು ನನಗೆ Streamlit secrets ನಲ್ಲಿ GEMINI_API_KEY ಬೇಕು. 🔑 ಅಲ್ಲಿಯವರೆಗೆ ನೆನಪಿಡಿ: ನಿಲ್ಲಿ, ಉತ್ತರಿಸಬೇಡಿ, ಮತ್ತು ನಂಬಿಕಸ್ಥ ದೊಡ್ಡವರಿಗೆ ಹೇಳಿ. 💜",
        "kai_fail": "ಅಯ್ಯೋ, ನನಗೆ ಸಮಸ್ಯೆಯಾಯಿತು, ಉತ್ತರಿಸಲು ಆಗಲಿಲ್ಲ. 😕 ದಯವಿಟ್ಟು ಸ್ವಲ್ಪ ಸಮಯದ ನಂತರ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        "kai_problem": "ಕೈ ಗೆ ಸಮಸ್ಯೆಯಾಯಿತು. ({err})",
        "kai_typing": "ಕೈ ಬರೆಯುತ್ತಿದೆ...",
        "kai_alert": "💜 ನೀವು ಮುಖ್ಯ. ದಯವಿಟ್ಟು ಈಗಲೇ ನಂಬಿಕಸ್ಥ ದೊಡ್ಡವರಿಗೆ ಹೇಳಿ, ಪೋಷಕರು, ಶಿಕ್ಷಕರು ಅಥವಾ ಶಾಲಾ ಸಲಹೆಗಾರರು, ಅಥವಾ ನಿಮ್ಮ ಸ್ಥಳೀಯ ಸಹಾಯವಾಣಿಗೆ ಕರೆ ಮಾಡಿ.",
        "new_chat": "🧹 ಕೈ ಜೊತೆ ಹೊಸ ಚಾಟ್",
        "hist_empty": "ಇನ್ನೂ ಏನೂ ಇಲ್ಲ. ಮೇಲಿನ ಯಾವುದಾದರೂ ವೈಶಿಷ್ಟ್ಯ ಪ್ರಯತ್ನಿಸಿ!",
        "hist_show": "ತೋರಿಸಿ:",
        "hist_all": "ಎಲ್ಲಾ ವೈಶಿಷ್ಟ್ಯಗಳು",
        "hist_you": "ನೀವು ಹೇಳಿದ್ದು",
        "hist_ai": "ಫಲಿತಾಂಶ",
        "hist_download": "⬇️ ಇತಿಹಾಸ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ",
        "hist_clear": "🗑️ ಇತಿಹಾಸ ಅಳಿಸಿ",
        "hist_privacy": "ಸೈಡ್‌ಬಾರ್‌ನಲ್ಲಿ ಉಳಿಸುವುದನ್ನು ಆನ್ ಮಾಡದಿದ್ದರೆ ಇತಿಹಾಸ ಈ ಬ್ರೌಸರ್ ಸೆಷನ್‌ನಲ್ಲಿ ಮಾತ್ರ ಇರುತ್ತದೆ. ಚಿತ್ರಗಳು ಮತ್ತು ಆಡಿಯೋ ಎಂದಿಗೂ ಉಳಿಸಲ್ಪಡುವುದಿಲ್ಲ, ಕೇವಲ ಪಠ್ಯ.",
        "f_emotion": "ಎಮೋಷನ್ ರಾಡಾರ್",
        "f_lifecast": "ಲೈಫ್‌ಕಾಸ್ಟ್ AI",
        "f_dna": "ಡಿಜಿಟಲ್ DNA",
        "f_bridge": "ಹ್ಯೂಮನ್ ಬ್ರಿಡ್ಜ್",
        "f_kai": "ಕೈ ಜೊತೆ ಚಾಟ್",
        "footer_cap": "ಬುದ್ಧಿವಂತಿಕೆಯಿಂದ ಯೋಚಿಸಿ. ಸುರಕ್ಷಿತವಾಗಿರಿ. ನಿಮ್ಮ ಯೋಗಕ್ಷೇಮ ರಕ್ಷಿಸಿ.",
    },
    # ----------------------------------------------------- SPANISH
    "Español": {
        "colour": "🎨 Color de la web",
        "ext_title": "🧩 Extensión de Kai",
        "history": "📜 Historial",
        "lang_label": "🌐 Idioma",
        "gradient_theme": "Tema de degradado",
        "visual_filter": "Filtro visual",
        "frosted": "Tarjetas de cristal esmerilado (desenfoque)",
        "dna_filter": "🔐 Filtro de escaneo de ADN digital",
        "look_for": "¿Qué debemos buscar?",
        "cat_passwords": "Contraseñas y códigos",
        "cat_contact": "Datos de contacto",
        "cat_school": "Escuela / lugar",
        "ai_no_key": "No se encontró GEMINI_API_KEY en Streamlit secrets. La app usa el modo simple de palabras clave.",
        "save_history": "Guardar historial en este dispositivo (archivo)",
        "save_history_help": "Desactivado por defecto. Actívalo solo si eres la única persona que usa este ordenador.",
        "h_situation": "🌍 Cuéntanos tu situación",
        "describe": "Describe una situación en línea:",
        "placeholder": "Ejemplo: Un amigo me está pidiendo mi contraseña...",
        "attach": "📎 Añade una imagen o tu voz (opcional)",
        "upload_img": "Sube una captura o imagen",
        "img_caption": "Tu imagen",
        "img_privacy": "Consejo: oculta nombres, caras, teléfonos y direcciones antes de subirla.",
        "record_audio": "🎙️ Graba una nota de voz",
        "upload_audio": "O sube / arrastra un archivo de audio",
        "rec_unavailable": "La grabación necesita Streamlit 1.39 o superior. Aún puedes subir un archivo de audio.",
        "audio_big": "Ese archivo de audio es demasiado grande (máx. {mb} MB).",
        "transcribing": "Escuchando tu nota de voz...",
        "transcript": "📝 La nota de voz dice:",
        "audio_fail": "No se pudo entender el audio. Inténtalo de nuevo.",
        "voice_tag": "Nota de voz",
        "tag_image": "[imagen adjunta]",
        "tag_voice": "[nota de voz]",
        "need_situation": "Primero escribe una situación, sube una imagen o graba una nota de voz.",
        "thinking": "AFTERTHINK AI está pensando...",
        "ai_unavailable": "La IA no está disponible ahora, así que se usó el modo de palabras clave. ({err})",
        "h1": "💜 Radar de emociones",
        "btn_understand": "Entender la situación",
        "signals": "Posibles señales emocionales",
        "pressure": "⚠️ Esta situación podría implicar presión.",
        "right_no": "Tienes derecho a decir que no y a poner límites personales.",
        "think_feel": "Piensa en cómo te hace sentir esta situación. Tus sentimientos importan.",
        "h2": "🔮 LIFECAST AI",
        "btn_futures": "Explorar posibles futuros",
        "three_paths": "Tres posibles caminos de decisión",
        "path_a": "CAMINO A",
        "path_b": "CAMINO B",
        "path_c": "CAMINO C",
        "path_a_fb": "Haz una pausa y piensa antes de responder.",
        "path_b_fb": "Pon un límite personal con respeto.",
        "path_c_fb": "Pide apoyo a un adulto de confianza.",
        "caption_scen": "Son escenarios posibles, no predicciones.",
        "sample_post": "Escribe una publicación de ejemplo de redes sociales:",
        "post_ph": "Ejemplo: Estudio en la escuela ABC...",
        "upload_post_img": "O sube una captura de una publicación",
        "btn_dna": "Revisar mi huella digital",
        "need_post": "Escribe una publicación de ejemplo o sube una captura.",
        "need_cat": "Elige al menos una categoría en el filtro de la barra lateral.",
        "found_info": "Posible información personal detectada: ",
        "ai_review": "Revisión de la IA: ",
        "no_sens_ai": "La IA no detectó información sensible evidente. Esto no garantiza la privacidad.",
        "no_sens_kw": "No se detectaron palabras clave sensibles evidentes. Esto no garantiza la privacidad.",
        "risk_level": "Nivel de riesgo de privacidad: {pct}%",
        "safer": "Versión más segura: ",
        "h4": "🌉 Puente humano",
        "btn_reply": "Crear una respuesta respetuosa",
        "suggested": "Respuesta sugerida: ",
        "reply_fb": "Entiendo tu punto de vista, pero me gustaría que se respeten mis límites. ¿Podemos hablarlo con calma?",
        "kai_intro": "🤗 ¡Hola! Soy Kai, tu amigo de IA para mantenerte seguro en línea. ¡Pregúntame lo que quieras! Soy una IA, no un médico. Si te sientes inseguro, díselo ahora mismo a un adulto de confianza.",
        "kai_greeting": "¡Hola, soy Kai! 🤖💜 ¿Qué tienes en mente hoy?",
        "starter_0": "Alguien me envió un mensaje cruel",
        "starter_1": "Un amigo me pidió mi contraseña",
        "starter_2": "Me siento excluido en línea",
        "starter_3": "¿Es seguro hacer clic en este enlace?",
        "kai_input": "Habla con Kai...",
        "kai_ph": "Ejemplo: Alguien me deja fuera del chat del grupo",
        "send": "Enviar 💬",
        "kai_need_key": "Necesito GEMINI_API_KEY en Streamlit secrets para chatear. 🔑 Mientras tanto, recuerda: haz una pausa, no respondas y cuéntaselo a un adulto de confianza. 💜",
        "kai_fail": "Oh no, tuve un problema y no pude responder. 😕 Inténtalo de nuevo en un momento.",
        "kai_problem": "Kai tuvo un problema. ({err})",
        "kai_typing": "Kai está escribiendo...",
        "kai_alert": "💜 Tú importas. Cuéntaselo ahora mismo a un adulto de confianza, como tus padres, un profesor o el orientador escolar, o llama a tu línea de ayuda local.",
        "new_chat": "🧹 Nuevo chat con Kai",
        "hist_empty": "Aún no hay nada. ¡Prueba una función de arriba!",
        "hist_show": "Mostrar:",
        "hist_all": "Todas las funciones",
        "hist_you": "Tú dijiste",
        "hist_ai": "Resultado",
        "hist_download": "⬇️ Descargar historial",
        "hist_clear": "🗑️ Borrar historial",
        "hist_privacy": "El historial solo permanece en esta sesión del navegador, salvo que actives el guardado en la barra lateral. Las imágenes y el audio nunca se guardan, solo el texto.",
        "f_emotion": "Radar de emociones",
        "f_lifecast": "LIFECAST AI",
        "f_dna": "ADN digital",
        "f_bridge": "Puente humano",
        "f_kai": "Chat con Kai",
        "footer_cap": "Piensa con sabiduría. Mantente seguro. Protege tu bienestar.",
    },
    # ----------------------------------------------------- FRENCH
    "Français": {
        "colour": "🎨 Couleur du site",
        "ext_title": "🧩 Extension Kai",
        "history": "📜 Historique",
        "lang_label": "🌐 Langue",
        "gradient_theme": "Thème dégradé",
        "visual_filter": "Filtre visuel",
        "frosted": "Cartes en verre dépoli (flou)",
        "dna_filter": "🔐 Filtre d'analyse ADN numérique",
        "look_for": "Que devons-nous chercher ?",
        "cat_passwords": "Mots de passe et codes",
        "cat_contact": "Coordonnées",
        "cat_school": "École / lieu",
        "ai_no_key": "Aucune clé GEMINI_API_KEY trouvée dans Streamlit secrets. L'application utilise le mode simple par mots-clés.",
        "save_history": "Enregistrer l'historique sur cet appareil (fichier)",
        "save_history_help": "Désactivé par défaut. Activez-le seulement si vous êtes la seule personne à utiliser cet ordinateur.",
        "h_situation": "🌍 Raconte-nous ta situation",
        "describe": "Décris une situation en ligne :",
        "placeholder": "Exemple : Un ami me demande mon mot de passe...",
        "attach": "📎 Ajoute une image ou ta voix (facultatif)",
        "upload_img": "Téléverse une capture d'écran ou une image",
        "img_caption": "Ton image",
        "img_privacy": "Astuce : cache les noms, visages, numéros de téléphone et adresses avant de téléverser.",
        "record_audio": "🎙️ Enregistre un message vocal",
        "upload_audio": "Ou téléverse / glisse un fichier audio",
        "rec_unavailable": "L'enregistrement demande Streamlit 1.39 ou plus récent. Tu peux quand même téléverser un fichier audio.",
        "audio_big": "Ce fichier audio est trop volumineux (max {mb} Mo).",
        "transcribing": "J'écoute ton message vocal...",
        "transcript": "📝 Le message vocal dit :",
        "audio_fail": "Impossible de comprendre l'audio. Réessaie.",
        "voice_tag": "Message vocal",
        "tag_image": "[image jointe]",
        "tag_voice": "[message vocal]",
        "need_situation": "Saisis d'abord une situation, une image ou un message vocal.",
        "thinking": "AFTERTHINK AI réfléchit...",
        "ai_unavailable": "L'IA n'est pas disponible pour le moment, le mode mots-clés a donc été utilisé. ({err})",
        "h1": "💜 Radar des émotions",
        "btn_understand": "Comprendre la situation",
        "signals": "Signaux émotionnels possibles",
        "pressure": "⚠️ Cette situation peut impliquer de la pression.",
        "right_no": "Tu as le droit de dire non et de fixer tes limites personnelles.",
        "think_feel": "Pense à ce que cette situation te fait ressentir. Tes sentiments comptent.",
        "h2": "🔮 LIFECAST AI",
        "btn_futures": "Explorer les futurs possibles",
        "three_paths": "Trois chemins de décision possibles",
        "path_a": "CHEMIN A",
        "path_b": "CHEMIN B",
        "path_c": "CHEMIN C",
        "path_a_fb": "Fais une pause et réfléchis avant de répondre.",
        "path_b_fb": "Fixe une limite personnelle avec respect.",
        "path_c_fb": "Demande l'aide d'un adulte de confiance.",
        "caption_scen": "Ce sont des scénarios possibles, pas des prédictions.",
        "sample_post": "Saisis un exemple de publication sur les réseaux sociaux :",
        "post_ph": "Exemple : J'étudie à l'école ABC...",
        "upload_post_img": "Ou téléverse une capture d'une publication",
        "btn_dna": "Vérifier mon empreinte numérique",
        "need_post": "Saisis une publication ou téléverse une capture d'écran.",
        "need_cat": "Choisis au moins une catégorie dans le filtre de la barre latérale.",
        "found_info": "Informations personnelles possibles détectées : ",
        "ai_review": "Analyse de l'IA : ",
        "no_sens_ai": "L'IA n'a détecté aucune information sensible évidente. Cela ne garantit pas la confidentialité.",
        "no_sens_kw": "Aucun mot-clé sensible évident détecté. Cela ne garantit pas la confidentialité.",
        "risk_level": "Niveau de risque pour la vie privée : {pct}%",
        "safer": "Version plus sûre : ",
        "h4": "🌉 Pont humain",
        "btn_reply": "Créer une réponse respectueuse",
        "suggested": "Réponse suggérée : ",
        "reply_fb": "Je comprends ton point de vue, mais j'aimerais que mes limites soient respectées. Pouvons-nous en discuter calmement ?",
        "kai_intro": "🤗 Salut ! Je suis Kai, ton copain IA pour rester en sécurité en ligne. Pose-moi toutes tes questions ! Je suis une IA, pas un médecin. Si tu te sens en danger, parle tout de suite à un adulte de confiance.",
        "kai_greeting": "Salut, je suis Kai ! 🤖💜 À quoi penses-tu aujourd'hui ?",
        "starter_0": "Quelqu'un m'a envoyé un message méchant",
        "starter_1": "Un ami m'a demandé mon mot de passe",
        "starter_2": "Je me sens exclu en ligne",
        "starter_3": "Ce lien est-il sûr ?",
        "kai_input": "Parle à Kai...",
        "kai_ph": "Exemple : Quelqu'un me laisse toujours de côté dans notre groupe de discussion",
        "send": "Envoyer 💬",
        "kai_need_key": "J'ai besoin de GEMINI_API_KEY dans Streamlit secrets pour discuter. 🔑 En attendant, souviens-toi : fais une pause, ne réponds pas et parle à un adulte de confiance. 💜",
        "kai_fail": "Oh non, j'ai eu un problème et je n'ai pas pu répondre. 😕 Réessaie dans un instant.",
        "kai_problem": "Kai a eu un problème. ({err})",
        "kai_typing": "Kai écrit...",
        "kai_alert": "💜 Tu comptes. Parle tout de suite à un adulte de confiance, comme un parent, un enseignant ou le conseiller de l'école, ou appelle ta ligne d'aide locale.",
        "new_chat": "🧹 Nouvelle discussion avec Kai",
        "hist_empty": "Rien ici pour l'instant. Essaie une fonction ci-dessus !",
        "hist_show": "Afficher :",
        "hist_all": "Toutes les fonctions",
        "hist_you": "Tu as dit",
        "hist_ai": "Résultat",
        "hist_download": "⬇️ Télécharger l'historique",
        "hist_clear": "🗑️ Effacer l'historique",
        "hist_privacy": "L'historique reste uniquement dans cette session du navigateur, sauf si tu as activé l'enregistrement dans la barre latérale. Les images et l'audio ne sont jamais conservés, seulement le texte.",
        "f_emotion": "Radar des émotions",
        "f_lifecast": "LIFECAST AI",
        "f_dna": "ADN numérique",
        "f_bridge": "Pont humain",
        "f_kai": "Discussion avec Kai",
        "footer_cap": "Réfléchis bien. Reste en sécurité. Protège ton bien-être.",
    },
}


# Strings that are translated automatically for every language
UI["English"].update({
    "name_emoti": "EmotiGuide",
    "name_kai": "ChatWithKai",
    "name_post": "BeforeYouPost",
    "name_history": "MyHistory",
    "name_dna": "Digital DNA",
    "tr_busy": "Translating...",
    "tr_warn": "Translation is unavailable right now, so some text is in English.",
    "motto": "Think Safer. Surf Safer. Be Safer.",
    "btn_home": "⬅️ Home",
    "tile_emoti": "Human Bridge, LIFECAST AI, Emotion Radar",
    "tile_kai": "Talk to Kai, your AI buddy",
    "tile_post": "Digital DNA",
    "tile_history": "See what you checked earlier",
})

CRISIS_ENGLISH = 8  # the first entries of KAI_CRISIS_WORDS are English
UI["English"].update({f"crisis_{i}": phrase for i, phrase
                      in enumerate(KAI_CRISIS_WORDS[:CRISIS_ENGLISH])})

# Every language Google Translate supports, after the hand-written ones
GOOGLE_CODES = GoogleTranslator().get_supported_languages(as_dict=True)
for _name in sorted(GOOGLE_CODES):
    if _name.title() not in LANGUAGES.values():
        LANGUAGES[_name.title()] = _name.title()

# Words that must stay as they are during translation
KEEP = re.compile(r"\{\w+\}|AfterThink AI|LIFECAST AI|Kai\b|Gemini|Chrome")


def translate_one(text, code):
    """Translate one string while protecting names and {placeholders}."""
    kept = []

    def hide(match):
        kept.append(match.group(0))
        return "{%d}" % (len(kept) - 1)

    result = GoogleTranslator(source="en", target=code).translate(
        KEEP.sub(hide, text))
    for number, original in enumerate(kept):
        token = "{%d}" % number
        if not result or token not in result:
            return text  # damaged in translation: keep English
        result = result.replace(token, original)
    return result or text


@st.cache_resource
def translation_store():
    """Finished translations, shared by all visitors: {language: {key: text}}."""
    return {}


def gemini_translate(language, missing):
    """First choice: Gemini sees whole groups of text, so it reads naturally."""
    client = get_client()
    if client is None:
        return {}
    # Safety phrases go separately, so a refusal there cannot block the menus
    ui = [item for item in missing if not item[0].startswith("crisis_")]
    safety = [item for item in missing if item[0].startswith("crisis_")]
    groups = [ui[n:n + 70] for n in range(0, len(ui), 70)] + [safety]

    result = {}
    for group in groups:
        if not group:
            continue
        english = dict(group)
        try:
            reply = client.models.generate_content(
                model=MODEL_NAME,
                contents=(
                    f"You are localising an online-safety app for young people "
                    f"into {language}. Translate every value of this JSON into "
                    f"simple, natural, everyday {language}, as a native speaker "
                    "would say it, not word for word. The keys show where each "
                    "text is used: btn_ is a button, ph_ or _ph is an example "
                    "hint, w_ is a word to detect in posts, crisis_ is a phrase "
                    "to detect so that help can be offered. Keep keys, emojis, "
                    "markdown, numbers, {placeholders} and the names AfterThink "
                    "AI and Kai unchanged. Reply with JSON only.\n"
                    + json.dumps(english, ensure_ascii=False)),
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"),
            )
            data = json.loads(reply.text)
            result.update({
                key: text for key, text in data.items()
                if key in english and isinstance(text, str) and text.strip()
                and all(mark in text
                        for mark in re.findall(r"\{\w+\}", english[key]))
            })
        except Exception:
            continue  # the backup translator fills this group
    return result


def google_translate(code, missing):
    """Backup: deep-translator. Keeps whatever succeeds."""
    def attempt(item):
        try:
            text = translate_one(item[1], code)
        except Exception:
            return item[0], None
        return item[0], text

    # Test one string first, so a blocked service does not cost many requests
    first = attempt(missing[0])
    if first[1] is None:
        return {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = [first, *pool.map(attempt, missing[1:])]
    return {key: text for key, text in results if text}


def load_translations():
    """Fill in whatever the chosen language does not already have."""
    lang = st.session_state.get("lang_display", "English")
    st.session_state.auto_ui = {}
    if lang == "English":
        return
    done = translation_store().setdefault(lang, {})
    st.session_state.auto_ui = done
    missing = [(key, text) for key, text in UI["English"].items()
               if key not in UI.get(lang, {}) and key not in done
               and not key.startswith("crisis_")]
    missing += [(key, text) for key, text in UI["English"].items()
                if key.startswith("crisis_") and key not in done]
    failed = translation_store().setdefault("_failed", {})
    if missing and time.time() - failed.get(lang, 0) < 60:  # don't hammer
        st.warning(UI.get(lang, {}).get("tr_warn") or UI["English"]["tr_warn"])
        return
    if not missing:
        return

    with st.spinner(UI.get(lang, {}).get("tr_busy", "Translating...")):
        language = LANGUAGES[lang]
        done.update(gemini_translate(language, missing))
        rest = [item for item in missing if item[0] not in done]
        if rest:
            done.update(google_translate(GOOGLE_CODES[language.lower()], rest))

    # Warn only if something people can actually see is still in English
    if any(key not in done and not key.startswith(("crisis_", "w_"))
           for key, _ in missing):
        failed[lang] = time.time()
        st.warning(UI.get(lang, {}).get("tr_warn") or UI["English"]["tr_warn"])


# ============================================================
# 3. HELPERS: language, safety, history, text, media
# ============================================================
def t(key, **kwargs):
    """Translate a UI string (falls back to English if missing)."""
    lang = st.session_state.get("lang_display", "English")
    text = (UI.get(lang, {}).get(key)
            or st.session_state.get("auto_ui", {}).get(key)
            or UI["English"].get(key, key))
    return text.format(**kwargs) if kwargs else text


def ai_language():
    return LANGUAGES[st.session_state.get("lang_display", "English")]


def lang_note():
    """Tells Gemini which language to write in."""
    return (f"Write every text value / reply in {ai_language()}. "
            "Keep JSON keys exactly as given (in English).")


def is_crisis(text):
    low = (text or "").lower()
    # also check the phrases auto-translated into the chosen language
    extra = [t(f"crisis_{i}").lower() for i in range(CRISIS_ENGLISH)]
    return any(word in low for word in KAI_CRISIS_WORDS + extra)


def show_crisis_if_needed(text):
    if is_crisis(text):
        st.error(t("kai_alert"))


# ---------------- Presidio privacy shield ----------------
def pii_label(entity):
    """Readable (translated) name for a Presidio entity type."""
    return t(ENTITY_UI_KEY.get(entity, "pii_id"))


def pii_labels(matches):
    """Unique readable names for a list of Presidio matches."""
    seen = []
    for match in matches:
        label = pii_label(match.entity_type)
        if label not in seen:
            seen.append(label)
    return seen


def redact_for_ai(text):
    """Hide personal details before text goes to Gemini or the history."""
    if not text or not st.session_state.get("redact_ai", True):
        return text
    matches = find_pii(text, list(DNA_WORDS))
    return mask_text(text, matches, pii_label) if matches else text


def load_history_file():
    try:
        if HISTORY_PATH.exists():
            data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return [e for e in data
                        if e.get("feature") in FEATURE_KEYS][-MAX_HISTORY:]
    except Exception:
        pass
    return []


def save_history_file():
    if not st.session_state.get("persist_history"):
        return
    try:
        HISTORY_PATH.write_text(
            json.dumps(st.session_state.history, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def init_history():
    persist = st.session_state.get("persist_history", False)
    if "history" not in st.session_state:
        st.session_state.history = []
    if persist and not st.session_state.get("history_loaded_from_file"):
        old = load_history_file()
        st.session_state.history = (old + st.session_state.history)[-MAX_HISTORY:]
        st.session_state.history_loaded_from_file = True


def local_now():
    """Current time where the visitor is (the server itself runs on UTC)."""
    try:
        zone = ZoneInfo(st.context.timezone or "Asia/Kolkata")
    except Exception:
        zone = timezone(timedelta(hours=5, minutes=30))  # India time
    return datetime.now(zone)


def log_history(feature, user_input, output):
    """Store a text-only record of what the user did."""
    st.session_state.history.append({
        "time": local_now().strftime("%Y-%m-%d %H:%M"),
        "feature": feature,
        "language": st.session_state.get("lang_display", "English"),
        "input": (user_input or "")[:400],
        "output": (output or "")[:800],
    })
    st.session_state.history = st.session_state.history[-MAX_HISTORY:]
    save_history_file()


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


AUDIO_MIME = {
    "wav": "audio/wav",
    "mp3": "audio/mp3",
    "ogg": "audio/ogg",
    "flac": "audio/flac",
    "aac": "audio/aac",
    "m4a": "audio/mp4",
    "webm": "audio/webm",
}


@st.cache_data(show_spinner=False)
def _load_image_from_bytes(raw_bytes: bytes):
    try:
        img = Image.open(io.BytesIO(raw_bytes))
        img.thumbnail((1280, 1280))
        return img.convert("RGB")
    except Exception:
        return None


def load_image(uploaded):
    """Open an uploaded picture, shrink it, and return a cached PIL image."""
    if uploaded is None:
        return None
    return _load_image_from_bytes(uploaded.getvalue())


def describe_input(text, image):
    """Short text-only summary for the history log."""
    summary = text or ""
    if image is not None:
        summary += " " + t("tag_image")
    return summary.strip()


# ============================================================
# 4. GEMINI
# ============================================================
@st.cache_resource
def _cached_gemini_client(key: str):
    return genai.Client(
        api_key=key,
        http_options=types.HttpOptions(api_version="v1beta"),
    )


def get_client():
    """Return a cached v1beta Gemini client when an API key is configured."""
    if not API_KEY:
        return None
    return _cached_gemini_client(API_KEY)


def _image_to_part(image):
    """Convert a PIL image into a Gemini inline bytes Part."""
    if image is None:
        return None
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="JPEG", quality=88)
    return types.Part.from_bytes(data=buffer.getvalue(), mime_type="image/jpeg")


def plain_text(reply):
    """Remove code fences / JSON wrapping the AI sometimes adds to a reply."""
    text = (reply or "").strip()
    if "{" in text and (text.startswith(("{", "```")) or "```json" in text):
        start, end = text.find("{"), text.rfind("}")
        body = text[start:end + 1]
        try:
            data = json.loads(body, strict=False)
            values = [v for v in data.values() if isinstance(v, str)]
            if values:
                return "\n\n".join(values).strip()
        except (ValueError, AttributeError):
            found = re.search(r':\s*"((?:\\.|[^"\\])*)"', text)
            if found:
                return found.group(1).strip()
    return re.sub(r"^```\w*\s*|\s*```$", "", text).strip()


def ask_ai(prompt, as_json=False, image=None):
    """Send a prompt and optional picture to Gemini. Returns text or None."""
    client = get_client()
    if client is None:
        return None
    try:
        contents = []
        image_part = _image_to_part(image)
        if image_part is not None:
            contents.append(image_part)
        contents.append(prompt)

        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT + " " + lang_note(),
            temperature=0.7,
            response_mime_type="application/json" if as_json else "text/plain",
        )
        with st.spinner(t("thinking")):
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=contents,
                config=config,
            )
        if as_json:
            return (response.text or "").strip()
        return plain_text(response.text)
    except Exception as error:
        st.warning(t("ai_unavailable", err=type(error).__name__))
        return None


def ask_ai_json(prompt, image=None):
    """Ask Gemini for JSON and parse the returned object."""
    response_text = ask_ai(prompt, as_json=True, image=image)
    if response_text is None:
        return None
    try:
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", response_text.strip())
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def ask_kai(history, image=None, audio_bytes=None, audio_mime=None):
    """Send Kai's multi-turn conversation and optional image/audio to Gemini."""
    client = get_client()
    if client is None:
        return None
    try:
        gemini_contents = []
        for index, item in enumerate(history):
            role = "model" if item.get("role") == "assistant" else "user"
            parts = [types.Part.from_text(text=item.get("content", ""))]
            # Attach media only to the newest user turn.
            if index == len(history) - 1 and role == "user":
                image_part = _image_to_part(image)
                if image_part is not None:
                    parts.append(image_part)
                if audio_bytes:
                    parts.append(types.Part.from_bytes(
                        data=audio_bytes,
                        mime_type=audio_mime or "audio/wav",
                    ))
                    parts.append(types.Part.from_text(
                        text="Understand the attached audio directly. Detect the language being spoken. "
                             "Reply in that same language. Do not require an English transcript."
                    ))
            gemini_contents.append(types.Content(role=role, parts=parts))

        language_rule = (
            "Automatically identify the language of the latest user message. "
            "Reply in exactly that same language, including when it is Hindi, Kannada, "
            "Tamil, Telugu, Bengali, Marathi, Spanish, French, German, Portuguese, "
            "English, or a mixture. If the message is mixed-language, naturally mirror "
            "the user's mix. Do not force the app's selected interface language. "
            "If the latest message is an image or audio, infer the language from any "
            "text or speech in it when possible."
        )
        config = types.GenerateContentConfig(
            system_instruction=KAI_PROMPT + " " + language_rule,
            temperature=0.8,
        )
        with st.spinner(t("kai_typing")):
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=gemini_contents,
                config=config,
            )
        return plain_text(response.text)
    except Exception as error:
        st.warning(t("kai_problem", err=type(error).__name__))
        return None


def transcribe(audio_bytes, mime):
    """Transcribe a voice note with Gemini. Cached per recording."""
    client = get_client()
    if client is None:
        return ""
    cache = st.session_state.setdefault("transcripts", {})
    digest = hashlib.md5(audio_bytes).hexdigest()
    if digest in cache:
        return cache[digest]
    try:
        with st.spinner(t("transcribing")):
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=[
                    types.Part.from_bytes(data=audio_bytes, mime_type=mime),
                    "Transcribe this voice note accurately. Return only the spoken words with no extra commentary.",
                ],
            )
        transcript = (response.text or "").strip()
    except Exception:
        st.warning(t("audio_fail"))
        transcript = ""
    cache[digest] = transcript
    return transcript


# ============================================================
# 5. KAI VOICE (browser speech, no audio files)
# ============================================================
_SCRIPT_LANGS = [
    (r"[\u0900-\u097F]", "hi-IN"),   # Devanagari (Hindi / Marathi)
    (r"[\u0C80-\u0CFF]", "kn-IN"),   # Kannada
    (r"[\u0B80-\u0BFF]", "ta-IN"),   # Tamil
    (r"[\u0C00-\u0C7F]", "te-IN"),   # Telugu
    (r"[\u0980-\u09FF]", "bn-IN"),   # Bengali
]

_LATIN_LANG_BY_UI = {
    "Spanish": "es-ES",
    "French": "fr-FR",
    "German": "de-DE",
    "Portuguese": "pt-BR",
}


def _clean_for_speech(text):
    """Remove emojis and markdown symbols so the voice sounds natural."""
    text = re.sub(r"[\U00010000-\U0010FFFF\u2600-\u27BF\uFE0F\u200d]", "", text or "")
    text = re.sub(r"[*_`#>~]+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:3800]


def _guess_speech_lang(text):
    for pattern, code in _SCRIPT_LANGS:
        if re.search(pattern, text):
            if code == "hi-IN" and ai_language() == "Marathi":
                return "mr-IN"
            return code
    if ai_language() in _LATIN_LANG_BY_UI and re.search(r"[A-Za-z]", text):
        # Latin-script text: use the selected language only if the text
        # looks like it (accented letters), otherwise default to English.
        if re.search(r"[áéíóúñüàâçèêëîïôùûäöß¿¡ãõ]", text.lower()):
            return _LATIN_LANG_BY_UI[ai_language()]
    if ai_language() not in ("English", "Hindi", "Kannada", "Tamil", "Telugu",
                             "Bengali", "Marathi", *_LATIN_LANG_BY_UI):
        return GOOGLE_CODES[ai_language().lower()]
    return "en-US"


def speak_in_browser(text):
    """Speak `text` using the browser's own voice. Empty text = stop talking."""
    clean = _clean_for_speech(text)
    payload = json.dumps({
        "text": clean,
        "lang": _guess_speech_lang(clean) if clean else "en-US",
        "run": time.time(),
    })
    components.html(
        """
<script>
(function () {
  const d = __PAYLOAD__;
  let w = window;
  try { if (window.parent && window.parent.speechSynthesis) { w = window.parent; } } catch (e) {}
  const synth = w.speechSynthesis;
  if (!synth) { return; }
  synth.cancel();
  if (!d.text) { return; }
  let started = false;
  function go() {
    if (started) { return; }
    started = true;
    const u = new w.SpeechSynthesisUtterance(d.text);
    u.lang = d.lang;
    const base = d.lang.split('-')[0].toLowerCase();
    const voices = synth.getVoices();
    const v = voices.find(x => x.lang === d.lang) ||
              voices.find(x => x.lang.toLowerCase().startsWith(base));
    if (v) { u.voice = v; }
    u.rate = 1.0;
    u.pitch = 1.0;
    synth.speak(u);
  }
  if (synth.getVoices().length === 0) {
    synth.onvoiceschanged = function () { synth.onvoiceschanged = null; go(); };
    setTimeout(go, 700);
  } else {
    go();
  }
})();
</script>
""".replace("__PAYLOAD__", payload),
        height=0,
    )


# ============================================================
# 6. CHROME EXTENSION
# ============================================================
def build_kai_extension_zip():
    manifest = {
        "manifest_version": 3,
        "name": "Kai Anywhere - AFTERTHINK AI",
        "version": "1.2.0",
        "description": "Open Kai from supported webpages with an optional Website Access Mode toggle.",
        "permissions": ["storage", "tabs"],
        "host_permissions": ["<all_urls>"],
        "background": {
            "service_worker": "background.js"
        },
        "content_scripts": [{
            "matches": ["<all_urls>"],
            "js": ["content.js"],
            "run_at": "document_idle"
        }]
    }

    background_js = r'''chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message && message.type === 'OPEN_KAI_TAB' && typeof message.url === 'string') {
    chrome.tabs.create({ url: message.url, active: true }, (tab) => {
      if (chrome.runtime.lastError || !tab) {
        sendResponse({ ok: false, error: chrome.runtime.lastError?.message || 'Could not open tab' });
      } else {
        sendResponse({ ok: true, tabId: tab.id });
      }
    });
    return true;
  }
});'''

    content_js = r'''(() => {
  if (window.__afterthinkKaiInstalled) return;
  window.__afterthinkKaiInstalled = true;

  const getPrefs = () => new Promise(resolve => {
    chrome.storage.local.get(['kaiAppUrl', 'kaiWebsiteAccessMode'], data => {
      resolve({
        appUrl: data.kaiAppUrl || '',
        websiteAccessMode: Boolean(data.kaiWebsiteAccessMode)
      });
    });
  });

  const setPrefs = (patch) => new Promise(resolve => {
    chrome.storage.local.set(patch, () => resolve());
  });

  const dock = document.createElement('div');
  dock.setAttribute('data-afterthink-kai-dock', 'true');
  Object.assign(dock.style, {
    position: 'fixed', right: '22px', bottom: '22px', zIndex: '2147483647',
    display: 'flex', alignItems: 'center', gap: '8px',
    padding: '6px 10px', borderRadius: '999px',
    background: 'rgba(15, 10, 35, 0.92)',
    border: '1px solid rgba(255, 255, 255, 0.24)',
    boxShadow: '0 6px 24px rgba(0, 0, 0, 0.4)',
    font: '600 13px system-ui, -apple-system, sans-serif', color: '#fff'
  });

  const modeBtn = document.createElement('button');
  modeBtn.type = 'button';
  Object.assign(modeBtn.style, {
    border: '1px solid rgba(255, 255, 255, 0.25)',
    borderRadius: '999px', padding: '7px 12px',
    cursor: 'pointer', font: '600 12px system-ui, -apple-system, sans-serif',
    color: '#fff', transition: 'background 0.15s ease, opacity 0.15s ease'
  });

  const askBtn = document.createElement('button');
  askBtn.type = 'button';
  askBtn.textContent = '💜 Ask Kai';
  askBtn.setAttribute('aria-label', 'Ask Kai');
  Object.assign(askBtn.style, {
    border: '0', borderRadius: '999px', padding: '10px 16px',
    background: 'linear-gradient(120deg,#6d28d9,#ec4899)', color: '#fff',
    font: '600 14px system-ui, -apple-system, sans-serif', cursor: 'pointer',
    boxShadow: '0 4px 16px rgba(0, 0, 0, 0.3)'
  });

  let websiteAccessMode = false;

  const renderModeBtn = () => {
    if (websiteAccessMode) {
      modeBtn.textContent = '🌐 Site Access: ON';
      modeBtn.title = 'Website Access Mode is ON: Kai can read selected/page text and URL when you click Ask Kai. Click to turn OFF.';
      modeBtn.style.background = 'rgba(16, 185, 129, 0.28)';
      modeBtn.style.borderColor = 'rgba(52, 211, 153, 0.7)';
    } else {
      modeBtn.textContent = '🔒 Site Access: OFF';
      modeBtn.title = 'Website Access Mode is OFF: Kai will NOT access website text or URLs. Click to enable when you want.';
      modeBtn.style.background = 'rgba(255, 255, 255, 0.10)';
      modeBtn.style.borderColor = 'rgba(255, 255, 255, 0.22)';
    }
  };

  getPrefs().then(({ websiteAccessMode: savedMode }) => {
    websiteAccessMode = savedMode;
    renderModeBtn();
  });

  modeBtn.addEventListener('click', async (e) => {
    e.stopPropagation();
    websiteAccessMode = !websiteAccessMode;
    await setPrefs({ kaiWebsiteAccessMode: websiteAccessMode });
    renderModeBtn();
  });

  const buildTargetUrl = (rawUrl, canAccessSite, selected) => {
    const target = new URL(rawUrl.trim());
    if (canAccessSite) {
      if (selected) {
        target.searchParams.set(
          'kai_prompt',
          'Help me understand this selected website text safely: ' + selected.slice(0, 5000)
        );
      } else {
        const pageSnippet = (document.body?.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 3500);
        target.searchParams.set(
          'kai_prompt',
          'Help me understand this webpage safely: ' + document.title + ' (' + location.href + ')' +
          (pageSnippet ? ' — Excerpt: ' + pageSnippet : '')
        );
      }
    } else {
      target.searchParams.set(
        'kai_prompt',
        'Hi Kai! Website Access Mode is currently OFF, so I am chatting without sharing this webpage.'
      );
    }
    return target.toString();
  };

  askBtn.addEventListener('click', async () => {
    const prefs = await getPrefs();
    const canAccessSite = Boolean(prefs.websiteAccessMode);
    const selected = canAccessSite ? (window.getSelection()?.toString() || '').trim() : '';

    let appUrl = (prefs.appUrl || '').trim();
    if (!appUrl) {
      const entered = prompt('Paste your deployed AFTERTHINK AI app URL (https://...):', '');
      if (!entered) return;
      appUrl = entered.trim();
      if (!/^https?:\/\//i.test(appUrl)) {
        alert('Please enter a full URL beginning with https:// or http://');
        return;
      }
      await setPrefs({ kaiAppUrl: appUrl });
    }

    let finalUrl = '';
    try {
      finalUrl = buildTargetUrl(appUrl, canAccessSite, selected);
    } catch (e) {
      alert('The saved app URL is not valid. Updating URL...');
      const resetUrl = prompt('Paste your valid deployed AFTERTHINK AI app URL (https://...):', appUrl);
      if (!resetUrl || !/^https?:\/\//i.test(resetUrl.trim())) return;
      appUrl = resetUrl.trim();
      await setPrefs({ kaiAppUrl: appUrl });
      try {
        finalUrl = buildTargetUrl(appUrl, canAccessSite, selected);
      } catch (e2) {
        alert('Could not open URL.');
        return;
      }
    }

    try {
      chrome.runtime.sendMessage({ type: 'OPEN_KAI_TAB', url: finalUrl }, (res) => {
        if (chrome.runtime.lastError || !res || !res.ok) {
          const link = document.createElement('a');
          link.href = finalUrl;
          link.target = '_blank';
          link.rel = 'noopener noreferrer';
          document.body.appendChild(link);
          link.click();
          link.remove();
        }
      });
    } catch (e) {
      window.open(finalUrl, '_blank', 'noopener,noreferrer');
    }
  });

  dock.appendChild(modeBtn);
  dock.appendChild(askBtn);
  document.documentElement.appendChild(dock);
})();'''

    readme = """KAI ANYWHERE - INSTALLATION & WEBSITE ACCESS MODE

1. Extract this ZIP to a folder.
2. Open chrome://extensions in Google Chrome.
3. Turn on Developer mode.
4. Choose Load unpacked and select the extracted folder.
5. Open a normal webpage. A floating bar appears with:
   - 🔒 Site Access: OFF / 🌐 Site Access: ON (toggle Website Access Mode whenever you want)
   - 💜 Ask Kai (opens your deployed AFTERTHINK AI app in a new tab)
6. When Website Access Mode is OFF, no webpage text, selection, or URL is sent to Kai.
7. When Website Access Mode is ON, clicking Ask Kai sends your selected text (or page title, URL, and page excerpt if nothing is selected) to your deployed AFTERTHINK AI app.

The extension opens your own deployed AFTERTHINK AI app in a new tab; it does not contain your Gemini API key. The app must be deployed and reachable. Browser-internal pages (chrome://), Chrome Web Store pages, and some protected pages do not allow extensions to inject controls.
"""

    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, indent=2))
        archive.writestr("background.js", background_js)
        archive.writestr("content.js", content_js)
        archive.writestr("README.txt", readme)
    return output.getvalue()


# ============================================================
# 7. STYLING
# ============================================================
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

def apply_style(theme, visual_filter, blur_cards):
    c1, c2, c3 = THEMES[theme]
    card_blur = "blur(10px)" if blur_cards else "none"
    css = """
<style>
:root { color-scheme: dark; }
html, body, .stApp { color-scheme: dark; }
header[data-testid="stHeader"] { background: transparent !important; }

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

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(0,0,0,0.80), __C2__AA, rgba(0,0,0,0.80));
    backdrop-filter: blur(8px);
    border-right: 1px solid rgba(255,255,255,0.12);
}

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
.hero p { color: #f5f3ff; margin: 8px 0 0 0; font-size: 1.2rem; font-weight: 600; }

/* three main categories */
div[data-baseweb="tab-list"] { gap: 8px; }
button[data-baseweb="tab"] {
    flex: 1;
    min-height: 3.2rem;
    border-radius: 14px;
    background: rgba(10, 10, 30, 0.55);
    border: 1px solid rgba(255,255,255,0.22);
}
button[data-baseweb="tab"] p { font-size: 1.05rem; font-weight: 700; }
button[data-baseweb="tab"][aria-selected="true"] { background: __C2__; }

.stApp h2 {
    background: linear-gradient(90deg, #ffffff, __C3__, #fde68a, #ffffff);
    background-size: 300% 100%;
    animation: textShift 10s linear infinite;
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
}

.stApp, .stApp p, .stApp label, .stMarkdown, .stCaption {
    color: #f8fafc !important;
}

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

div[data-testid="stFileUploader"] section,
div[data-testid="stAudioInput"] {
    background: rgba(10, 10, 30, 0.50) !important;
    backdrop-filter: __BLUR__;
    border-radius: 14px !important;
    border: 1px dashed rgba(255,255,255,0.30) !important;
}
div[data-testid="stExpander"] {
    background: rgba(10, 10, 30, 0.45);
    backdrop-filter: __BLUR__;
    border-radius: 14px;
    border: 1px solid rgba(255,255,255,0.18);
}

div[data-testid="stAlert"] {
    background: rgba(10, 10, 30, 0.50) !important;
    backdrop-filter: __BLUR__;
    border-radius: 14px;
    border: 1px solid rgba(255,255,255,0.22);
    box-shadow: 0 4px 18px rgba(0,0,0,0.35);
}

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

.stProgress > div > div > div > div,
div[data-testid="stProgress"] div[role="progressbar"] > div {
    background: linear-gradient(90deg, #34d399, #fbbf24, #f87171) !important;
}

div.stButton > button, div[data-testid="stFormSubmitButton"] > button,
div[data-testid="stDownloadButton"] > button {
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
div.stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover,
div[data-testid="stDownloadButton"] > button:hover {
    transform: translateY(-2px);
    background-position: 100% 0;
    filter: brightness(1.15) saturate(1.2) drop-shadow(0 0 8px rgba(236,72,153,0.8));
    color: white;
}

hr {
    border: 0 !important;
    height: 2px !important;
    background: linear-gradient(90deg, transparent, __C3__, __C2__, transparent) !important;
}

::-webkit-scrollbar { width: 10px; }
::-webkit-scrollbar-track { background: rgba(0,0,0,0.3); }
::-webkit-scrollbar-thumb {
    background: linear-gradient(180deg, __C2__, __C3__);
    border-radius: 10px;
}

/* keep the invisible voice component from taking up space */
iframe[height="0"] { display: none; }
div[data-testid="stElementContainer"]:has(> iframe[height="0"]) { display: none; }

.block-container { padding-top: 3.5rem !important; padding-bottom: 1rem !important;
    padding-left: 1.5rem !important; padding-right: 1.5rem !important; }
.hero { padding: 12px 20px; margin-bottom: 14px; }
.hero h1 { padding: 0; font-size: 2.3rem; }

/* home screen tiles */
div[class*="st-key-tile_"] button {
    width: 100%;
    min-height: max(160px, calc((100vh - 270px) / 2));
    border-radius: 18px !important;
    border: 1px solid rgba(255,255,255,0.35) !important;
    background: linear-gradient(135deg, __C2__, __C1__) !important;
}
.st-key-tile_kai button, .st-key-tile_post button {
    background: linear-gradient(225deg, __C2__, __C1__) !important;
}
div[class*="st-key-tile_"] button p { font-size: 1.05rem; line-height: 2; }
div[class*="st-key-tile_"] button strong { font-size: 2rem; }
@media (max-width: 640px) {
    div[class*="st-key-tile_"] button { min-height: 130px; }
}

/* bottom strip behind the chat bar matches the theme */
div[data-testid="stBottom"] > div { background: __C1__ !important; }
</style>
"""
    for key, value in {"__C1__": c1, "__C2__": c2, "__C3__": c3,
                       "__FILTER__": FILTERS[visual_filter],
                       "__BLUR__": card_blur}.items():
        css = css.replace(key, value)
    st.markdown(css, unsafe_allow_html=True)


# ============================================================
# 8. SIDEBAR
# ============================================================
UI["English"].update({"opt_" + n: n for n in [*THEMES, *FILTERS]})
UI["English"].update({"w_" + w: w for words in DNA_WORDS.values() for w in words})

# Presidio privacy shield texts (auto-translated for other languages)
UI["English"].update({
    "pii_secret": "password or code",
    "pii_id": "ID or bank number",
    "pii_phone": "phone number",
    "pii_email": "email address",
    "pii_name": "name",
    "pii_url": "web link",
    "pii_ip": "IP address",
    "pii_school": "school name",
    "pii_location": "place",
    "safer_local": "Hidden-details version: ",
    "pii_missing": "Presidio is not installed, so only basic keyword checks are used.",
    "redact_ai": "🛡️ Hide personal details before the AI sees them",
    "redact_ai_help": "Phone numbers, emails, names, codes and school names are replaced with labels before text goes to Gemini.",
})


# Ready-made translations: these need no internet at all
UI["ಕನ್ನಡ"].update({
    'ext_caption': 'ಇತರ ವೆಬ್\u200cಸೈಟ್\u200cಗಳಲ್ಲಿ ಕೈ ಬಳಸಲು ಕ್ರೋಮ್ ಸಂಗಾತಿಯನ್ನು ಸ್ಥಾಪಿಸಿ.',
    'ext_button': '⬇️ ಕೈ ಕ್ರೋಮ್ ಎಕ್ಸ್\u200cಟೆನ್ಶನ್ ಪಡೆಯಿರಿ',
    'ext_help': 'ಡೌನ್\u200cಲೋಡ್ ಮಾಡಿದ ನಂತರ, ಕ್ರೋಮ್\u200cನಲ್ಲಿ ಲೋಡ್ ಮಾಡಲು ಜೊತೆಗಿರುವ README ಅನುಸರಿಸಿ.',
    'kai_add_image': '🖼️ ಕೈಗೆ ಚಿತ್ರ ಸೇರಿಸಿ (ಐಚ್ಛಿಕ)',
    'kai_record': '🎙️ ಕೈಗಾಗಿ ಧ್ವನಿ ರೆಕಾರ್ಡ್ ಮಾಡಿ (ಐಚ್ಛಿಕ)',
    'kai_upload': 'ಅಥವಾ ಆಡಿಯೋ ಫೈಲ್ ಅಪ್\u200cಲೋಡ್ ಮಾಡಿ / ಎಳೆದು ಬಿಡಿ',
    'kai_image_caption': 'ಕೈಗೆ ಸೇರಿಸಿದ ಚಿತ್ರ',
    'auto_speak': '🔊 ಕೈ ಉತ್ತರಗಳನ್ನು ತಾನಾಗಿಯೇ ಓದಲಿ',
    'auto_speak_help': 'ಕೈ ಪ್ರತಿ ಹೊಸ ಉತ್ತರವನ್ನು ನಿಮ್ಮ ಬ್ರೌಸರ್ ಧ್ವನಿಯಲ್ಲಿ ಓದುತ್ತದೆ. ಏನನ್ನೂ ರೆಕಾರ್ಡ್ ಅಥವಾ ಉಳಿಸಲಾಗುವುದಿಲ್ಲ.',
    'kai_speak': '🔊 ಕೈ, ಮಾತನಾಡು',
    'kai_stop': '⏹️ ಕೈ ಧ್ವನಿ ನಿಲ್ಲಿಸಿ',
    'motto': 'ಸುರಕ್ಷಿತವಾಗಿ ಯೋಚಿಸಿ. ಸುರಕ್ಷಿತವಾಗಿ ಬ್ರೌಸ್ ಮಾಡಿ. ಸುರಕ್ಷಿತವಾಗಿರಿ.',
    'btn_home': '⬅️ ಮುಖಪುಟ',
    'name_emoti': 'ಭಾವನಾ ಮಾರ್ಗದರ್ಶಿ',
    'name_kai': 'ಕೈ ಜೊತೆ ಮಾತು',
    'name_post': 'ಪೋಸ್ಟ್ ಮಾಡುವ ಮುನ್ನ',
    'name_history': 'ನನ್ನ ಇತಿಹಾಸ',
    'name_dna': 'ಡಿಜಿಟಲ್ ಡಿಎನ್ಎ',
    'tile_emoti': 'ಹ್ಯೂಮನ್ ಬ್ರಿಡ್ಜ್, ಲೈಫ್\u200cಕಾಸ್ಟ್ AI, ಎಮೋಷನ್ ರಾಡಾರ್',
    'tile_kai': 'ನಿಮ್ಮ AI ಗೆಳೆಯ ಕೈ ಜೊತೆ ಮಾತನಾಡಿ',
    'tile_post': 'ಡಿಜಿಟಲ್ ಡಿಎನ್ಎ',
    'tile_history': 'ನೀವು ಮೊದಲು ಪರಿಶೀಲಿಸಿದ್ದನ್ನು ನೋಡಿ',
    'tr_busy': 'ಅನುವಾದಿಸಲಾಗುತ್ತಿದೆ...',
    'tr_warn': 'ಅನುವಾದ ಈಗ ಲಭ್ಯವಿಲ್ಲ, ಆದ್ದರಿಂದ ಕೆಲವು ಪಠ್ಯ ಇಂಗ್ಲಿಷ್\u200cನಲ್ಲಿದೆ.',
    'opt_Aurora': 'ಅರೋರಾ',
    'opt_Sunset': 'ಸೂರ್ಯಾಸ್ತ',
    'opt_Ocean': 'ಸಾಗರ',
    'opt_Midnight': 'ಮಧ್ಯರಾತ್ರಿ',
    'opt_Cyberpunk': 'ಸೈಬರ್\u200cಪಂಕ್',
    'opt_Emerald': 'ಪಚ್ಚೆ',
    'opt_Galaxy': 'ನಕ್ಷತ್ರಪುಂಜ',
    'opt_Fire': 'ಅಗ್ನಿ',
    'opt_Candy Night': 'ಕ್ಯಾಂಡಿ ರಾತ್ರಿ',
    'opt_None': 'ಯಾವುದೂ ಇಲ್ಲ',
    'opt_Soft glow': 'ಮೃದು ಹೊಳಪು',
    'opt_Dreamy (hue shift)': 'ಕನಸಿನಂತೆ (ಬಣ್ಣ ಬದಲಾವಣೆ)',
    'opt_Calm (muted)': 'ಶಾಂತ (ಮಂದ)',
    'opt_Vivid': 'ಗಾಢ',
    'w_password': 'ಪಾಸ್\u200cವರ್ಡ್',
    'w_otp': 'ಒಟಿಪಿ',
    'w_pin': 'ಪಿನ್',
    'w_phone number': 'ಫೋನ್ ನಂಬರ್',
    'w_address': 'ವಿಳಾಸ',
    'w_email': 'ಇಮೇಲ್',
    'w_school': 'ಶಾಲೆ',
    'w_location': 'ಸ್ಥಳ',
    'w_college': 'ಕಾಲೇಜು',
})
UI["हिन्दी"].update({
    'ext_caption': 'दूसरी वेबसाइटों पर काई का उपयोग करने के लिए क्रोम साथी इंस्टॉल करें।',
    'ext_button': '⬇️ काई क्रोम एक्सटेंशन पाएँ',
    'ext_help': 'डाउनलोड के बाद, क्रोम में लोड करने के लिए साथ दी गई README का पालन करें।',
    'kai_add_image': '🖼️ काई के लिए चित्र जोड़ें (वैकल्पिक)',
    'kai_record': '🎙️ काई के लिए आवाज़ रिकॉर्ड करें (वैकल्पिक)',
    'kai_upload': 'या ऑडियो फ़ाइल अपलोड करें / खींचकर छोड़ें',
    'kai_image_caption': 'काई से जुड़ा चित्र',
    'auto_speak': '🔊 काई जवाब अपने-आप बोले',
    'auto_speak_help': 'काई हर नया जवाब आपके ब्राउज़र की आवाज़ में पढ़ता है। कुछ भी रिकॉर्ड या सेव नहीं होता।',
    'kai_speak': '🔊 काई, बोलो',
    'kai_stop': '⏹️ काई की आवाज़ रोकें',
    'motto': 'सुरक्षित सोचें। सुरक्षित सर्फ़ करें। सुरक्षित रहें।',
    'btn_home': '⬅️ होम',
    'name_emoti': 'भावना मार्गदर्शक',
    'name_kai': 'काई से बातचीत',
    'name_post': 'पोस्ट करने से पहले',
    'name_history': 'मेरा इतिहास',
    'name_dna': 'डिजिटल डीएनए',
    'tile_emoti': 'ह्यूमन ब्रिज, लाइफ़कास्ट AI, इमोशन रडार',
    'tile_kai': 'अपने AI दोस्त काई से बात करें',
    'tile_post': 'डिजिटल डीएनए',
    'tile_history': 'देखें आपने पहले क्या जाँचा था',
    'tr_busy': 'अनुवाद हो रहा है...',
    'tr_warn': 'अनुवाद अभी उपलब्ध नहीं है, इसलिए कुछ पाठ अंग्रेज़ी में है।',
    'opt_Aurora': 'ऑरोरा',
    'opt_Sunset': 'सूर्यास्त',
    'opt_Ocean': 'महासागर',
    'opt_Midnight': 'आधी रात',
    'opt_Cyberpunk': 'साइबरपंक',
    'opt_Emerald': 'पन्ना',
    'opt_Galaxy': 'आकाशगंगा',
    'opt_Fire': 'अग्नि',
    'opt_Candy Night': 'कैंडी रात',
    'opt_None': 'कोई नहीं',
    'opt_Soft glow': 'हल्की चमक',
    'opt_Dreamy (hue shift)': 'स्वप्निल (रंग बदलाव)',
    'opt_Calm (muted)': 'शांत (हल्का)',
    'opt_Vivid': 'चटकीला',
    'w_password': 'पासवर्ड',
    'w_otp': 'ओटीपी',
    'w_pin': 'पिन',
    'w_phone number': 'फ़ोन नंबर',
    'w_address': 'पता',
    'w_email': 'ईमेल',
    'w_school': 'स्कूल',
    'w_location': 'स्थान',
    'w_college': 'कॉलेज',
})
UI["Español"].update({
    'ext_caption': 'Instala el complemento de Chrome para usar Kai en otros sitios web.',
    'ext_button': '⬇️ Obtener la extensión Kai para Chrome',
    'ext_help': 'Después de descargarla, sigue el README incluido para cargarla en Chrome.',
    'kai_add_image': '🖼️ Añadir una imagen para Kai (opcional)',
    'kai_record': '🎙️ Grabar audio para Kai (opcional)',
    'kai_upload': 'O sube / arrastra un archivo de audio',
    'kai_image_caption': 'Imagen adjunta para Kai',
    'auto_speak': '🔊 Kai lee las respuestas automáticamente',
    'auto_speak_help': 'Kai lee cada respuesta nueva con la voz de tu navegador. No se graba ni se guarda nada.',
    'kai_speak': '🔊 Kai, habla',
    'kai_stop': '⏹️ Detener la voz de Kai',
    'motto': 'Piensa seguro. Navega seguro. Mantente seguro.',
    'btn_home': '⬅️ Inicio',
    'name_emoti': 'Guía Emocional',
    'name_kai': 'Chatea con Kai',
    'name_post': 'Antes de publicar',
    'name_history': 'Mi historial',
    'name_dna': 'ADN digital',
    'tile_emoti': 'Puente Humano, LIFECAST AI, Radar de Emociones',
    'tile_kai': 'Habla con Kai, tu compañero de IA',
    'tile_post': 'ADN digital',
    'tile_history': 'Mira lo que revisaste antes',
    'tr_busy': 'Traduciendo...',
    'tr_warn': 'La traducción no está disponible ahora, así que parte del texto está en inglés.',
    'opt_Aurora': 'Aurora boreal',
    'opt_Sunset': 'Atardecer',
    'opt_Ocean': 'Océano',
    'opt_Midnight': 'Medianoche',
    'opt_Cyberpunk': 'Ciberpunk',
    'opt_Emerald': 'Esmeralda',
    'opt_Galaxy': 'Galaxia',
    'opt_Fire': 'Fuego',
    'opt_Candy Night': 'Noche de caramelo',
    'opt_None': 'Ninguno',
    'opt_Soft glow': 'Brillo suave',
    'opt_Dreamy (hue shift)': 'De ensueño (cambio de tono)',
    'opt_Calm (muted)': 'Calma (atenuado)',
    'opt_Vivid': 'Vívido',
    'w_password': 'contraseña',
    'w_otp': 'código OTP',
    'w_pin': 'PIN',
    'w_phone number': 'número de teléfono',
    'w_address': 'dirección',
    'w_email': 'correo electrónico',
    'w_school': 'escuela',
    'w_location': 'ubicación',
    'w_college': 'universidad',
})
UI["Français"].update({
    'ext_caption': "Installez le compagnon Chrome pour utiliser Kai sur d'autres sites web.",
    'ext_button': "⬇️ Obtenir l'extension Kai pour Chrome",
    'ext_help': 'Après le téléchargement, suivez le fichier README inclus pour la charger dans Chrome.',
    'kai_add_image': '🖼️ Ajouter une image pour Kai (facultatif)',
    'kai_record': '🎙️ Enregistrer un audio pour Kai (facultatif)',
    'kai_upload': 'Ou importez / glissez-déposez un fichier audio',
    'kai_image_caption': 'Image jointe pour Kai',
    'auto_speak': '🔊 Kai lit les réponses automatiquement',
    'auto_speak_help': "Kai lit chaque nouvelle réponse avec la voix de votre navigateur. Rien n'est enregistré ni sauvegardé.",
    'kai_speak': '🔊 Kai, parle',
    'kai_stop': '⏹️ Arrêter la voix de Kai',
    'motto': 'Pensez prudemment. Naviguez prudemment. Restez en sécurité.',
    'btn_home': '⬅️ Accueil',
    'name_emoti': 'Guide des émotions',
    'name_kai': 'Discuter avec Kai',
    'name_post': 'Avant de publier',
    'name_history': 'Mon historique',
    'name_dna': 'ADN numérique',
    'tile_emoti': 'Pont Humain, LIFECAST AI, Radar des émotions',
    'tile_kai': 'Parlez à Kai, votre compagnon IA',
    'tile_post': 'ADN numérique',
    'tile_history': 'Revoyez ce que vous avez vérifié',
    'tr_busy': 'Traduction en cours...',
    'tr_warn': 'La traduction est indisponible pour le moment, une partie du texte reste en anglais.',
    'opt_Aurora': 'Aurore',
    'opt_Sunset': 'Coucher de soleil',
    'opt_Ocean': 'Océan',
    'opt_Midnight': 'Minuit',
    'opt_Cyberpunk': 'Cyberpunk',
    'opt_Emerald': 'Émeraude',
    'opt_Galaxy': 'Galaxie',
    'opt_Fire': 'Feu',
    'opt_Candy Night': 'Nuit bonbon',
    'opt_None': 'Aucun',
    'opt_Soft glow': 'Lueur douce',
    'opt_Dreamy (hue shift)': 'Onirique (teinte décalée)',
    'opt_Calm (muted)': 'Calme (atténué)',
    'opt_Vivid': 'Éclatant',
    'w_password': 'mot de passe',
    'w_otp': 'code OTP',
    'w_pin': 'code PIN',
    'w_phone number': 'numéro de téléphone',
    'w_address': 'adresse',
    'w_email': 'e-mail',
    'w_school': 'école',
    'w_location': 'localisation',
    'w_college': 'université',
})


def render_history():
    st.header(t("history"))
    st.checkbox(t("save_history"), key="persist_history",
                help=t("save_history_help"))
    st.caption(t("hist_privacy"))
    if not st.session_state.history:
        st.info(t("hist_empty"))
        return
    chosen = st.selectbox(
        t("hist_show"), ["all"] + FEATURE_KEYS,
        format_func=lambda k: t("hist_all") if k == "all" else t(k),
        key="hist_filter",
    )
    with st.container(height=420):
        for entry in list(reversed(st.session_state.history))[:50]:
            if chosen not in ("all", entry.get("feature")):
                continue
            with st.expander(f"{entry.get('time', '')}  ·  {t(entry.get('feature', ''))}"):
                st.markdown(f"**{t('hist_you')}:** {entry.get('input', '')}")
                st.markdown(f"**{t('hist_ai')}:** {entry.get('output', '')}")
    st.download_button(
        t("hist_download"),
        data=json.dumps(st.session_state.history, ensure_ascii=False, indent=2),
        file_name="afterthink_history.json",
        mime="application/json",
    )
    if st.button(t("hist_clear")):
        st.session_state.history = []
        save_history_file()
        st.rerun()


def render_sidebar():
    """Draws the sidebar and returns the chosen Digital DNA categories."""
    with st.sidebar:
        extension_box = st.container()
        language_box = st.container()
        colour_box = st.container()
        dna_box = st.container()

    with language_box:  # chosen first so all other text is translated
        st.selectbox(t("lang_label"), list(LANGUAGES), key="lang_display")

    with extension_box:
        st.subheader(t("ext_title"))
        st.caption(t("ext_caption"))
        st.download_button(
            t("ext_button"), data=build_kai_extension_zip(),
            file_name="kai_anywhere_chrome_extension.zip",
            mime="application/zip", help=t("ext_help"),
        )
        st.divider()

    with colour_box:
        st.divider()
        st.subheader(t("colour"))
        theme = st.selectbox(t("gradient_theme"), list(THEMES),
                             format_func=lambda n: t("opt_" + n))
        visual_filter = st.selectbox(t("visual_filter"), list(FILTERS),
                                     format_func=lambda n: t("opt_" + n))
        blur_cards = st.checkbox(t("frosted"), value=True)
    apply_style(theme, visual_filter, blur_cards)

    with dna_box:
        st.divider()
        st.subheader(t("dna_filter"))
        categories = st.multiselect(
            t("look_for"), list(DNA_WORDS), default=list(DNA_WORDS),
            format_func=lambda k: t("cat_" + k),
        )
        for category in categories:
            st.caption(f"**{t('cat_' + category)}:** {', '.join(t('w_' + w) for w in DNA_WORDS[category])}")

        # Presidio: hide personal details before the AI sees them
        st.checkbox(t("redact_ai"), value=True, key="redact_ai",
                    help=t("redact_ai_help"))

    return categories


# ============================================================
# 9. MAIN SCREEN
# ============================================================
def get_audio(recorded, uploaded):
    """Returns (bytes, mime) of the recording or uploaded file, or None."""
    if recorded is not None:
        return recorded.getvalue(), "audio/wav"
    if uploaded is not None:
        data = uploaded.getvalue()
        if len(data) > MAX_AUDIO_MB * 1024 * 1024:
            st.warning(t("audio_big", mb=MAX_AUDIO_MB))
            return None
        ext = uploaded.name.rsplit(".", 1)[-1].lower() if "." in uploaded.name else "wav"
        return data, AUDIO_MIME.get(ext, "audio/wav")
    return None


def build_situation(situation, recorded, uploaded):
    """Typed text + the transcript of any voice note, as one string.

    Personal details are hidden by Presidio (if the sidebar switch is on)
    before the text goes to Gemini or the history.
    """
    text = (situation or "").strip()
    audio = get_audio(recorded, uploaded)
    if audio:
        spoken = transcribe(*audio)
        if spoken:
            st.caption(f"{t('transcript')} {spoken}")
            text = (text + "\n" if text else "") + f"[{t('voice_tag')}] {spoken}"
    return redact_for_ai(text)


def human_bridge(situation, situation_image, recorded, uploaded):
    st.subheader(t("h4"))
    full_situation = build_situation(situation, recorded, uploaded)
    if full_situation == "" and situation_image is None:
        st.warning(t("need_situation"))
    else:
        show_crisis_if_needed(full_situation)
        reply = ask_ai(
            "A young person is in this online situation:\n"
            f"\"{full_situation}\"\n\n"
            "Write ONE short, respectful, calm message they could send in "
            "reply that sets a clear boundary without being rude or "
            f"escalating. {lang_note()} Return only the message text, with no JSON and no code blocks.",
            image=situation_image,
        )

        text_out = reply.strip() if reply else t("reply_fb")
        st.write(t("suggested") + text_out)
        log_history("f_bridge", describe_input(full_situation, situation_image), text_out)


def lifecast(situation, situation_image, recorded, uploaded):
    st.subheader(t("h2"))
    full_situation = build_situation(situation, recorded, uploaded)
    if full_situation == "" and situation_image is None:
        st.warning(t("need_situation"))
    else:
        show_crisis_if_needed(full_situation)
        st.subheader(t("three_paths"))

        result = ask_ai_json(
            "A young person describes this online situation:\n"
            f"\"{full_situation}\"\n\n"
            f"{lang_note()}\n"
            "Predict three possible decision paths and what could realistically "
            "happen next for each. Reply ONLY with JSON using these keys, "
            "where every value is a plain text string (not an object):\n"
            "\"path_a\": pause and think before responding, with the likely "
            "outcome (2 sentences),\n"
            "\"path_b\": set a respectful personal boundary, with the likely "
            "outcome (2 sentences),\n"
            "\"path_c\": ask a trusted adult for support, with the likely "
            "outcome (2 sentences).",
            image=situation_image,
        )

        if result:
            a = f"{t('path_a')}: " + to_text(result.get("path_a"))
            b = f"{t('path_b')}: " + to_text(result.get("path_b"))
            c = f"{t('path_c')}: " + to_text(result.get("path_c"))
        else:
            a = f"{t('path_a')}: " + t("path_a_fb")
            b = f"{t('path_b')}: " + t("path_b_fb")
            c = f"{t('path_c')}: " + t("path_c_fb")

        st.success(a)
        st.info(b)
        st.warning(c)
        st.caption(t("caption_scen"))

        log_history("f_lifecast", describe_input(full_situation, situation_image),
                    " | ".join([a, b, c]))


def emotion_radar(situation, situation_image, recorded, uploaded):
    st.subheader(t("h1"))
    full_situation = build_situation(situation, recorded, uploaded)
    if full_situation == "" and situation_image is None:
        st.warning(t("need_situation"))
    else:
        show_crisis_if_needed(full_situation)
        st.subheader(t("signals"))

        result = ask_ai_json(
            "Analyse this online situation described by a young person:\n"
            f"\"{full_situation}\"\n\n"
            f"{lang_note()}\n"
            "Reply ONLY with JSON using these keys, where every value is "
            "plain text except \"pressure\":\n"
            "\"emotions\": a short sentence naming the emotions the person "
            "may be feeling,\n"
            "\"pressure\": true or false (is someone pressuring, "
            "manipulating, threatening or excluding them?),\n"
            "\"explanation\": 1-2 sentences on what is really going on,\n"
            "\"advice\": 1-2 sentences reminding them of their right to "
            "boundaries and a calm next step.",
            image=situation_image,
        )

        if result:
            lines = []
            if result.get("pressure") is True or \
                    str(result.get("pressure")).lower() == "true":
                st.write(t("pressure"))
                lines.append(t("pressure"))
            for part in (
                "💭 " + to_text(result.get("emotions")),
                to_text(result.get("explanation")),
                to_text(result.get("advice")),
            ):
                st.write(part)
                lines.append(part)
            output = " ".join(lines)
        else:
            message = full_situation.lower()
            if any(word in message for word in
                   ["pressure", "force", "must", "threat",
                    "exclude", "password"]):
                st.write(t("pressure"))
                st.write(t("right_no"))
                output = t("pressure") + " " + t("right_no")
            else:
                st.write(t("think_feel"))
                output = t("think_feel")

        log_history("f_emotion", describe_input(full_situation, situation_image), output)


def render_emotiguide():
    st.header(t("h_situation"))

    situation = st.text_area(
        t("describe"),
        placeholder=t("placeholder"),
        key="situation_text",
    )

    with st.expander(t("attach")):
        st.caption(t("img_privacy"))
        uploaded_image = st.file_uploader(
            t("upload_img"),
            type=["png", "jpg", "jpeg", "webp"],
            key="situation_image",
        )
        situation_image = load_image(uploaded_image)
        if situation_image is not None:
            st.image(situation_image, caption=t("img_caption"), width=320)

        recorded = None
        if hasattr(st, "audio_input"):
            recorded = st.audio_input(t("record_audio"), key="voice_rec")
        else:
            st.caption(t("rec_unavailable"))

        uploaded = st.file_uploader(
            t("upload_audio"),
            type=list(AUDIO_MIME.keys()),
            key="voice_upload",
        )

    # Order: Human Bridge, LIFECAST AI, Emotion Radar
    tools = [("h4", "btn_reply", human_bridge),
             ("h2", "btn_futures", lifecast),
             ("h1", "btn_understand", emotion_radar)]
    chosen = None
    for column, (title, button, action) in zip(st.columns(3), tools):
        column.markdown(f"**{t(title)}**")
        if column.button(t(button), use_container_width=True):
            chosen = action
    if chosen:  # result uses the full page width
        chosen(situation, situation_image, recorded, uploaded)


def render_kai():
    chat = st.session_state.setdefault("kai_chat", [])
    st.session_state.setdefault("kai_alert", False)
    st.session_state.setdefault("kai_auto_speak", True)

    # A prompt passed from the Kai Anywhere extension is placed into the chat bar.
    extension_prompt = st.query_params.get("kai_prompt", "")
    if extension_prompt and not st.session_state.get("kai_extension_prompt_loaded"):
        st.session_state.kai_bar = str(extension_prompt)[:5000]
        st.session_state.kai_extension_prompt_loaded = True

    # Outside any column or container, so Streamlit pins it to the bottom.
    # The + button adds a picture or audio file; the mic records.
    sent = st.chat_input(
        t("kai_input"),
        key="kai_bar",
        accept_file="multiple",
        file_type=KAI_IMAGE_TYPES + KAI_AUDIO_TYPES,
        accept_audio=True,
        max_upload_size=MAX_AUDIO_MB,
    )

    with st.chat_message("assistant", avatar="🤖"):
        st.write(t("kai_greeting"))

    # Suggestions are shown only before the conversation starts
    starter_choice = None
    starters = st.empty()
    if not chat and not sent:
        with starters.container():
            st.info(t("kai_intro"))
            columns = st.columns(2)
            for i in range(4):
                text = t(f"starter_{i}")
                if columns[i % 2].button(text, key=f"kai_starter_{i}",
                                         use_container_width=True):
                    starter_choice = text
    if starter_choice:
        starters.empty()

    speak_now = None  # text to read aloud ("" = stop talking)
    for index, message in enumerate(chat):
        speak_now = show_kai_message(index, message) or speak_now

    # ---------------- a new message ----------------
    text, image, image_bytes, audio = starter_choice or "", None, None, None
    if sent:
        text = (sent.text or "").strip()
        audio = sent.audio
        for file in sent.files:
            extension = file.name.rsplit(".", 1)[-1].lower()
            if extension in KAI_IMAGE_TYPES:
                image, image_bytes = load_image(file), file.getvalue()
            else:
                audio = audio or file

    audio_bytes = audio.getvalue() if audio is not None else None
    audio_mime = getattr(audio, "type", None) or "audio/wav"
    if audio_bytes and len(audio_bytes) > MAX_AUDIO_MB * 1024 * 1024:
        st.warning(t("audio_big", mb=MAX_AUDIO_MB))
        audio_bytes = None

    if text or image is not None or audio_bytes:
        if is_crisis(text):
            st.session_state.kai_alert = True

        tags = [t("tag_image")] if image is not None else []
        tags += [f"[{t('voice_tag')}]"] if audio_bytes else []
        question = {
            "role": "user",
            # What Gemini sees: personal details hidden by Presidio.
            "content": redact_for_ai(text) or (
                "Please look at the attached image and/or "
                "understand the attached audio, then help me."),
            # What the person sees in their own bubble: exactly what they typed.
            "shown": text,
            "image": image_bytes,
            "tags": tags,
        }
        chat.append(question)
        show_kai_message(len(chat) - 1, question)

        if not API_KEY:
            answer = t("kai_need_key")
        else:
            answer = ask_kai(chat, image=image, audio_bytes=audio_bytes,
                             audio_mime=audio_mime) or t("kai_fail")

        reply = {"role": "assistant", "content": answer.strip()}
        chat.append(reply)
        show_kai_message(len(chat) - 1, reply)
        log_history("f_kai", " ".join([redact_for_ai(text), *tags]).strip(),
                    reply["content"])
        if st.session_state.get("kai_auto_speak", True):
            speak_now = reply["content"]

    if st.session_state.kai_alert:
        st.error(t("kai_alert"))

    col_new, col_stop, col_auto = st.columns([1, 1, 2])
    col_new.button(t("new_chat"), on_click=new_kai_chat)
    if col_stop.button(t("kai_stop")):
        speak_now = ""
    col_auto.checkbox(t("auto_speak"), key="kai_auto_speak",
                      help=t("auto_speak_help"))

    if st.session_state.pop("kai_silence", False) and speak_now is None:
        speak_now = ""
    if speak_now is not None:
        speak_in_browser(speak_now)


def show_kai_message(index, message):
    """Draw one bubble. Returns the text if its speak button was pressed."""
    is_user = message["role"] == "user"
    with st.chat_message(message["role"], avatar="🧒" if is_user else "🤖"):
        if message.get("image"):
            st.image(message["image"], width=260)
        shown = message.get("shown", message["content"])
        if shown:
            st.write(shown)
        if message.get("tags"):
            st.caption(" · ".join(message["tags"]))
        if not is_user and st.button(t("kai_speak"), key=f"kai_speak_{index}"):
            return message["content"]
    return None


def new_kai_chat():
    st.session_state.kai_chat = []
    st.session_state.kai_alert = False
    st.session_state.kai_silence = True


KAI_IMAGE_TYPES = ["png", "jpg", "jpeg", "webp"]
KAI_AUDIO_TYPES = ["wav", "mp3", "ogg", "flac", "aac", "m4a", "webm"]


def render_digital_dna(categories):
    st.header("🔐 " + t("name_dna"))

    post = st.text_area(
        t("sample_post"),
        placeholder=t("post_ph"),
        key="dna_post",
    )

    dna_upload = st.file_uploader(
        t("upload_post_img"),
        type=["png", "jpg", "jpeg", "webp"],
        key="dna_image",
    )
    dna_image = load_image(dna_upload)
    if dna_image is not None:
        st.image(dna_image, caption=t("img_caption"), width=320)

    if st.button(t("btn_dna")):
        if post.strip() == "" and dna_image is None:
            st.warning(t("need_post"))
        elif not categories:
            st.warning(t("need_cat"))
        else:
            # 1) simple keyword check
            found = []
            for category in categories:
                for word in DNA_WORDS[category]:
                    local = t("w_" + word)
                    if word in post.lower() or local.lower() in post.lower():
                        found.append(local)

            # 2) Presidio analyzer: phone numbers, emails, names, codes, schools...
            pii = find_pii(post, categories)
            for label in pii_labels(pii):
                if label not in found:
                    found.append(label)
            if not presidio_ready():
                st.caption(t("pii_missing"))

            ai_result = ask_ai_json(
                "Review this sample social media post and/or attached screenshot "
                "for privacy risks (personal info, location clues, school details, "
                "contact info, habits that could help a stranger find or "
                "manipulate the poster). Note that typed text may be empty if "
                "only a screenshot was uploaded:\n"
                f"\"{post}\"\n\n"
                f"{lang_note()}\n"
                "Reply ONLY with JSON using these keys:\n"
                "\"risk_percent\": integer 0-100,\n"
                "\"concerns\": a list of short plain text strings describing each "
                "risk (empty list if none),\n"
                "\"safer_version\": a plain text rewrite of the post that keeps the "
                "meaning but removes the risks.",
                image=dna_image,
            )

            output_parts = []

            if found:
                msg = t("found_info") + ", ".join(found)
                st.warning(msg)
                output_parts.append(msg)

            if ai_result:
                concerns = to_text(ai_result.get("concerns"))
                if concerns:
                    st.warning(t("ai_review") + concerns)
                    output_parts.append(t("ai_review") + concerns)
                elif not found:
                    st.success(t("no_sens_ai"))
                    output_parts.append(t("no_sens_ai"))
                # Risk is at least as high as what Presidio found
                percent = max(to_percent(ai_result.get("risk_percent")),
                              min(len(pii) * 25, 100))
                label = t("risk_level", pct=percent)
                st.progress(percent / 100, text=label)
                output_parts.append(label)
                safer = to_text(ai_result.get("safer_version"))
                if safer:
                    st.info(t("safer") + safer)
                    output_parts.append(t("safer") + safer)
            elif found:
                risk = min(len(found) / 4, 1.0)
                label = t("risk_level", pct=int(risk * 100))
                st.progress(risk, text=label)
                output_parts.append(label)
            else:
                st.success(t("no_sens_kw"))
                output_parts.append(t("no_sens_kw"))

            # 3) Presidio anonymizer: offline version with the details hidden
            if pii:
                masked = mask_text(post, pii, pii_label)
                st.info(t("safer_local") + masked)
                output_parts.append(t("safer_local") + masked)

            log_history("f_dna", describe_input(post, dna_image), " | ".join(output_parts))


def open_page(page):
    st.session_state.page = page


def render_home():
    """Four large tiles: two on each row."""
    tiles = [
        ("emoti", "💜 " + t("name_emoti"), t("tile_emoti")),
        ("kai", "💬 " + t("name_kai"), t("tile_kai")),
        ("post", "🔐 " + t("name_post"), t("tile_post")),
        ("history", "📜 " + t("name_history"), t("tile_history")),
    ]
    for row in (tiles[:2], tiles[2:]):
        for column, (page, name, about) in zip(st.columns(2), row):
            column.button(f"**{name}**  \n{about}", key=f"tile_{page}",
                          on_click=open_page, args=(page,),
                          use_container_width=True)


def main():
    # Keep these values when their page is closed (Streamlit drops them otherwise).
    for key in ("situation_text", "dna_post", "persist_history",
                "kai_auto_speak", "redact_ai"):
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]

    # Visitors arriving from the Chrome extension land straight on Kai.
    if "page" not in st.session_state:
        st.session_state.page = "kai" if st.query_params.get("kai_prompt") else "home"

    load_translations()
    categories = render_sidebar()
    init_history()

    st.markdown(
        '<div class="hero"><h1>🛡️ AfterThink AI</h1>'
        f'<p>{t("motto")}</p></div>',
        unsafe_allow_html=True,
    )
    if not API_KEY:
        st.warning(t("ai_no_key"))

    page = st.session_state.page
    if page == "kai":
        st.session_state.kai_was_open = True
    elif st.session_state.pop("kai_was_open", False):
        speak_in_browser("")

    if page == "home":
        render_home()
        return

    st.button(t("btn_home"), key="back_home", on_click=open_page, args=("home",))
    if page == "emoti":
        render_emotiguide()
    elif page == "kai":
        render_kai()
    elif page == "post":
        render_digital_dna(categories)
    else:
        render_history()

    if page != "kai":  # the chat bar takes the bottom of Kai's page
        st.divider()
        st.caption(t("footer_cap"))


main()


