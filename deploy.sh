#!/bin/bash

# JSON Formatter API Deployment Script

echo "🚀 Deploying JSON Formatter API to Fly.io"

# Check if flyctl is installed
if ! command -v flyctl &> /dev/null; then
    echo "Installing flyctl..."
    curl -L https://fly.io/install.sh | sh
    export PATH="$HOME/.fly/bin:$PATH"
fi

# Login to Fly.io if not already logged in
echo "Checking Fly.io authentication..."
flyctl auth whoami || flyctl auth login

# Create app if it doesn't exist
echo "Creating app if needed..."
flyctl apps create json-formatter-api --org personal 2>/dev/null || true

# Create volume for persistent database
echo "Setting up persistent storage..."
flyctl volumes create data --app json-formatter-api --size 1 --region iad 2>/dev/null || echo "Volume already exists"

# Set secrets (you'll need to add these)
echo ""
echo "⚠️  IMPORTANT: Set your Stripe secrets with:"
echo "  flyctl secrets set STRIPE_SECRET_KEY=sk_test_... STRIPE_WEBHOOK_SECRET=whsec_..."
echo ""

# Deploy
echo "Deploying..."
flyctl deploy

echo ""
echo "✅ Deployment complete!"
echo ""
echo "Your app is live at: https://json-formatter-api.fly.dev"
echo ""
echo "Next steps:"
echo "1. Set up Stripe secrets (see above)"
echo "2. Set up UptimeRobot monitoring at: https://uptimerobot.com"
echo "3. Add your domain in Fly.io dashboard if needed"
