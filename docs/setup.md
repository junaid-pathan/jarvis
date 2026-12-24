# Setup

1. `pip install -r requirements.txt`
2. Install Ollama (https://ollama.com), then `ollama pull qwen2.5:3b`
3. Google access (UMass account):
   - Go to console.cloud.google.com, create a project, enable Gmail API + Google Calendar API.
   - OAuth consent screen -> External/Internal, add yourself as a test user.
   - Credentials -> Create OAuth client ID -> Desktop app -> download JSON.
   - Save it as `data/credentials.json`. First run opens a browser to sign in.
   - If UMass blocks third-party apps, ask IT or use a personal Google project with your account's consent.
4. Phone: install the ntfy app on iPhone, subscribe to a long random topic, then put it in `data/config.json`:
   `{"ntfy_topic": "your-random-topic-here"}`
5. Run: `python -m jarvis` (or `run.bat`)

Say "hey Jarvis" then: "remind me to ...", "what are my tasks today", "add ... to my calendar tomorrow at 3".
