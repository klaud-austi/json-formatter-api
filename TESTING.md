# JSON Formatter API - Testing Guide

## Quick Test After Deployment

Replace `YOUR_URL` with your Railway app URL (e.g., `jsonformatter-api-production.up.railway.app`)

### 1. Health Check
```bash
curl https://YOUR_URL/health
```
Expected: `{"status":"healthy","timestamp":"..."}`

### 2. Landing Page
Open in browser: `https://YOUR_URL/`

### 3. Web App UI
Open in browser: `https://YOUR_URL/app`

### 4. Create Account & Get API Key
```bash
curl -X POST https://YOUR_URL/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com"}'
```
Expected: `{"api_key":"jf_...","tier":"free",...}`

### 5. Format JSON
```bash
curl -X POST https://YOUR_URL/format \
  -H "X-API-Key: YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"data":"{\"name\":\"Alice\",\"age\":30}"}'
```

### 6. Validate JSON
```bash
curl -X POST https://YOUR_URL/validate \
  -H "X-API-Key: YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"data":"{\"test\":true}"}'
```

### 7. Minify JSON
```bash
curl -X POST https://YOUR_URL/minify \
  -H "X-API-Key: YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"data":"{\"a\": 1, \"b\": 2}"}'
```

### 8. Transform to YAML
```bash
curl -X POST https://YOUR_URL/transform \
  -H "X-API-Key: YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"data":"{\"users\":[{\"id\":1}]}","target_format":"yaml"}'
```

### 9. Transform to CSV
```bash
curl -X POST https://YOUR_URL/transform \
  -H "X-API-Key: YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"data":"[{\"name\":\"Alice\"},{\"name\":\"Bob\"}]","target_format":"csv"}'
```

### 10. Check Account
```bash
curl https://YOUR_URL/account \
  -H "X-API-Key: YOUR_API_KEY"
```

## API Documentation

Visit: `https://YOUR_URL/docs` for interactive Swagger UI

## Rate Limits

- Free tier: 100 requests/hour
- Pro tier: 10,000 requests/hour  
- Team tier: 100,000 requests/hour

## Response Format

All endpoints return:
```json
{
  "success": true|false,
  "result": "...",
  "error": "..."|null,
  "rate_limit": {
    "tier": "free",
    "limit": 100,
    "remaining": 95,
    "reset_at": "..."
  }
}
```
