from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import BASE_DIR
from db import init_db
from routers import widget, scrape, preview, stripe_webhook, leads, dashboard, admin

app = FastAPI(title="AgentDesk", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(widget.router)
app.include_router(scrape.router)
app.include_router(preview.router)
app.include_router(stripe_webhook.router)
app.include_router(leads.router)
app.include_router(dashboard.router)
app.include_router(admin.router)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.mount("/site", StaticFiles(directory=str(BASE_DIR / "agentdesk-site"), html=True), name="site")


@app.on_event("startup")
def startup():
    init_db()


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/test")
async def test_page():
    from fastapi.responses import FileResponse
    return FileResponse(str(BASE_DIR / "test.html"))


@app.get("/dashboard")
async def dashboard_page():
    from fastapi.responses import FileResponse
    return FileResponse(str(BASE_DIR / "static" / "dashboard.html"))


@app.get("/admin")
async def admin_page():
    from fastapi.responses import FileResponse
    return FileResponse(str(BASE_DIR / "static" / "admin.html"))
