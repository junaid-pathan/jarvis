# Jarvis

Local desktop assistant for Windows. Reads your UMass email + calendar and keeps one prioritized to-do list that nags you until things are done.

- Pop-up widget (bottom right, always on top, draggable, tray icon)
- Wake word "hey Jarvis", then voice commands (local Whisper + local Ollama model)
- Jobright emails trigger an instant alert
- Escalating re-nudges, snooze button, short pushes to your iPhone via ntfy
- Everything runs on your PC; only mail/calendar fetch and ntfy pushes use the network

Setup: see `docs/setup.md`. Run: `python -m jarvis`. Tests: `python -m pytest tests`.

Not yet: Canvas, sending email, spoken replies.
