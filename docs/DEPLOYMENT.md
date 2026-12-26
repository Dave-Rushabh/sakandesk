# Deployment plan

Website on Vercel, API container on AWS, PostgreSQL on AWS. Nothing is deployed yet.

```
Browser ──> Vercel (Next.js) ──X-API-Key──> AWS ECS (FastAPI container) ──> PostgreSQL (RDS)
                                                       └──> Claude API
```

## You don't need a domain

Vercel gives the site a free `*.vercel.app` address, and ECS Express Mode gives the API its own
HTTPS address. The browser never talks to the API directly, so visitors only see the website's
address. A custom domain can be added later, without changing code.

## Why ECS Express Mode

Many tutorials use AWS App Runner. It
[closed to new customers on 30 April 2026](https://docs.aws.amazon.com/apprunner/latest/dg/apprunner-availability-change.html),
and AWS recommends ECS Express Mode in its place. You give it a container image, and it sets up
the servers, load balancer and HTTPS.

## Before going public

- [ ] Set `ENVIRONMENT=production` and `SEED_DEMO_DATA=false`. The API refuses to start with demo
      passwords or a short service key, and hides its `/docs` page.
- [ ] Create the first admin inside the container: `python -m app.create_admin`.
- [ ] Limit sign-in attempts per network address with the Vercel firewall. The app already pauses an
      account after 5 wrong passwords, but can't see one attacker trying many accounts.
- [ ] Run one API container, or run `alembic upgrade head` once before starting several.
- [ ] Switch on automatic backups for the database, and practise restoring one.
- [ ] Set a monthly spend limit in the Claude Console, as well as `DAILY_BUDGET_USD`.
- [ ] Set an AWS budget alert. The load balancer, container and database cost money every hour,
      even with no visitors. Delete them when you aren't showing the project.

## API on AWS

1. Create an ECR repository and push the image built from `backend/`.
2. Create a small PostgreSQL database in RDS that only the API can reach.
3. Store `ANTHROPIC_API_KEY`, `SERVICE_API_KEY`, `INTAKE_API_KEY` and `DATABASE_URL` in AWS Secrets Manager.
4. Create an ECS Express Mode service from the image: port `8000`, health check `/health`,
   `ENVIRONMENT=production`, `SEED_DEMO_DATA=false`, and the four secrets.

`DATABASE_URL` looks like `postgresql+psycopg://user:password@host:5432/sakandesk?sslmode=require`.
Make the service key with `python -c "import secrets; print(secrets.token_urlsafe(32))"`.

## Website on Vercel

1. Import the GitHub repository and set the root directory to `frontend`.
2. Add `API_URL` (the ECS address, no slash at the end) and the same `SERVICE_API_KEY`.
   Leave `INTAKE_API_KEY` empty, which switches the example tenant page off.

## One company, one copy

SakanDesk is made for one property company at a time. Each company gets its own copy, with its own
database, its own hosting account and its own Claude key, so there is no other company's data in it.

## Connecting the company's website

Their server sends each tenant's request to the API. The key must stay on their server, never in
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
