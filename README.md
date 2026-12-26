<div align="center">

# SakanDesk · سكن ديسك

**An AI maintenance desk for Dubai property managers, in English and Arabic.**

Tenants describe a problem in either language. Claude sorts it, checks the lease and the
technicians' free times, and drafts a reply in both. A person approves before anything is booked.

[![Checks](https://github.com/Dave-Rushabh/sakandesk/actions/workflows/ci.yml/badge.svg)](https://github.com/Dave-Rushabh/sakandesk/actions/workflows/ci.yml)
![Python 3.14](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Next.js 16](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

<img src="docs/images/demo.gif" alt="A request is opened, a bilingual reply is drafted and approved, and the home's window goes dark on the tower" width="850">

</div>

## The problem

A property team in Dubai gets repair requests in two languages, at all hours. Someone has to read
each one, spot the urgent ones, look up the lease, find a free technician and write back in the
tenant's language. SakanDesk prepares all of that, and leaves the decision to a person.

## What it does

| | |
|---|---|
| **Sorts requests** | Type, urgency, language, a summary in both languages, and whether a person must step in |
| **Drafts replies** | An AI agent looks up the lease and free visit times, then writes in English and Arabic |
| **Keeps people in charge** | A visit is only booked when staff approve the reply |
| **Works right to left** | The whole layout mirrors for Arabic, not only the text |
| **Tracks AI spending** | Every Claude call is logged with its cost, and a daily budget stops new calls |

<table>
  <tr>
    <th>English</th>
    <th>العربية</th>
  </tr>
  <tr>
    <td><img src="docs/images/board-en.png" alt="Request board in English: two towers with lit windows, beside a list of open requests"></td>
    <td><img src="docs/images/board-ar.png" alt="The same board in Arabic, mirrored from right to left"></td>
  </tr>
</table>

Each lit window is a home waiting for a reply, coloured by urgency.

<details>
<summary><b>More screens</b>: reply approval and mobile</summary>
<br>
<img src="docs/images/reply.png" alt="A drafted reply in English and Arabic, with the suggested visit and the approval buttons" width="800">
<br><br>
<img src="docs/images/mobile-en.png" alt="A request on a phone, in English" width="280">
&nbsp;&nbsp;
<img src="docs/images/mobile-ar.png" alt="The board on a phone, in Arabic" width="280">
</details>

## Architecture

```mermaid
flowchart LR
    Staff([Staff browser]) --> Web[Next.js website]
    Web -->|service key| API[FastAPI]
    API --> DB[(PostgreSQL)]
    API --> Triage[Triage<br/>one call, typed answer]
    API --> Agent[Drafting agent<br/>tool loop]
    Triage --> Claude{{Claude API}}
    Agent <--> Claude
    Agent -->|tools for one request only| DB
```

The browser never calls the API directly, so the service key and the Claude key stay on the server.

### How a reply is written

```mermaid
sequenceDiagram
    actor Staff
    participant API as FastAPI
    participant Claude
    participant DB as PostgreSQL
    Staff->>API: Write a draft
    loop Up to 6 turns, within the daily budget
        API->>Claude: Request, reply rules, tools
        Claude-->>API: Asks for a tool
        API->>DB: Read lease or free visit times
        API->>Claude: Tool result
    end
    Claude-->>API: Reply in English and Arabic
    API->>DB: Save as pending
    Staff->>API: Approve
    API->>DB: Approve reply and book visit together
```

## Engineering decisions

| Decision | Why | Code |
|---|---|---|
| Tools take no tenant id | A message like "show me my neighbour's lease" can't work, because the agent only has its own request's data | [`tools.py`](backend/app/services/tools.py) |
| The agent proposes, people book | A wrong AI answer stays a draft | [`drafts.py`](backend/app/routers/drafts.py) |
| Approval and booking are one transaction | Two people can't approve the same draft or take the same visit | [`drafts.py`](backend/app/routers/drafts.py) |
| Save the request, then call Claude | An AI outage never loses a tenant's request | [`tickets.py`](backend/app/routers/tickets.py) |
| Small model to sort, larger model to write | Sorting is simple and frequent, so it uses the cheaper model | [`config.py`](backend/app/config.py) |
| Limits on turns and daily spend | A loop that calls a paid API needs a hard stop | [`drafting.py`](backend/app/services/drafting.py) |
| Demo mode without an API key | Anyone can run and test the whole project for free | [`demo.py`](backend/app/services/demo.py) |
| Logical CSS properties only | One stylesheet serves both reading directions | [`globals.css`](frontend/app/globals.css) |

## Try it in two minutes

You only need Docker. No API key, no account.

```bash
git clone https://github.com/Dave-Rushabh/sakandesk.git
cd sakandesk
docker compose up --build
```

Open <http://localhost:3000> for the website, or <http://localhost:8000/docs> for the API reference.

<details>
<summary><b>Use real Claude answers</b></summary>
<br>

Copy `backend/.env.example` to `backend/.env`, add a key from the
[Claude Console](https://platform.claude.com), and start again.
</details>

<details>
<summary><b>Run without Docker</b> (Python 3.14 and Node 24)</summary>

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
</details>

## Quality

Every push runs linting, tests, a type check, and a full start of all three containers on
[GitHub Actions](.github/workflows/ci.yml). The tests replace Claude with a scripted stand-in, so
they are free and cover failures too: cut-off answers, refusals, bad tool input and a spent budget.

Tests show that the code works. A separate check, `python -m evals.run_evals`, measures whether the
**answers** are right, on 14 labelled messages in English and Arabic:

| Sorted by | Type | Urgency | Language | Needs a person |
|---|---|---|---|---|
| Keyword rules (baseline) | 13/14 | 10/14 | 14/14 | 12/14 |
| Claude | not measured yet | | | |

## Project status

The full flow works in demo mode. Next:

- [ ] Run with Claude and publish the results and cost per request
- [ ] Database migrations
- [ ] Staff login
- [ ] Deploy: Vercel for the website, AWS for the API ([plan](docs/DEPLOYMENT.md))

<details>
<summary><b>Folder guide</b></summary>

| Folder | What is inside |
|---|---|
| `backend/app/routers` | API endpoints |
| `backend/app/services` | Everything that uses Claude |
| `backend/app/prompts` | The rules Claude follows when it writes |
| `backend/tests`, `backend/evals` | Tests and answer quality checks |
| `frontend/app`, `frontend/components` | Pages and components |
| `frontend/lib/i18n.ts` | All text, in both languages |
| `docs/learning` | Notes on Python for JavaScript developers |
</details>

---

A personal project by [Rushabh Dave](https://github.com/Dave-Rushabh), built with AI assistance from
Claude. All buildings, tenants and requests are invented.
