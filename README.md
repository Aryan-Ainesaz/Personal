# CaseForge — local dev

This workspace contains a static front-end (copied to `/static/index.html`) and a minimal Flask + Socket.IO server at `/server/app.py` to provide real-time lobby and timer behavior.

Quick start:

1. Create a virtualenv and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Run the server:

```bash
python3 server/app.py
```

3. Open your browser at http://localhost:5000

To join from another device on the same network, use the host machine's LAN IP instead of `localhost`, for example `http://192.168.1.20:5000`.

Notes:
- The front-end is a single-file app at `/static/index.html`. Buttons call `hostGame()`, `findGame()` and `startRound()` which emit socket events to the server.
- This is a minimal demonstration. For production use, secure rooms, validate input, and persist state.
# Personal