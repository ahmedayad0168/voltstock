import os
from typing import Optional
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from db.connection import get_db
from schemas import ComponentCreate, ComponentUpdate, RestockBody

app = FastAPI(title="VoltStock API", version="2.3.1", description="Electronics components inventory API")
cors_origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "*").split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=cors_origins, allow_methods=["*"], allow_headers=["*"])


# ---------- Error handling: invalid input -> 400 with clear message ----------
@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=400, content={
        "detail": "Invalid request data",
        "errors": [{"field": str(e["loc"][-1]), "message": e["msg"]} for e in exc.errors()],
    })


# ---------- Endpoints ----------
@app.get("/", tags=["general"])
def home():
    return {"message": "VoltStock API is running", "docs": "/docs"}


@app.get("/components", tags=["components"])
def list_components(
    category: Optional[str] = Query(None, min_length=2, max_length=50),
    search: Optional[str] = Query(None, min_length=2, max_length=100),
    db: Session = Depends(get_db),
    ):
    """List components. Query params: ?category=... &search=..."""
    sql, params = "SELECT * FROM components WHERE 1=1", {}
    if category:
        sql += " AND category = :category"; params["category"] = category
    if search:
        sql += " AND name ILIKE :search"; params["search"] = f"%{search}%"
    rows = db.execute(text(sql + " ORDER BY id"), params).mappings().all()
    return [dict(r) for r in rows]


@app.get("/components/low-stock", tags=["components"])
def low_stock(db: Session = Depends(get_db)):
    """Components with quantity <= 5."""
    rows = db.execute(text("SELECT * FROM components WHERE quantity <= 5 ORDER BY quantity")).mappings().all()
    return [dict(r) for r in rows]


@app.get("/components/{component_id}", tags=["components"])
def get_component(component_id: int, db: Session = Depends(get_db)):
    row = db.execute(text("SELECT * FROM components WHERE id = :id"),
                     {"id": component_id}).mappings().first()
    if row is None:
        raise HTTPException(404, f"Component with id {component_id} not found")
    return dict(row)


@app.get("/stats", tags=["general"])
def stats(db: Session = Depends(get_db)):
    row = db.execute(text("""
        SELECT COUNT(*)                               AS total_components,
               COALESCE(SUM(quantity), 0)             AS total_units,
               COALESCE(SUM(price * quantity), 0)     AS stock_value,
               COUNT(*) FILTER (WHERE quantity <= 5)  AS low_stock_count
        FROM components""")).mappings().first()
    return dict(row)


@app.post("/components", status_code=201, tags=["components"])
def create_component(data: ComponentCreate, db: Session = Depends(get_db)):
    row = db.execute(text("""
        INSERT INTO components (name, category, price, quantity, description)
        VALUES (:name, :category, :price, :quantity, :description)
        RETURNING *"""), data.model_dump()).mappings().first()
    db.commit()
    return dict(row)


@app.post("/components/{component_id}/restock", tags=["components"])
def restock(component_id: int, data: RestockBody, db: Session = Depends(get_db)):
    if db.execute(text("SELECT id FROM components WHERE id = :id"),
                  {"id": component_id}).first() is None:
        raise HTTPException(404, f"Component with id {component_id} not found")
    row = db.execute(text(
        "UPDATE components SET quantity = quantity + :qty WHERE id = :id RETURNING *"),
        {"qty": data.quantity, "id": component_id}).mappings().first()
    db.commit()
    return dict(row)


@app.put("/components/{component_id}", tags=["components"])
def update_component(component_id: int, data: ComponentUpdate, db: Session = Depends(get_db)):
    if db.execute(text("SELECT id FROM components WHERE id = :id"),
                  {"id": component_id}).first() is None:
        raise HTTPException(404, f"Component with id {component_id} not found")
    updates = data.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(400, "No fields provided to update")
    set_clause = ", ".join(f"{field} = :{field}" for field in updates)
    updates["id"] = component_id
    row = db.execute(text(
        f"UPDATE components SET {set_clause} WHERE id = :id RETURNING *"),
        updates).mappings().first()
    db.commit()
    return dict(row)


@app.delete("/components/{component_id}", status_code=204, tags=["components"])
def delete_component(component_id: int, db: Session = Depends(get_db)):
    if db.execute(text("SELECT id FROM components WHERE id = :id"),
                  {"id": component_id}).first() is None:
        raise HTTPException(404, f"Component with id {component_id} not found")
    db.execute(text("DELETE FROM components WHERE id = :id"), {"id": component_id})
    db.commit()