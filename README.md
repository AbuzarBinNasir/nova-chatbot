# Nova v4

A simple AI chatbot with a web interface, built with Streamlit and the free Gemini API.

## Features
- Streaming replies (text appears as it is generated)
- Chat history saved to a local JSON file
- Automatic retry when the server is busy (503)
- Friendly errors for rate limits and wrong model names
- Configurable model and personality

## Setup
1. Get a free API key at https://aistudio.google.com
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and paste your key.
4. Run:
   ```
   streamlit run app.py
   ```

## Configuration
| Variable | Purpose | Default |
|----------|---------|---------|
| `GEMINI_API_KEY` | Your API key | required |
| `NOVA_MODEL` | Gemini model ID | `gemini-2.5-flash` |
| `NOVA_SAVE_HISTORY` | `1` saves chats to a file, `0` keeps them in memory only | `1` |

## Deploying
Deploy free on Streamlit Community Cloud. Add `GEMINI_API_KEY` in the app's Secrets
settings and set `NOVA_SAVE_HISTORY=0` so visitors don't share one history file.

## What I learned
- Managing chat state in Streamlit
- Streaming responses from an LLM API
- Handling API errors and retries
