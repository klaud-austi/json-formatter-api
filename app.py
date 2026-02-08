"""
JSON Formatter API - Production Version
A production-ready API for formatting, validating, minifying, and transforming JSON
with API key auth, rate limiting, Stripe billing, and request logging.
"""

import json
import yaml
import csv
import io
import uuid
import hashlib
import hmac
import time
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends, Request, Header, status
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, HTMLResponse, RedirectResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from sqlalchemy import create_engine, Column, String, Integer, DateTime, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
import stripe

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./json_formatter.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database Models
class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, index=True)
    api_key = Column(String, unique=True, index=True)
    tier = Column(String, default="free")  # free, pro, team
    stripe_customer_id = Column(String, nullable=True)
    stripe_subscription_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    requests_this_hour = Column(Integer, default=0)
    rate_limit_reset = Column(DateTime, default=datetime.utcnow)

class RequestLog(Base):
    __tablename__ = "request_logs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    api_key = Column(String, index=True)
    endpoint = Column(String)
    method = Column(String)
    status_code = Column(Integer)
    response_time_ms = Column(Integer)
    ip_address = Column(String)
    user_agent = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)
    error_message = Column(Text, nullable=True)

# Create tables
Base.metadata.create_all(bind=engine)

# Rate limit configuration
TIER_LIMITS = {
    "free": ("100/hour", 100),
    "pro": ("10000/hour", 10000),
    "team": ("100000/hour", 100000)
}

TIER_PRICES = {
    "pro": {"price": 9, "name": "Pro", "stripe_price_id": None},  # To be set
    "team": {"price": 29, "name": "Team", "stripe_price_id": None}
}

# Initialize Stripe (will be configured from env)
stripe.api_key = None

# Limiter setup
limiter = Limiter(key_func=get_remote_address)

# Pydantic models
class JsonInput(BaseModel):
    data: Union[str, Dict, List]

class TransformRequest(BaseModel):
    data: Union[str, Dict, List]
    target_format: str = Field(..., pattern="^(json|yaml|csv)$")

class ApiResponse(BaseModel):
    success: bool
    result: Optional[Any] = None
    error: Optional[str] = None
    rate_limit: Optional[Dict] = None

class CreateUserRequest(BaseModel):
    email: str

class CheckoutRequest(BaseModel):
    tier: str = Field(..., pattern="^(pro|team)$")
    success_url: str
    cancel_url: str

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# API Key validation
async def get_api_key(
    x_api_key: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """Validate API key from header or Authorization bearer token."""
    api_key = x_api_key
    
    if not api_key and authorization:
        if authorization.startswith("Bearer "):
            api_key = authorization[7:]
    
    if not api_key:
        return None
    
    user = db.query(User).filter(User.api_key == api_key).first()
    return user

async def require_api_key(user: Optional[User] = Depends(get_api_key)) -> User:
    """Require a valid API key."""
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key. Get one at /signup"
        )
    return user

# Helper functions
def generate_api_key() -> str:
    """Generate a secure API key."""
    return "jf_" + hashlib.sha256(str(uuid.uuid4()).encode()).hexdigest()[:32]

def parse_input(data: Union[str, Dict, List]) -> Any:
    """Parse input data, handling both string and already-parsed JSON."""
    if isinstance(data, str):
        return json.loads(data)
    return data

def to_csv(data: Any) -> str:
    """Convert simple JSON structures to CSV."""
    output = io.StringIO()
    
    if isinstance(data, dict):
        writer = csv.DictWriter(output, fieldnames=data.keys())
        writer.writeheader()
        writer.writerow(data)
    elif isinstance(data, list) and len(data) > 0:
        if isinstance(data[0], dict):
            fieldnames = set()
            for item in data:
                if isinstance(item, dict):
                    fieldnames.update(item.keys())
            writer = csv.DictWriter(output, fieldnames=sorted(fieldnames))
            writer.writeheader()
            writer.writerows(data)
        else:
            writer = csv.writer(output)
            writer.writerow(["value"])
            for item in data:
                writer.writerow([item])
    else:
        raise ValueError("Cannot convert to CSV: data must be an object or array of objects")
    
    return output.getvalue()

def check_rate_limit(user: User, db: Session) -> tuple[bool, Dict]:
    """Check if user has exceeded rate limit."""
    now = datetime.utcnow()
    
    # Reset counter if hour has passed
    if user.rate_limit_reset and now > user.rate_limit_reset:
        user.requests_this_hour = 0
        user.rate_limit_reset = now + timedelta(hours=1)
        db.commit()
    elif not user.rate_limit_reset:
        user.rate_limit_reset = now + timedelta(hours=1)
        db.commit()
    
    tier_limit = TIER_LIMITS.get(user.tier, TIER_LIMITS["free"])[1]
    remaining = max(0, tier_limit - user.requests_this_hour)
    
    rate_info = {
        "tier": user.tier,
        "limit": tier_limit,
        "remaining": remaining,
        "reset_at": user.rate_limit_reset.isoformat() if user.rate_limit_reset else None
    }
    
    if user.requests_this_hour >= tier_limit:
        return False, rate_info
    
    return True, rate_info

