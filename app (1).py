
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
