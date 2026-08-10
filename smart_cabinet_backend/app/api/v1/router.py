"""API v1 Router - combines all endpoint routers."""

from fastapi import APIRouter

from app.api.v1 import (
    auth, users, devices, orders, audit, dispense, sync, his, reports,
    patients, inventory, websocket, notifications, dual_auth,
)

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(devices.router)
api_router.include_router(orders.router)
api_router.include_router(audit.router)
api_router.include_router(dispense.router)
api_router.include_router(sync.router)
api_router.include_router(his.router)
api_router.include_router(reports.router)
api_router.include_router(patients.router)
api_router.include_router(inventory.router)
api_router.include_router(notifications.router)
api_router.include_router(dual_auth.router)
# WebSocket router is mounted separately in main.py
