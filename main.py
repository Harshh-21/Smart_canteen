from datetime import date, timedelta
from pathlib import Path
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.database import Base, engine, get_db, SessionLocal
from app import models
from app.schemas import *
from app.forecast import train_and_predict
from app.auth import (
    SESSION_COOKIE,
    create_session,
    hash_password,
    hash_session_token,
    resolve_session_user,
    verify_password,
)

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Smart Canteen Food-Waste Planner", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8000", "http://localhost:8000"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

static_dir = Path(__file__).resolve().parent.parent / "static"
PUBLIC_PATHS = {
    "/health",
    "/login",
    "/register",
    "/styles.css",
    "/app.js",
    "/auth.css",
    "/auth.js",
    "/api/v1/auth/register",
    "/api/v1/auth/login",
    "/api/v1/auth/logout",
    "/api/v1/auth/me",
    "/docs",
    "/openapi.json",
    "/redoc",
}


@app.middleware("http")
async def protect_application(request: Request, call_next):
    path = request.url.path
    if path not in PUBLIC_PATHS and path not in {"/", "/index.html"}:
        if path.startswith("/api/v1/"):
            db = SessionLocal()
            try:
                user = resolve_session_user(
                    db, request.cookies.get(SESSION_COOKIE)
                )
            finally:
                db.close()
            if user is None:
                return JSONResponse(
                    status_code=401, content={"detail": "Authentication required"}
                )
    elif path in {"/", "/index.html"}:
        db = SessionLocal()
        try:
            user = resolve_session_user(db, request.cookies.get(SESSION_COOKIE))
        finally:
            db.close()
        if user is None:
            return RedirectResponse("/login", status_code=303)
    return await call_next(request)


@app.get("/health")
def health():
    return {"status": "ok", "database": "sqlite"}


@app.get("/login", include_in_schema=False)
def login_page():
    return FileResponse(static_dir / "login.html")


@app.get("/register", include_in_schema=False)
def register_page():
    return FileResponse(static_dir / "register.html")


def public_user(user: models.User) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "username": user.username,
    }


@app.post("/api/v1/auth/register", status_code=201)
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(
        or_(
            models.User.email == payload.email,
            models.User.username == payload.username,
        )
    ).first()
    if existing:
        raise HTTPException(
            409, "An account with this email address or username already exists"
        )
    user = models.User(
        full_name=payload.full_name,
        email=payload.email,
        username=payload.username,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            409, "An account with this email address or username already exists"
        ) from error
    db.refresh(user)
    return public_user(user)


@app.post("/api/v1/auth/login")
def login(
    payload: LoginIn,
    response: Response,
    db: Session = Depends(get_db),
):
    identifier = payload.identifier.strip().lower()
    user = db.query(models.User).filter(
        or_(
            models.User.email == identifier,
            models.User.username == identifier,
        )
    ).first()
    if user is None or not verify_password(
        payload.password, user.password_hash if user else ""
    ):
        raise HTTPException(401, "Invalid email/username or password")
    token, _, max_age = create_session(db, user.id, payload.remember_me)
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        max_age=max_age,
        httponly=True,
        samesite="lax",
        secure=False,
        path="/",
    )
    return {"user": public_user(user)}


@app.get("/api/v1/auth/me")
def current_user(request: Request, db: Session = Depends(get_db)):
    user = resolve_session_user(db, request.cookies.get(SESSION_COOKIE))
    if user is None:
        raise HTTPException(401, "Authentication required")
    return public_user(user)


@app.post("/api/v1/auth/logout", status_code=204)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        session = db.get(models.UserSession, hash_session_token(token))
        if session:
            db.delete(session)
            db.commit()
    response.delete_cookie(
        key=SESSION_COOKIE, httponly=True, samesite="lax", secure=False, path="/"
    )
    response.status_code = 204
    return response