def increment_request_count(user: User, db: Session):
    """Increment user's request counter."""
    user.requests_this_hour += 1
    db.commit()

def log_request(
    db: Session,
    api_key: str,
    endpoint: str,
    method: str,
    status_code: int,
    response_time_ms: int,
    ip_address: str,
    user_agent: str,
    error_message: Optional[str] = None
):
    """Log API request."""
    try:
        log = RequestLog(
            api_key=api_key,
            endpoint=endpoint,
            method=method,
            status_code=status_code,
            response_time_ms=response_time_ms,
            ip_address=ip_address,
            user_agent=user_agent,
            error_message=error_message
        )
        db.add(log)
        db.commit()
    except Exception as e:
        logger.error(f"Failed to log request: {e}")

# Create FastAPI app
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    logger.info("JSON Formatter API starting up...")
    
    # Configure Stripe if key is set
    import os
    stripe_key = os.getenv("STRIPE_SECRET_KEY")
    if stripe_key:
        stripe.api_key = stripe_key
        logger.info("Stripe configured")
    else:
        logger.warning("STRIPE_SECRET_KEY not set - billing disabled")
    
    yield
    
    # Shutdown
    logger.info("JSON Formatter API shutting down...")

app = FastAPI(
    title="JSON Formatter API",
    description="Production-ready JSON formatting, validation, and transformation API",
    version="2.0.0",
    lifespan=lifespan
)

# Add limiter to app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Middleware for request logging
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    
    # Get client info
    client_host = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")
    
    response = await call_next(request)
    
    # Calculate response time
    response_time = int((time.time() - start_time) * 1000)
    
    # Log to console
    logger.info(f"{request.method} {request.url.path} - {response.status_code} - {response_time}ms")
    
    # Log to database if it's an API endpoint
    if request.url.path.startswith(("/format", "/validate", "/minify", "/transform")):
        db = SessionLocal()
        try:
            api_key = request.headers.get("x-api-key", "anonymous")
            if request.headers.get("authorization", "").startswith("Bearer "):
                api_key = request.headers.get("authorization")[7:]
            
            log_request(
                db=db,
                api_key=api_key,
                endpoint=request.url.path,
                method=request.method,
                status_code=response.status_code,
                response_time_ms=response_time,
                ip_address=client_host,
                user_agent=user_agent
            )
        finally:
            db.close()
    
    return response

# API Endpoints
@app.get("/", response_class=HTMLResponse)
async def landing_page():
    """Serve the landing page."""
    with open("static/landing.html", "r") as f:
        return HTMLResponse(content=f.read())

@app.get("/app", response_class=HTMLResponse)
async def app_page():
    """Serve the app UI."""
    with open("static/index.html", "r") as f:
        return HTMLResponse(content=f.read())

