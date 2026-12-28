# Python for a JavaScript developer: learning path

The whole app already works. We go through it one step at a time: read the files, compare
them with Node, then change something yourself. A step is done when you can answer its
question without looking.

Course lessons are from [Claude Platform 101](https://academy.claude.com/courses/claude-platform-101).

| Step | Python and Docker topics | Files to open | Course lesson | Your task |
|---|---|---|---|---|
| 1 | Variables, functions, lists, dicts, classes, errors | `docs/learning/01-python-basics/` | What is the Claude Platform? | Finish `exercise.py` |
| 2 | Virtual environments, packages, settings, type hints | `backend/requirements.txt`, `backend/app/config.py` | | Add a `company_name` setting |
| 3 | FastAPI, decorators, Pydantic, `Depends` | `backend/app/main.py`, `schemas.py`, `routers/tickets.py` | | Add a `category` filter to `GET /api/tickets` |
| 4 | Dockerfile, images, containers, Compose, volumes, database tables and migrations | `backend/Dockerfile`, `frontend/Dockerfile`, `compose.yaml`, `backend/app/models.py`, `db.py`, `migrations/` | | Add a phone number to tenants, with an Alembic migration |
| 5 | First Claude call, structured output, `try/except` | `backend/app/services/triage.py`, `claude_client.py` | Your first API call; Choosing the right model | Compare two models with the evals |
| 6 | Classes, `**kwargs`, loops: the agent | `backend/app/services/tools.py`, `drafting.py` | The agent loop; What is tool use?; What is thinking? | Add a tool that lists a home's past requests, then read `ask.py`, the second agent |
| 7 | `async`/`await`, generators, streaming | `backend/app/services/live.py`, `frontend/components/live.tsx` | Context management | Show "The team is typing" on the tenant's page |
| 8 | pytest, fixtures, fake clients, evals | `backend/tests/`, `backend/evals/` | | Grow `cases.json` from 20 to 30 cases |
| 9 | Skills, MCP, built-in tools, managed agents | New code | Built-in tools; Skills; MCP; both managed agent lessons; Building with Claude Code | Build a weekly report |
| 10 | Passwords, sessions, roles | `backend/app/security.py`, `routers/auth.py`, `tests/test_security.py` | | Add a read-only "viewer" role, with tests |
| 11 | Reading files safely | `backend/app/services/importer.py`, `tests/test_import.py` | | Import technicians too |
| 12 | Deployment | `docs/DEPLOYMENT.md`, `vercel.json`, `app/setup.py`, `.github/workflows/ci.yml` | Quiz and badge | Put it online |

## Question for each step

1. Why does `if my_list:` behave differently in Python and JavaScript?
2. What goes wrong when two projects share one Python installation?
3. What happens, in order, when a request has a `text` that is too short?
4. Why does the Dockerfile copy `requirements.txt` before the rest of the code?
5. Why is the ticket saved before Claude is called?
6. How does the code stop Claude from reading another tenant's lease?
7. When does `async def` make a server slower, not faster?
8. What is the difference between a test and an eval?
9. When would you use a tool, a Skill, or MCP?
10. Why does the database keep a fingerprint of the session token, not the token?
11. Why does the import save all rows or none?
12. Which secrets exist, and where does each one live?

## Python words for JavaScript developers

| JavaScript / Node | Python | Example in this project |
|---|---|---|
| `package.json` | `requirements.txt` | `backend/` |
| `node_modules` | `.venv` | made by `python -m venv .venv` |
| `null`, `undefined` | `None` | `app/models.py` |
| Template literal | f-string | `app/services/demo.py` |
| `.map()`, `.filter()` | List comprehension | `find_free_slots` in `tools.py` |
| `{...object}` | `**dictionary` | `Toolbox.run` in `tools.py` |
| `this` | `self` | `Toolbox` in `tools.py` |
| `throw`, `catch` | `raise`, `except` | `triage.py` |
| Zod | Pydantic | `app/schemas.py` |
| Express | FastAPI | `app/routers/` |
| Express middleware | `Depends(...)` | `app/security.py` |
| `prisma migrate` | Alembic | `backend/migrations/` |
| bcrypt, `express-session` | argon2, our own sessions | `app/security.py` |
| Prisma, Mongoose | SQLAlchemy | `app/models.py` |
| Jest `beforeEach` | pytest fixture | `tests/conftest.py` |
| ESLint and Prettier | ruff | `backend/ruff.toml` |
