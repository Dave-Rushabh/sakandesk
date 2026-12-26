# Deployment plan

Website on Vercel, API container on AWS, PostgreSQL on AWS. This is learning step 10; nothing
is deployed yet.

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

- [ ] **Add a staff login.** Today anyone who can open the website can read requests and approve
      replies. The service key protects the API, not the website.
- [ ] Replace `create_all` with Alembic migrations (step 4).
- [ ] Set a monthly spend limit in the Claude Console, as well as `DAILY_BUDGET_USD`.
- [ ] Set an AWS budget alert. The load balancer, container and database cost money every hour,
      even with no visitors. Delete them when you aren't showing the project.

## API on AWS

1. Create an ECR repository and push the image built from `backend/`.
2. Create a small PostgreSQL database in RDS that only the API can reach.
3. Store `ANTHROPIC_API_KEY`, `SERVICE_API_KEY` and `DATABASE_URL` in AWS Secrets Manager.
4. Create an ECS Express Mode service from the image: port `8000`, health check `/health`,
   `ENVIRONMENT=production`, and the three secrets.

`DATABASE_URL` looks like `postgresql+psycopg://user:password@host:5432/sakandesk?sslmode=require`.
Make the service key with `python -c "import secrets; print(secrets.token_urlsafe(32))"`.

## Website on Vercel

1. Import the GitHub repository and set the root directory to `frontend`.
2. Add `API_URL` (the ECS address, no slash at the end) and the same `SERVICE_API_KEY`.
