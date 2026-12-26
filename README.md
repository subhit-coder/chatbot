# ConversaAI

Windows PowerShell, from the project root. The current workspace already has a virtual environment and a built frontend.

1. Create .env from .env.example only if missing. Set HF_TOKEN to a Hugging Face token with inference provider permission. Keep it out of the frontend. Set no VITE_ token variables.
2. Run the server.

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
~~~

Open http://127.0.0.1:8000 and http://127.0.0.1:8000/docs. If already running, use the existing server. Reload the page after changing settings. A token already in the process environment takes precedence over .env.

## Fresh install and development

Tested with Python 3.14 and Node 24.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci
npm.cmd run build
if (!(Test-Path .env)) { Copy-Item .env.example .env }
~~~

For frontend development run npm.cmd run dev in a second terminal. Vite proxies /api to port 8000. Use the same browser origin to keep your workspace. Rebuild after editing src to update the app served by FastAPI.

## How it works

Browser -> FastAPI -> service.generate -> LCEL -> ChatHuggingFace -> DeepInfra via Hugging Face -> SQLite

- backend/model.py checks the live conversational route for each generation. Provider availability and inference credits vary. The health endpoint checks the server only.
- backend/chains.py uses recent complete pairs up to 14,000 characters, an approximate context budget. SQLite keeps full messages. Prompt user preferences and the current question are separate. The model sees recent chat content and instructions, so avoid sensitive data.
- JSON mode tries native JSON Schema then retries with prompt guidance up to twice. Validation happens before display. Additional calls may incur charges. Text modes stream asynchronously by default. Disable streaming in Settings if a provider rejects it.
- backend/database.py uses an optimistic update to prevent stale generations overwriting changed chats. Each row stores one full thread. This local design suits personal use. Large deployments should paginate individual message rows, add authentication, quotas and migrations, and move to PostgreSQL.
- src/main.jsx manages browser state, dialogs, history and newline-delimited JSON streaming. Enter sends, Shift+Enter inserts a line break. Stop cancels the browser request. Remote inference may still consume credits. Failed turns are not saved. Search matches titles.
- Browser local storage holds settings and a random workspace UUID. Treat it as a private access key. Clearing browser storage loses access to previous chats. SQLite data and settings are plaintext. Keep the service local. This project folder is under OneDrive, so check sync settings for .env and conversa.db. Git ignore does not control OneDrive.

## API

GET /api/health and GET /api/models are public. For other requests pass X-Workspace with a stable random UUID.

| Method | Path | Purpose |
| --- | --- | --- |
| GET / POST | /api/chats | List or create |
| GET / PATCH / DELETE | /api/chats/{id} | Read, rename with title, or delete |
| DELETE | /api/chats/{id}/messages | Clear |
| POST | /api or /api/chat | Generate with session_id, message and optional settings |

Example body after creating a chat

~~~json
{"session_id":"replace-with-id","message":"Explain recursion in Hinglish","mode":"Chat","stream":true}
~~~

Consume one JSON object per line. Append delta text until done. Handle error events even for HTTP 200. For regeneration send regenerate=true and the session ID. The last saved mode and question are reused.

## Checks

~~~powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m backend.history_example
node tests/browser.cjs
~~~

The browser check expects the built app running on port 8000 and Microsoft Edge installed. Generation is mocked. The offline history example demonstrates batch and invoke with the deprecated RunnableWithMessageHistory wrapper. Production uses explicit history and async LCEL. The original backend.demo CLI demonstrates synchronous stream.

For a live check send a question and then ask a follow-up. Reload the saved chat, regenerate, and try JSON mode. The token is never needed by the browser.

## Optional Groq fallback

Create a key at https://console.groq.com/keys and set GROQ_API_KEY in .env. Selecting Groq/GPT-OSS 20B directly skips Hugging Face. With the key configured, Hugging Face HTTP 402 or 429 before the first chunk automatically sends the question, recent history and instructions to Groq. Leave the key empty to disable fallback. Groq account limits apply. The assistant label identifies the provider.

## Render deployment

[Deploy to Render](https://render.com/deploy?repo=https://github.com/subhit-coder/chatbot)

The free Docker service builds the frontend and serves it through FastAPI. Enter GROQ_API_KEY and a unique APP_PASSWORD (at least 16 random ASCII characters) in Render. Sign in over HTTPS with username admin. Only the health check is public. Free instance storage is ephemeral, so chat history can disappear on restart or redeploy. No local .env or database is included.
