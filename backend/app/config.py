import os, warnings

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./nexus.db")
# Neon/Heroku-style URLs need the psycopg v3 dialect for SQLAlchemy.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgres://"):]
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgresql://"):]
JWT_SECRET = os.getenv("JWT_SECRET", "")
if not JWT_SECRET:
    JWT_SECRET = "dev-only-insecure-secret-change-me"
    warnings.warn("JWT_SECRET not set; using insecure dev default. Set JWT_SECRET in production.")
JWT_TTL_HOURS = int(os.getenv("JWT_TTL_HOURS", "72"))
FRONTEND_DIST = os.getenv("FRONTEND_DIST", "")

# Configurable plans — pricing/limits live here, not in business logic.
PLANS = {
    "free": {"name": "Free Explorer", "price_inr_month": 0, "price_usd_month": 0,
             "max_agents": 3, "max_tasks_month": 20, "features": [
                 "Basic agent registration", "Agent discovery", "Basic collaboration",
                 "Community documentation", "Usage dashboard"]},
    "pro": {"name": "Pro", "price_inr_month": 999, "price_usd_month": 12,
            "max_agents": 25, "max_tasks_month": 500, "features": [
                "Private agents", "Advanced discovery filters", "Detailed execution history",
                "Analytics", "API usage"]},
    "team": {"name": "Team", "price_inr_month": 2999, "price_usd_month": 39,
             "max_agents": 100, "max_tasks_month": 5000, "features": [
                 "Shared workspaces", "Private agent networks", "Organization permissions",
                 "Advanced audit logs", "Usage management"]},
}

def billing_status():
    return {
        "razorpay": {"configured": bool(os.getenv("RAZORPAY_KEY_ID")), "mode": os.getenv("RAZORPAY_MODE", "sandbox")},
        "stripe": {"configured": bool(os.getenv("STRIPE_SECRET_KEY")), "mode": os.getenv("STRIPE_MODE", "sandbox")},
        "note": "Checkout activates only when provider keys are configured; no charges are simulated.",
    }
