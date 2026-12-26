# SakanDesk سكن ديسك

A maintenance desk for property managers in Dubai, in English and Arabic. Tenants describe a
problem in either language. Claude sorts it, checks the lease and the technicians' free times, and
drafts a reply in both languages. **A person approves every reply before a visit is booked.**

A personal learning project. All buildings, tenants and requests are invented.

## Run it

**With Docker** (nothing else to install):

```bash
docker compose up --build
```

**Without Docker** (Python 3.14 and Node 24):

```bash
# Terminal 1: the API
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload

# Terminal 2: the website
cd frontend
npm install
npm run dev
```

Website: <http://localhost:3000>. API, with a page to try every endpoint: <http://localhost:8000/docs>.

**No Claude key is needed to start.** Without one, the app is in demo mode and simple keyword rules
stand in for Claude. To use Claude, copy `backend/.env.example` to `backend/.env`, add your key from
the [Claude Console](https://platform.claude.com), and restart.

## How it works

```
Next.js website ──> FastAPI ──> PostgreSQL (or SQLite)
                       ├── triage.py     one Claude call, answer checked by Pydantic
                       └── drafting.py   agent loop, with tools that read the database
```

- **Claude can't reach other tenants' data.** Its tools are tied to one request and take no tenant id.
- **Claude can't book anything.** It proposes a visit; approving the reply books it.
- **Costs are visible and limited.** Each call is logged, and new calls stop at a daily budget.
- **A tenant's request is never lost.** It is saved before Claude is called.

## Check it

```bash
cd backend
pytest                      # Does the code work? Free, never calls Claude.
python -m evals.run_evals   # Are the answers good? Uses Claude if a key is set.
```

## Where things are

| Folder | What is inside |
|---|---|
| `backend/app/routers` | API endpoints |
| `backend/app/services` | Everything that uses Claude |
| `backend/app/prompts` | Instructions Claude follows when it writes |
| `backend/tests`, `backend/evals` | Tests and quality checks |
| `frontend/app`, `frontend/components` | Pages and parts of the website |
| `frontend/lib/i18n.ts` | All text, in both languages |
| `learn` | Python and JavaScript side by side |

Learning with this project? Start at [LEARNING_PATH.md](LEARNING_PATH.md).
Deployment: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).
