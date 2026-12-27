# Deployment

The website, the Python API and the database all run from one Vercel project. The setup is in
[`vercel.json`](../vercel.json), and every push to `main` updates the site.

```
Browser ──> Next.js ──private connection, X-API-Key──> FastAPI ──> PostgreSQL (Neon)
                                                          └──> Claude API
```

Only the website has a public address. The API can't be opened from the internet. You don't need a
domain: Vercel gives the site a free `*.vercel.app` address.

## Put the public demo online

1. **Make the GitHub repository public.** Vercel's free plan can refuse a private repository when a
   commit was written by anyone other than the account owner.
2. In Vercel, choose **Add New > Project** and import the repository. Keep the root directory as it is
   and choose the **Services** preset if Vercel asks.
3. Add these environment variables, then deploy:

   | Name | Value |
   |---|---|
   | `ENVIRONMENT` | `demo` |
   | `SERVICE_API_KEY` | A random text of 32 characters or more |
   | `INTAKE_API_KEY` | A different random text of 32 characters or more |
   | `ANTHROPIC_API_KEY` | Optional. Without it, simple rules stand in for Claude |

   To make a random text, run this in a browser console: `crypto.randomUUID() + crypto.randomUUID()`
4. In the project, open **Storage**, create a **Neon** database on the free plan in **Frankfurt**, and
   connect it to the project for Production. This adds `DATABASE_URL` for you.
5. **Redeploy**, so that the app sees the database. The first start creates the tables and demo data.

Until step 5 the pages show an error. That is expected: the API refuses to start without a database.

### What is different in the public demo

- Everyone uses the same three demo accounts, so nobody can change staff, passwords or save an import.
- The sign-in page and the tenant's form ask visitors not to type real details.
- After a day, the next start of the API removes everything and brings back the invented data.
  A database that contains any other staff account is never cleared.

### Costs

Vercel's free plan is for personal, non-commercial projects. An open page keeps a connection to
receive live updates, and that uses server time. A tab that has been hidden for five minutes
disconnects by itself. Check **Usage** in Vercel now and then.

With a Claude key, set a monthly spend limit in the Claude Console as well. `DAILY_BUDGET_USD`
(0.50 by default) stops new calls each day, but anyone can visit a public demo.

## For a real company

- [ ] Use a paid Vercel plan: the free one doesn't allow commercial use.
- [ ] Set `ENVIRONMENT=production` and `SEED_DEMO_DATA=false`. The API refuses to start with demo
      passwords or short keys.
- [ ] Create the first admin from a computer that has the database address:
      `DATABASE_URL="..." python -m app.create_admin`.
- [ ] Leave `INTAKE_API_KEY` empty to switch the example tenant page off, or connect the company's site.
- [ ] Limit sign-in attempts per network address with the Vercel firewall. The app already pauses an
      account after 5 wrong passwords, but can't see one attacker trying many accounts.
- [ ] Switch on database backups, and practise restoring one.
- [ ] Use a separate database for preview deployments, so a test can't touch real data.

Services in one project share their environment variables. The Claude key is therefore also visible to
the website's **server**, though never to a browser. Use two Vercel projects to separate them.

## Good to know

- **Python packages** come from `backend/requirements.txt`. Don't add a `backend/pyproject.toml`: Vercel
  would read that file instead and leave the packages out.
- **Services** is a beta feature of Vercel. The Dockerfiles still work, so the same app can move to any
  host that runs containers.

## One company, one copy

SakanDesk is made for one property company at a time. Each company gets its own copy, with its own
database, its own hosting account and its own Claude key, so there is no other company's data in it.

## Connecting the company's website

On Vercel the API is private, so first add a rewrite for `/api/intake/(.*)` to the `api` service,
above the one for the website in `vercel.json`. Their server then sends each tenant's request to the API. The key must stay on their server, never in
the page itself. Sending the same `reference` twice is safe and creates one request.

```bash
curl https://API_ADDRESS/api/intake/requests \
  -H "X-Intake-Key: $INTAKE_API_KEY" -H "Content-Type: application/json" \
  -d '{"reference": "web-000123", "building": "Dhow Tower", "unit": "504",
       "name": "Priya Nair", "phone": "+971 50 123 4567", "message": "The AC stopped"}'
```

The answer never says who lives in a home, and one home can send 5 requests a day. It contains a
`track_token`: show the tenant a page for it, and use these with the same key.

| Request | What it does |
|---|---|
| `GET /api/intake/track/{track_token}` | The status, visit and chat of that one request |
| `POST /api/intake/track/{track_token}/messages` | A new message from the tenant: `{"body": "..."}` |
| `GET /api/intake/track/{track_token}/live` | Says `changed` when there is something new |

Changing `INTAKE_API_KEY` makes all existing tenant links stop working.
