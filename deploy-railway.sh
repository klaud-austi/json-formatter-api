#!/bin/bash
# JSON Formatter API - Railway Deployment Helper
# Run this script after setting up your Railway account

set -e

echo "🚀 JSON Formatter API - Railway Deployment"
echo "============================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check prerequisites
check_command() {
    if ! command -v "$1" &> /dev/null; then
        echo -e "${RED}❌ $1 is not installed${NC}"
        return 1
    fi
    echo -e "${GREEN}✅ $1 found${NC}"
    return 0
}

echo "Checking prerequisites..."
check_command git || { echo "Install git first"; exit 1; }
check_command python3 || { echo "Install python3 first"; exit 1; }

# Check for Railway CLI
if ! command -v railway &> /dev/null; then
    echo -e "${YELLOW}⚠️  Railway CLI not found. Installing...${NC}"
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        curl -fsSL https://railway.app/install.sh | sh
        export PATH="$HOME/.railway/bin:$PATH"
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        brew install railway
    else
        npm install -g @railway/cli
    fi
fi

echo ""
echo "Step 1: Login to Railway"
echo "------------------------"
echo "A browser window will open for authentication..."
railway login

echo ""
echo "Step 2: Initialize Project"
echo "-------------------------"
cd "$(dirname "$0")"

# Check if already initialized
if [ -f ".railway/config.json" ]; then
    echo -e "${YELLOW}Project already initialized. Using existing config.${NC}"
else
    echo "Creating new Railway project..."
    railway init
fi

echo ""
echo "Step 3: Deploy Application"
echo "-------------------------"
echo "Deploying to Railway..."
railway up

echo ""
echo "Step 4: Get Deployment URL"
echo "-------------------------"
DEPLOY_URL=$(railway domain)
if [ -z "$DEPLOY_URL" ]; then
    echo -e "${YELLOW}⚠️  Could not get domain automatically.${NC}"
    echo "Check Railway dashboard for your URL."
else
    echo -e "${GREEN}✅ App deployed to: https://$DEPLOY_URL${NC}"
fi

echo ""
echo "Step 5: Health Check"
echo "-------------------"
if [ -n "$DEPLOY_URL" ]; then
    echo "Testing health endpoint..."
    sleep 5
    HEALTH_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "https://$DEPLOY_URL/health" || echo "000")
    if [ "$HEALTH_STATUS" = "200" ]; then
        echo -e "${GREEN}✅ Health check passed!${NC}"
    else
        echo -e "${YELLOW}⚠️  Health check returned status $HEALTH_STATUS${NC}"
        echo "The app may still be starting up. Check again in 30 seconds."
    fi
fi

echo ""
echo "============================================"
echo -e "${GREEN}🎉 Deployment Complete!${NC}"
echo "============================================"
echo ""
if [ -n "$DEPLOY_URL" ]; then
    echo "Your API is live at:"
    echo "  🌐 https://$DEPLOY_URL"
    echo "  📊 Health: https://$DEPLOY_URL/health"
    echo "  📝 API Docs: https://$DEPLOY_URL/docs"
    echo ""
fi
echo "Next steps:"
echo "  1. Test the API with the commands in TESTING.md"
echo "  2. Set up Stripe billing (optional):"
echo "     railway variables set STRIPE_SECRET_KEY=sk_live_..."
echo "     railway variables set STRIPE_WEBHOOK_SECRET=whsec_..."
echo "  3. Set up monitoring at https://uptimerobot.com"
echo ""
echo "To deploy updates:"
echo "  railway up"
echo ""
