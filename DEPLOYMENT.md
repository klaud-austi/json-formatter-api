# JSON Formatter API - Deployment Guide

## Quick Deploy Options

### Option 1: Railway (Recommended - Easiest)

1. **Create Railway account**: https://railway.app
2. **Install Railway CLI**:
   ```bash
   npm install -g @railway/cli
   railway login
   ```
3. **Deploy**:
   ```bash
   cd json-formatter-prod
   railway init
   railway up
   ```
4. **Set environment variables** in Railway dashboard:
   - `STRIPE_SECRET_KEY`
   - `STRIPE_WEBHOOK_SECRET`

### Option 2: Render.com

1. **Fork/push this repo to GitHub**
2. **Create Render account**: https://render.com
3. **New Web Service** → Connect GitHub repo
4. **Use `render.yaml`** (already configured)
5. **Add environment variables** in Render dashboard

### Option 3: Fly.io

1. **Install flyctl**:
   ```bash
   curl -L https://fly.io/install.sh | sh
   ```
2. **Login**:
   ```bash
   flyctl auth login
   ```
3. **Deploy**:
   ```bash
   ./deploy.sh
   ```
4. **Set secrets**:
   ```bash
   flyctl secrets set STRIPE_SECRET_KEY=sk_test_...
   flyctl secrets set STRIPE_WEBHOOK_SECRET=whsec_...
   ```

### Option 4: Docker (Any VPS)

```bash
# Build
docker build -t json-formatter .

# Run
docker run -d \
  -p 8080:8080 \
  -e STRIPE_SECRET_KEY=sk_test_... \
  -e STRIPE_WEBHOOK_SECRET=whsec_... \
  -v $(pwd)/data:/data \
  json-formatter
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `STRIPE_SECRET_KEY` | For billing | Your Stripe secret key (sk_test_... or sk_live_...) |
| `STRIPE_WEBHOOK_SECRET` | For billing | Webhook endpoint secret from Stripe CLI |
| `PORT` | No | Server port (default: 8080) |
| `DATABASE_URL` | No | SQLite path (default: ./json_formatter.db) |

## Stripe Setup

1. **Create Stripe account**: https://stripe.com
2. **Get API keys** from Dashboard → Developers → API Keys
3. **Set up webhook endpoint**:
   - In Stripe Dashboard: Developers → Webhooks
   - Add endpoint: `https://your-app.com/webhook`
   - Select events: `checkout.session.completed`, `customer.subscription.deleted`
   - Copy webhook signing secret

### Local Stripe Webhook Testing

```bash
# Install Stripe CLI
stripe login
stripe listen --forward-to localhost:8000/webhook
```

## Monitoring Setup

### UptimeRobot (Free)

1. Create account: https://uptimerobot.com
2. Add new monitor:
   - Type: HTTP(s)
   - URL: `https://your-app.com/health`
   - Interval: 5 minutes
3. Add alert contacts (email, Slack, etc.)

### Status Page

UptimeRobot includes a free status page at: `https://stats.uptimerobot.com/...`

## Post-Deployment Checklist

- [ ] App loads at root URL
- [ ] Can create account at `/signup`
- [ ] API key works with endpoints
- [ ] Rate limiting is enforced
- [ ] Stripe checkout works
- [ ] Webhooks are received
- [ ] UptimeRobot monitoring active
- [ ] Custom domain configured (optional)

## Pricing Configuration

Current pricing (edit `app.py` to change):

```python
TIER_PRICES = {
    "pro": {"price": 9, "name": "Pro"},      # $9/month
    "team": {"price": 29, "name": "Team"}    # $29/month
}
```

## API Endpoints

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/` | GET | No | Landing page |
| `/app` | GET | No | Web app UI |
| `/signup` | POST | No | Create account |
| `/account` | GET | API Key | Account info |
| `/format` | POST | API Key | Format JSON |
| `/validate` | POST | API Key | Validate JSON |
| `/minify` | POST | API Key | Minify JSON |
| `/transform` | POST | API Key | Convert formats |
| `/checkout` | POST | API Key | Create Stripe checkout |
| `/webhook` | POST | No | Stripe webhooks |
| `/health` | GET | No | Health check |

## Domain Setup

### Fly.io
```bash
flyctl domains add yourdomain.com
```

### Railway
Add custom domain in Railway dashboard → Settings → Domains

### Render
Add custom domain in Render dashboard → Settings → Custom Domains

## Troubleshooting

**Database errors**: Ensure persistent volume is mounted at `/data`

**Stripe webhooks failing**: Check webhook secret is set correctly

**Rate limits not resetting**: Check server time is correct (UTC)

**CORS errors**: CORS is configured to allow all origins in development
