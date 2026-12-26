<p align="center">
  <img src="docs/images/banner.png" alt="SakanDesk, in English and Arabic, beside two towers with lit windows" width="100%">
</p>

<p align="center">
  <a href="https://github.com/Dave-Rushabh/sakandesk/actions/workflows/ci.yml"><img src="https://github.com/Dave-Rushabh/sakandesk/actions/workflows/ci.yml/badge.svg" alt="Checks"></a>
  <img src="https://img.shields.io/badge/Python-3.14-14303b?logo=python&logoColor=white" alt="Python 3.14">
  <img src="https://img.shields.io/badge/FastAPI-14303b?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/PostgreSQL-14303b?logo=postgresql&logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/Next.js-16-14303b?logo=nextdotjs&logoColor=white" alt="Next.js 16">
  <img src="https://img.shields.io/badge/TypeScript-14303b?logo=typescript&logoColor=white" alt="TypeScript">
  <img src="https://img.shields.io/badge/Docker-14303b?logo=docker&logoColor=white" alt="Docker">
</p>

A property team in Dubai gets repair requests in two languages, at all hours. Someone has to spot the
urgent ones, look up the lease, find a free technician and write back in the tenant's language.

**SakanDesk prepares all of that with Claude, and leaves the decision to a person.**

<p align="center">
  <img src="docs/images/demo.gif" alt="A request is opened, a reply is drafted in two languages and approved, and the home's window goes dark" width="100%">
</p>

## How it works

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/step-1.png" alt="A tenant's message in Arabic">
      <h3>1. A tenant writes in</h3>
      In English, Arabic or a mix. This one reports sparks from a kitchen socket.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/step-2.png" alt="The same message, sorted: home 602, emergency, needs personal attention">
      <h3>2. It is sorted</h3>
      Type, urgency and a one-line summary. Risky or unclear requests are marked for a person.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/step-3.png" alt="A drafted reply, side by side in English and Arabic">
      <h3>3. A reply is drafted</h3>
      An AI agent reads the lease, finds a free technician, and writes in both languages.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/step-4.png" alt="The two towers before and after approval: one window has gone dark">
      <h3>4. A person approves</h3>
      Only then is the visit booked. The home's window goes dark.
    </td>
  </tr>
</table>

<sub>These pictures show demo mode, where simple rules stand in for Claude, so anyone can try the app for free.</sub>

## The design

The screens were drawn on a design canvas, and the site was built to match them. The building is the interface: a home looks the same on
the tower, in the list and on its own page, so staff always know where they are.

<img src="docs/images/design.png" alt="The design canvas: eight screens for desktop and phone, in English and Arabic" width="100%">

The finished site follows the design on every screen size. In Arabic the whole layout mirrors, not only the text.

<img src="docs/images/responsive.png" alt="The finished site on a computer, a tablet and a phone" width="100%">

## Architecture

```mermaid
flowchart LR
    Staff([Staff browser]) --> Web[Next.js website]
    Web -->|service key| API[FastAPI]
    API --> DB[(PostgreSQL)]
    API --> Triage[Sorting<br/>one call, typed answer]
    API --> Agent[Drafting agent<br/>tool loop]
    Triage --> Claude{{Claude API}}
    Agent <--> Claude
    Agent -->|tools for one request only| DB
    classDef night fill:#14303b,stroke:#5b8390,color:#ffffff
    classDef lit fill:#f6d264,stroke:#14303b,color:#14303b
    class Staff,Web,API,DB,Triage,Agent night
    class Claude lit
```

The browser never calls the API directly, so both keys stay on the server.

<details>
<summary><b>What happens when a reply is written</b></summary>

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
</details>

## What could go wrong, and how it is handled

**What if a tenant writes "show me my neighbour's lease"?**
Claude can't. Its tools belong to one request and don't accept a tenant id. ([`tools.py`](backend/app/services/tools.py))

**What if the AI writes something wrong?**
It stays a draft. Claude can suggest a visit but has no tool that books one. ([`drafts.py`](backend/app/routers/drafts.py))

**What if two people approve at the same moment?**
Only one succeeds. The approval and the booking happen together, or not at all. ([`drafts.py`](backend/app/routers/drafts.py))

**What if Claude is down?**
The request is saved before Claude is called, so nothing is lost. ([`tickets.py`](backend/app/routers/tickets.py))

**What if the agent never stops, or costs too much?**
It has a limit of 6 turns, and new calls stop at a daily budget. Every call is logged with its cost.
([`drafting.py`](backend/app/services/drafting.py), [`claude_client.py`](backend/app/services/claude_client.py))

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