@app.get("/api/v1/menu-items", response_model=list[MenuItemOut])
def list_items(db: Session = Depends(get_db), search: str | None = None):
    q = db.query(models.MenuItem)
    if search:
        q = q.filter(models.MenuItem.name.ilike(f"%{search}%"))
    return q.order_by(models.MenuItem.name).all()


@app.post("/api/v1/menu-items", response_model=MenuItemOut, status_code=201)
def create_item(payload: MenuItemIn, db: Session = Depends(get_db)):
    if db.query(models.MenuItem).filter_by(name=payload.name).first():
        raise HTTPException(409, "A menu item with this name already exists")
    item = models.MenuItem(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/v1/menu-items/{item_id}", response_model=MenuItemOut)
def get_item(item_id: int, db: Session = Depends(get_db)):
    item = db.get(models.MenuItem, item_id)
    if not item:
        raise HTTPException(404, "Menu item not found")
    return item


@app.patch("/api/v1/menu-items/{item_id}", response_model=MenuItemOut)
def update_item(item_id: int, payload: MenuItemIn, db: Session = Depends(get_db)):
    item = db.get(models.MenuItem, item_id)
    if not item:
        raise HTTPException(404, "Menu item not found")
    duplicate = db.query(models.MenuItem).filter(
        models.MenuItem.name == payload.name,
        models.MenuItem.id != item_id,
    ).first()
    if duplicate:
        raise HTTPException(409, "A menu item with this name already exists")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@app.delete("/api/v1/menu-items/{item_id}", status_code=204)
def delete_item(item_id: int, db: Session = Depends(get_db)):
    item = db.get(models.MenuItem, item_id)
    if not item:
        raise HTTPException(404, "Menu item not found")
    has_records = (
        db.query(models.SalesRecord).filter_by(menu_item_id=item_id).first()
        or db.query(models.ProductionRecord).filter_by(menu_item_id=item_id).first()
        or db.query(models.WasteRecord).filter_by(menu_item_id=item_id).first()
    )
    if has_records:
        raise HTTPException(409, "Menu item has operational records and cannot be deleted")
    db.delete(item)
    db.commit()
    return None


def ensure_item(db: Session, item_id: int):
    if not db.get(models.MenuItem, item_id):
        raise HTTPException(404, "Menu item not found")


@app.post("/api/v1/sales", response_model=SalesOut, status_code=201)
def add_sale(payload: SalesIn, db: Session = Depends(get_db)):
    ensure_item(db, payload.menu_item_id)
    row = models.SalesRecord(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@app.get("/api/v1/sales", response_model=list[SalesOut])
def list_sales(menu_item_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(models.SalesRecord)
    if menu_item_id:
        q = q.filter_by(menu_item_id=menu_item_id)
    return q.order_by(models.SalesRecord.record_date.desc()).limit(500).all()


@app.post("/api/v1/production", response_model=ProductionOut, status_code=201)
def add_production(payload: ProductionIn, db: Session = Depends(get_db)):
    ensure_item(db, payload.menu_item_id)
    row = models.ProductionRecord(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@app.get("/api/v1/production", response_model=list[ProductionOut])
def list_production(menu_item_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(models.ProductionRecord)
    if menu_item_id:
        q = q.filter_by(menu_item_id=menu_item_id)
    return q.order_by(models.ProductionRecord.record_date.desc()).limit(500).all()


@app.post("/api/v1/waste", response_model=WasteOut, status_code=201)
def add_waste(payload: WasteIn, db: Session = Depends(get_db)):
    ensure_item(db, payload.menu_item_id)
    row = models.WasteRecord(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@app.get("/api/v1/waste", response_model=list[WasteOut])
def list_waste(menu_item_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(models.WasteRecord)
    if menu_item_id:
        q = q.filter_by(menu_item_id=menu_item_id)
    return q.order_by(models.WasteRecord.record_date.desc()).limit(500).all()


@app.post("/api/v1/forecasts/train")
def train_forecasts(db: Session = Depends(get_db)):
    items = db.query(models.MenuItem).filter_by(active=True).all()
    if not items:
        return {"trained": 0, "results": []}
    results = [train_and_predict(db, item.id) for item in items]
    return {"trained": len(results), "results": results}


@app.get("/api/v1/forecasts")
def list_forecasts(db: Session = Depends(get_db)):
    runs = db.query(models.ForecastRun).order_by(models.ForecastRun.generated_at.desc()).all()
    return [
        {"id": r.id, "menu_item_id": r.menu_item_id, "model_name": r.model_name,
         "mae": r.mae, "rmse": r.rmse, "generated_at": r.generated_at.isoformat()}
        for r in runs
    ]


@app.get("/api/v1/forecasts/{item_id}")
def get_forecast(item_id: int, db: Session = Depends(get_db)):
    ensure_item(db, item_id)
    run = db.query(models.ForecastRun).filter_by(menu_item_id=item_id).order_by(models.ForecastRun.generated_at.desc()).first()
    if not run:
        return {"forecasted": False, "reason": "Not trained"}
    preds = db.query(models.ForecastPrediction).filter_by(forecast_run_id=run.id).order_by(models.ForecastPrediction.target_date).all()
    return {
        "forecasted": True,
        "model_name": run.model_name,
        "mae": run.mae,
        "rmse": run.rmse,
        "predictions": [
            {"target_date": p.target_date.isoformat(), "predicted_quantity": p.predicted_quantity,
             "lower_bound": p.lower_bound, "upper_bound": p.upper_bound, "status": p.status}
            for p in preds
        ],
    }


@app.get("/api/v1/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    today = date.today()
    month_start = today.replace(day=1)
    waste = db.query(func.coalesce(func.sum(models.WasteRecord.quantity_wasted), 0)).filter(models.WasteRecord.record_date >= month_start).scalar()
    sales = db.query(func.coalesce(func.sum(models.SalesRecord.quantity_sold), 0)).filter(models.SalesRecord.record_date >= month_start).scalar()
    production = db.query(func.coalesce(func.sum(models.ProductionRecord.quantity_prepared), 0)).filter(models.ProductionRecord.record_date >= month_start).scalar()
    waste_items = db.query(models.MenuItem.name, func.sum(models.WasteRecord.quantity_wasted)).join(
        models.WasteRecord, models.WasteRecord.menu_item_id == models.MenuItem.id
    ).filter(models.WasteRecord.record_date >= month_start).group_by(models.MenuItem.name).order_by(func.sum(models.WasteRecord.quantity_wasted).desc()).limit(5).all()
    return {
        "period_start": month_start.isoformat(),
        "waste_quantity": float(waste),
        "sales_quantity": float(sales),
        "prepared_quantity": float(production),
        "top_waste_items": [{"name": name, "quantity": float(quantity)} for name, quantity in waste_items],
    }


@app.get("/api/v1/dashboard/trends")
def dashboard_trends(db: Session = Depends(get_db)):
    start = date.today() - timedelta(days=30)
    sales = db.query(models.SalesRecord.record_date, func.sum(models.SalesRecord.quantity_sold)).filter(models.SalesRecord.record_date >= start).group_by(models.SalesRecord.record_date).all()
    waste = db.query(models.WasteRecord.record_date, func.sum(models.WasteRecord.quantity_wasted)).filter(models.WasteRecord.record_date >= start).group_by(models.WasteRecord.record_date).all()
    sales_map = {d.isoformat(): float(v) for d, v in sales}
    waste_map = {d.isoformat(): float(v) for d, v in waste}
    points = []
    for i in range(31):
        d = (start + timedelta(days=i)).isoformat()
        points.append({"date": d, "sales": sales_map.get(d, 0), "waste": waste_map.get(d, 0)})
    return {"points": points}


app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