@app.post("/signup", response_model=Dict)
async def create_user(request: CreateUserRequest, db: Session = Depends(get_db)):
    """Create a new user with a free API key."""
    # Check if email already exists
    existing = db.query(User).filter(User.email == request.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create new user
    api_key = generate_api_key()
    user = User(
        email=request.email,
        api_key=api_key,
        tier="free",
        rate_limit_reset=datetime.utcnow() + timedelta(hours=1)
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    logger.info(f"New user created: {request.email}")
    
    return {
        "api_key": api_key,
        "tier": "free",
        "rate_limit": TIER_LIMITS["free"][0],
        "message": "Save this API key - it won't be shown again!"
    }

@app.get("/account")
async def get_account(user: User = Depends(require_api_key), db: Session = Depends(get_db)):
    """Get account information."""
    tier_limit = TIER_LIMITS.get(user.tier, TIER_LIMITS["free"])
    
    return {
        "email": user.email,
        "tier": user.tier,
        "rate_limit": tier_limit[0],
        "requests_this_hour": user.requests_this_hour,
        "rate_limit_reset": user.rate_limit_reset.isoformat() if user.rate_limit_reset else None,
        "created_at": user.created_at.isoformat()
    }

@app.post("/checkout")
async def create_checkout(
    request: CheckoutRequest,
    user: User = Depends(require_api_key)
):
    """Create a Stripe checkout session for upgrading."""
    if not stripe.api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Billing not configured"
        )
    
    # Create Stripe customer if needed
    if not user.stripe_customer_id:
        customer = stripe.Customer.create(email=user.email)
        user.stripe_customer_id = customer.id
    
    # Create checkout session
    try:
        session = stripe.checkout.Session.create(
            customer=user.stripe_customer_id,
            payment_method_types=["card"],
            line_items=[{
                "price_data": {
                    "currency": "usd",
                    "product_data": {
                        "name": f"JSON Formatter {TIER_PRICES[request.tier]['name']}",
                        "description": f"{TIER_LIMITS[request.tier][1]:,} requests/hour"
                    },
                    "unit_amount": TIER_PRICES[request.tier]["price"] * 100,
                    "recurring": {"interval": "month"}
                },
                "quantity": 1
            }],
            mode="subscription",
            success_url=request.success_url,
            cancel_url=request.cancel_url,
            metadata={"user_id": user.id, "tier": request.tier}
        )
        
        return {"checkout_url": session.url}
    except Exception as e:
        logger.error(f"Stripe checkout error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create checkout session"
        )

@app.post("/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    """Handle Stripe webhooks."""
    import os
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET")
    
    if not webhook_secret:
        raise HTTPException(status_code=400, detail="Webhook not configured")
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, webhook_secret
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")
    
    # Handle subscription events
    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        user_id = session["metadata"]["user_id"]
        tier = session["metadata"]["tier"]
        
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.tier = tier
            user.stripe_subscription_id = session["subscription"]
            db.commit()
            logger.info(f"User {user.email} upgraded to {tier}")
    
    elif event["type"] == "customer.subscription.deleted":
        subscription = event["data"]["object"]
        user = db.query(User).filter(
            User.stripe_subscription_id == subscription["id"]
        ).first()
        if user:
            user.tier = "free"
            user.stripe_subscription_id = None
            db.commit()
            logger.info(f"User {user.email} downgraded to free")
    
    return {"status": "success"}

# Core API endpoints with rate limiting
@app.post("/format", response_model=ApiResponse)
async def format_json(
    input_data: JsonInput,
    user: User = Depends(require_api_key),
    db: Session = Depends(get_db)
):
    """Take raw JSON and return formatted/prettified JSON."""
    allowed, rate_info = check_rate_limit(user, db)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded"
        )
    
    try:
        parsed = parse_input(input_data.data)
        formatted = json.dumps(parsed, indent=2, ensure_ascii=False, sort_keys=True)
        increment_request_count(user, db)
        return ApiResponse(success=True, result=formatted, rate_limit=rate_info)
    except json.JSONDecodeError as e:
        return ApiResponse(success=False, error=f"Invalid JSON: {str(e)}", rate_limit=rate_info)
    except Exception as e:
        return ApiResponse(success=False, error=str(e), rate_limit=rate_info)

@app.post("/validate", response_model=ApiResponse)
async def validate_json(
    input_data: JsonInput,
    user: User = Depends(require_api_key),
    db: Session = Depends(get_db)
):
    """Validate JSON and return any validation errors."""
    allowed, rate_info = check_rate_limit(user, db)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded"
        )
    
    try:
        parse_input(input_data.data)
        increment_request_count(user, db)
        return ApiResponse(success=True, result="Valid JSON", rate_limit=rate_info)
    except json.JSONDecodeError as e:
        return ApiResponse(
            success=False,
            error=f"Invalid JSON: {str(e)}. Line {e.lineno}, Column {e.colno}: {e.msg}",
            rate_limit=rate_info
        )
    except Exception as e:
        return ApiResponse(success=False, error=str(e), rate_limit=rate_info)

@app.post("/minify", response_model=ApiResponse)
async def minify_json(
    input_data: JsonInput,
    user: User = Depends(require_api_key),
    db: Session = Depends(get_db)
):
    """Return compact single-line JSON."""
    allowed, rate_info = check_rate_limit(user, db)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded"
        )
    
    try:
        parsed = parse_input(input_data.data)
        minified = json.dumps(parsed, separators=(',', ':'), ensure_ascii=False)
        increment_request_count(user, db)
        return ApiResponse(success=True, result=minified, rate_limit=rate_info)
    except json.JSONDecodeError as e:
        return ApiResponse(success=False, error=f"Invalid JSON: {str(e)}", rate_limit=rate_info)
    except Exception as e:
        return ApiResponse(success=False, error=str(e), rate_limit=rate_info)

@app.post("/transform", response_model=ApiResponse)
async def transform_data(
    request: TransformRequest,
    user: User = Depends(require_api_key),
    db: Session = Depends(get_db)
):
    """Convert between JSON and other formats (YAML, CSV)."""
    allowed, rate_info = check_rate_limit(user, db)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded"
        )
    
    try:
        parsed = parse_input(request.data)
        target = request.target_format.lower()
        
        if target == "json":
            result = json.dumps(parsed, indent=2, ensure_ascii=False, sort_keys=True)
        elif target == "yaml":
            result = yaml.dump(parsed, allow_unicode=True, sort_keys=True, default_flow_style=False)
        elif target == "csv":
            result = to_csv(parsed)
        else:
            raise ValueError(f"Unsupported target format: {target}")
        
        increment_request_count(user, db)
        return ApiResponse(success=True, result=result, rate_limit=rate_info)
    except json.JSONDecodeError as e:
        return ApiResponse(success=False, error=f"Invalid JSON input: {str(e)}", rate_limit=rate_info)
    except Exception as e:
        return ApiResponse(success=False, error=str(e), rate_limit=rate_info)

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
