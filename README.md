# JSON Formatter API - Production Ready

A production-ready API for formatting, validating, minifying, and transforming JSON data with API key authentication, rate limiting, and Stripe billing.

## Features

- **Format** - Prettify JSON with proper indentation and sorted keys
- **Validate** - Check JSON validity with detailed error messages
- **Minify** - Compress JSON to single line
- **Transform** - Convert between JSON, YAML, and CSV
- **API Key Auth** - Secure access with API keys
- **Rate Limiting** - Tiered limits: 100/hr (Free), 10K/hr (Pro), 100K/hr (Team)
- **Stripe Billing** - Automated subscription management
- **Request Logging** - Full API usage analytics

## Quick Start

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run locally
uvicorn app:app --reload
```

### Deploy to Fly.io

```bash
# Make deploy script executable and run
chmod +x deploy.sh
./deploy.sh

# Set Stripe secrets
flyctl secrets set STRIPE_SECRET_KEY=sk_test_...
flyctl secrets set STRIPE_WEBHOOK_SECRET=whsec_...
```

## API Usage

### 1. Get API Key

```bash
curl -X POST https://your-app.fly.dev/signup \
  -H "Content-Type: application/json" \
  -d '{"email": "you@example.com"}'
```

Response:
```json
{
  "api_key": "jf_abc123...",
  "tier": "free",
  "rate_limit": "100/hour"
}
```

### 2. Use the API

```bash
# Format JSON
curl -X POST https://your-app.fly.dev/format \
  -H "X-API-Key: jf_your_api_key" \
  -H "Content-Type: application/json" \
  -d '{"data": "{\"name\":\"Alice\"}"}'

# Validate JSON
curl -X POST https://your-app.fly.dev/validate \
  -H "X-API-Key: jf_your_api_key" \
  -H "Content-Type: application/json" \
  -d '{"data": "{invalid json}"}'

# Transform to YAML
curl -X POST https://your-app.fly.dev/transform \
  -H "X-API-Key: jf_your_api_key" \
  -H "Content-Type: application/json" \
  -d '{"data": {"key": "value"}, "target_format": "yaml"}'
```

### 3. Upgrade Plan

```bash
# Create checkout session
curl -X POST https://your-app.fly.dev/checkout \
  -H "X-API-Key: jf_your_api_key" \
  -H "Content-Type: application/json" \
  -d '{
    "tier": "pro",
    "success_url": "https://your-app.fly.dev/success",
    "cancel_url": "https://your-app.fly.dev/cancel"
  }'
```

## Pricing Tiers

| Tier | Price | Requests/Hour | Features |
|------|-------|---------------|----------|
| Free | $0 | 100 | All operations, email support |
| Pro | $9/mo | 10,000 | Priority support, analytics |
| Team | $29/mo | 100,000 | Multiple keys, dedicated support |

## Environment Variables

| Variable | Description |
|----------|-------------|
| `STRIPE_SECRET_KEY` | Stripe secret key |
| `STRIPE_WEBHOOK_SECRET` | Stripe webhook endpoint secret |
| `DATABASE_URL` | SQLite database path (default: `./json_formatter.db`) |

## Monitoring

Set up UptimeRobot (free tier) to monitor:
- `https://your-app.fly.dev/health` - Health check endpoint

## File Structure

```
.
├── app.py              # Main FastAPI application
├── requirements.txt    # Python dependencies
├── Dockerfile          # Container configuration
├── fly.toml           # Fly.io deployment config
├── deploy.sh          # Deployment script
└── static/
    ├── landing.html   # Marketing landing page
    └── index.html     # App UI
```

## License

MIT
