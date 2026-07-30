from fastapi import APIRouter

from app.api.v1 import assets, audit, auth, findings, projects, re_workspace, reports, retest, scan_jobs, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(projects.router)
api_router.include_router(assets.router)
api_router.include_router(scan_jobs.router)
api_router.include_router(findings.router)
api_router.include_router(re_workspace.router)
api_router.include_router(reports.router)
api_router.include_router(retest.router)
api_router.include_router(audit.router)
