from fastapi import APIRouter
from app.api.v1.endpoints import audit, auth, events, health, payments, simulation, users

api_v1_router = APIRouter()

api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_v1_router.include_router(users.router, prefix="/users", tags=["Users"])
api_v1_router.include_router(events.router)
api_v1_router.include_router(payments.router)
api_v1_router.include_router(audit.router)
api_v1_router.include_router(simulation.router)
