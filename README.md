# GuardrailOps ADK — Phase 1 Foundation

This repository implements the first build milestone from the AI guardrails and KPI monitoring plan:

- one Google ADK 2.3 agent;
- FastAPI endpoints for chat, health, and privacy-safe session inspection;
- persistent ADK sessions using `DatabaseSessionService` and SQLite;
- an offline restart-persistence check that does not call a model;
- unit tests for configuration, API contracts, and database persistence.

Phase 1 intentionally does **not** include policy retrieval, real member data, guardrail plugins, KPI aggregation, or deployment-grade identity. Those belong in later milestones.

## Architecture

```text
Client -> FastAPI /chat -> ADK Runner -> Gemini
                         |          |
                         +----------+-> DatabaseSessionService -> SQLite
```

The agent stores its final answer through ADK's `output_key`, so state changes flow through ADK events instead of direct session mutation.

## Prerequisites

- Python 3.11–3.13
- A Gemini Developer API key for `/chat`, or Google Cloud credentials for the Vertex/enterprise path
- No credentials are needed for tests or the offline persistence check

## Set up locally

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Add `GOOGLE_API_KEY` to `.env` for the fastest local model path. Never commit `.env`.

## Set up in WSL

WSL 2 with Ubuntu is a supported local development path. Keep the working copy in the
Linux filesystem (for example, `~/projects`) and use `/mnt/c/...` only to copy the downloaded
archive into WSL.

From Ubuntu in WSL:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git unzip
python3 --version
```

This project requires Python 3.11–3.13. Ubuntu 24.04's default Python 3.12 is suitable. If
`python3 --version` reports 3.10 or older, install a supported Python or use a newer WSL
distribution before continuing.

Assuming the ZIP is in your Windows Downloads folder:

```bash
mkdir -p ~/projects/guardrailops-adk
cd ~/projects/guardrailops-adk
unzip /mnt/c/Users/<WINDOWS_USER>/Downloads/guardrailops-adk-phase1.zip

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and add your key, then verify and run the application:

```bash
pytest
ruff check .
python scripts/verify_persistence.py
uvicorn main:app --reload
```

Open `http://localhost:8000/docs` in your Windows browser. If you use VS Code with the WSL
extension, open the project from WSL with `code .` so Python, Git, and the terminal all run in
the same Linux environment.

## Put the project in Git and push to GitHub

The repository ignores `.env`, virtual environments, SQLite runtime databases, caches, and
build output. Confirm the sensitive/runtime files are ignored before the first commit:

```bash
git init
git branch -M main
git check-ignore .env data/adk_sessions.db
git add .
git status
git commit -m "Build GuardrailOps ADK Phase 1"
```

`git check-ignore` should print both paths. Review `git status` before committing and never
force-add `.env` or a runtime database.

With GitHub CLI installed and authenticated:

```bash
gh auth login
gh repo create guardrailops-adk --public --source=. --remote=origin --push
```

Or create an empty repository on GitHub, without adding a README, license, or `.gitignore`,
and push with standard Git:

```bash
git remote add origin https://github.com/<YOUR_USERNAME>/guardrailops-adk.git
git push -u origin main
```

For a private portfolio work-in-progress, replace `--public` with `--private`. The phase backlog
and acceptance criteria are in [USER_STORIES.md](USER_STORIES.md).

## Prove SQLite persistence without model usage

```bash
python scripts/verify_persistence.py
```

Expected output begins with:

```text
PASS: ADK session survived service recreation
```

## Run the API

```bash
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000/docs`, or use:

```bash
curl http://127.0.0.1:8000/health

curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"What can you help me with?","user_id":"demo-user","session_id":"demo-1"}'

curl http://127.0.0.1:8000/sessions/demo-user/demo-1
```

The session endpoint returns only counts and state-key names. It does not return raw prompts or answers.

## Run tests and lint

```bash
pytest
ruff check .
```

## Optional: use ADK's development UI

From the project root:

```bash
adk web --session_service_uri="sqlite+aiosqlite:///./data/adk_sessions.db" --port=8001 .
```

ADK Web is a development/debugging interface, not a production UI.

## Run with Docker

```bash
docker build -t guardrailops-adk .
docker run --rm -p 8000:8000 \
  --env-file .env \
  -v "$(pwd)/data:/app/data" \
  guardrailops-adk
```

The volume is required if you want the SQLite file to survive container replacement. For a horizontally scaled or Cloud Run deployment, move sessions to an external database instead of relying on a local SQLite file.

## Phase 1 definition of done

- `pytest` passes without a model key.
- The offline verification restores a session after recreating the session service.
- `/health` reports the session backend and credential readiness.
- `/chat` returns a generated session ID when none is supplied.
- Reusing a session ID retains ADK conversation history.
- `.env` and SQLite runtime files remain untracked.

## Official references

- [ADK Python 2.3.0 API reference](https://google.github.io/adk-docs/api-reference/python/)
- [ADK session services](https://google.github.io/adk-docs/sessions/session/)
- [ADK API server](https://google.github.io/adk-docs/runtime/api-server/)
- [ADK Web interface](https://google.github.io/adk-docs/runtime/web-interface/)
- [Microsoft: Get started with VS Code and WSL](https://learn.microsoft.com/en-us/windows/wsl/tutorials/wsl-vscode)
- [Microsoft: Accessing WSL services through localhost](https://learn.microsoft.com/en-us/windows/wsl/networking)
- [GitHub: Add locally hosted code to GitHub](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
- [GitHub CLI: `gh repo create`](https://cli.github.com/manual/gh_repo_create)
