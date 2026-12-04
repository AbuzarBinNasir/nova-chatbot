"""
Nova v4 - Streamlit chatbot powered by the Gemini API (free tier)

Features: streaming replies, saved chat history, auto-retry when the server is busy.
Run:  streamlit run app.py
"""

import json
import os
import time
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()  # reads a local .env file if it exists

# ---------- Settings (change these) ----------
MODEL = os.getenv("NOVA_MODEL", "gemini-3.5-flash")  # use any model ID from aistudio.google.com
SYSTEM_PROMPT = (
    "You are Nova, a friendly and helpful AI assistant. "
    "Answer briefly and clearly. If you don't know something, say so honestly."
)
HISTORY_FILE = Path("chat_history.json")
# Set NOVA_SAVE_HISTORY=0 when deploying publicly so visitors don't share one history file
SAVE_HISTORY = os.getenv("NOVA_SAVE_HISTORY", "1") == "1"

st.set_page_config(page_title="Nova", page_icon="✨")


# ---------- API key and client ----------
def get_api_key():
    key = os.getenv("GEMINI_API_KEY")
    if key:
        return key
    try:
        return st.secrets["GEMINI_API_KEY"]  # used on Streamlit Community Cloud
    except Exception:
        return None


@st.cache_resource
def get_client(api_key):
    return genai.Client(api_key=api_key)


# ---------- History ----------
def load_history():
    if SAVE_HISTORY and HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
    return []


def save_history(messages):
    if SAVE_HISTORY:
        HISTORY_FILE.write_text(
            json.dumps(messages, ensure_ascii=False, indent=2), encoding="utf-8"
        )


def to_gemini_history(messages):
    """Convert our saved messages into the format Gemini expects."""
    return [
        types.Content(
            role="user" if m["role"] == "user" else "model",
            parts=[types.Part(text=m["content"])],
        )
        for m in messages
    ]


# ---------- Talking to Gemini ----------
def stream_reply(client, history, message, retries=4):
    """Yield the reply piece by piece. Retries if Google is busy (503)."""
    chat = client.chats.create(
        model=MODEL,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
        history=to_gemini_history(history),
    )
    for attempt in range(1, retries + 1):
        started = False
        try:
            for chunk in chat.send_message_stream(message):
                if chunk.text:
                    started = True
                    yield chunk.text
            return
        except Exception as e:
            busy = "503" in str(e) or "UNAVAILABLE" in str(e)
            if busy and not started and attempt < retries:
                time.sleep(attempt * 3)
            else:
                raise


# ---------- UI ----------
api_key = get_api_key()
if not api_key:
    st.error("No API key found. Set GEMINI_API_KEY (see README).")
    st.stop()

client = get_client(api_key)

if "messages" not in st.session_state:
    st.session_state.messages = load_history()

with st.sidebar:
    st.title("✨ Nova")
    st.caption(f"Model: {MODEL}")
    if st.button("Clear chat"):
        st.session_state.messages = []
        HISTORY_FILE.unlink(missing_ok=True)
        st.rerun()

st.title("Chat with Nova")

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

if prompt := st.chat_input("Message Nova..."):
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            reply = st.write_stream(
                stream_reply(client, st.session_state.messages, prompt)
            )
        except Exception as e:
            msg = str(e)
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                st.error("Free-tier limit reached. Wait a minute and try again.")
            elif "404" in msg or "NOT_FOUND" in msg:
                st.error(f"Model '{MODEL}' not found. Check the model ID in AI Studio.")
            else:
                st.error(f"Error talking to the API: {msg}")
            st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    st.session_state.messages.append({"role": "assistant", "content": reply})
    save_history(st.session_state.messages)
