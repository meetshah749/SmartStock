"""Route registration order: static stock analysis paths precede symbol routes."""

from fastapi import APIRouter

from app.api.v1.admin import router as admin_router
from app.api.v1.assistant import router as assistant_router
from app.api.v1.auth import router as auth_router
from app.api.v1.backtesting import router as backtesting_router
from app.api.v1.documents import router as documents_router
from app.api.v1.health import router as health_router
from app.api.v1.market import router as market_router
from app.api.v1.onboarding import router as onboarding_router
from app.api.v1.orders import router as orders_router
from app.api.v1.portfolio import router as portfolio_router
from app.api.v1.research import router as research_router
from app.api.v1.stock_analysis import router as stock_analysis_router
from app.api.v1.stocks import router as stocks_router
from app.api.v1.users import router as users_router
from app.api.v1.wallet import router as wallet_router
from app.api.v1.watchlists import router as watchlists_router
from app.api.v1.workspace import router as workspace_router

api_router = APIRouter()
api_router.include_router(documents_router)
api_router.include_router(health_router)
api_router.include_router(market_router)
api_router.include_router(watchlists_router)
api_router.include_router(research_router)
api_router.include_router(workspace_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(onboarding_router)
api_router.include_router(stock_analysis_router)
api_router.include_router(stocks_router)
api_router.include_router(orders_router)
api_router.include_router(portfolio_router)
api_router.include_router(wallet_router)
api_router.include_router(admin_router)
api_router.include_router(assistant_router)
api_router.include_router(backtesting_router)
