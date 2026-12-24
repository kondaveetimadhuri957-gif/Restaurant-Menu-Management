from datetime import date, datetime
from typing import Optional, List

from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import (
    create_engine, Column, Integer, String, Float, Date, Text, ForeignKey,
    DateTime
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship, Session

# ------------------------------------------------------------
# FastAPI application
# ------------------------------------------------------------
app = FastAPI(
    title="Restaurant Menu, Booking and Food Ordering API",
    description="Manage menu items, reserve restaurant tables and place food orders.",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict to your frontend domain before production use.
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------------------------------------------------------
# Database setup
# Render: set DATABASE_URL to a persistent PostgreSQL URL for production.
# Local default uses SQLite and creates restaurant.db in this folder.
# ------------------------------------------------------------
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./restaurant.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine_options = {}
if DATABASE_URL.startswith("sqlite"):
    engine_options["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_options)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ------------------------------------------------------------
# Database tables
# ------------------------------------------------------------
class MenuItemDB(Base):
    __tablename__ = "menu_items"

    id = Column(Integer, primary_key=True, index=True)
    item_name = Column(String(120), nullable=False, index=True)
    category = Column(String(80), nullable=False)
    cuisine = Column(String(80), nullable=False)
    food_type = Column(String(30), nullable=False)
    description = Column(Text, default="")
    price = Column(Float, nullable=False)
    preparation_time = Column(Integer, nullable=False)
    spice_level = Column(String(30), default="Medium")
    availability = Column(String(30), default="Available", nullable=False)
    restaurant_name = Column(String(120), default="Restaurant")


class BookingDB(Base):
    __tablename__ = "table_bookings"

    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String(100), nullable=False)
    phone = Column(String(25), nullable=False)
    email = Column(String(150), default="")
    booking_date = Column(Date, nullable=False, index=True)
    booking_time = Column(String(5), nullable=False)
    guests = Column(Integer, nullable=False)
    special_request = Column(Text, default="")
    status = Column(String(20), default="Confirmed", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class OrderDB(Base):
    __tablename__ = "food_orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String(100), nullable=False)
    phone = Column(String(25), nullable=False)
    email = Column(String(150), default="")
    order_type = Column(String(30), default="Dine In", nullable=False)
    table_number = Column(String(20), default="")
    delivery_address = Column(Text, default="")
    special_instructions = Column(Text, default="")
    total_amount = Column(Float, nullable=False)
    status = Column(String(30), default="Placed", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    items = relationship("OrderItemDB", back_populates="order", cascade="all, delete-orphan")


class OrderItemDB(Base):
    __tablename__ = "food_order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("food_orders.id"), nullable=False)
    menu_item_id = Column(Integer, nullable=False)
    item_name = Column(String(120), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    subtotal = Column(Float, nullable=False)
    order = relationship("OrderDB", back_populates="items")


Base.metadata.create_all(bind=engine)

# ------------------------------------------------------------
# Request schemas
# ------------------------------------------------------------
class MenuItemCreate(BaseModel):
    item_name: str = Field(min_length=1, max_length=120)
    category: str
    cuisine: str
    food_type: str
    description: str = ""
    price: float = Field(gt=0)
    preparation_time: int = Field(gt=0)
    spice_level: str = "Medium"
    availability: str = "Available"
    restaurant_name: str = "Restaurant"


class BookingCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=7, max_length=25)
    email: str = Field(default="", max_length=150)
    booking_date: date
    booking_time: str
    guests: int = Field(ge=1, le=20)
    special_request: str = Field(default="", max_length=1000)

    @field_validator("customer_name", "phone")
    @classmethod
    def strip_required(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank")
        return value

    @field_validator("booking_date")
    @classmethod
    def date_not_in_past(cls, value: date) -> date:
        if value < date.today():
            raise ValueError("Booking date cannot be in the past")
        return value

    @field_validator("booking_time")
    @classmethod
    def check_time(cls, value: str) -> str:
        try:
            datetime.strptime(value, "%H:%M")
        except ValueError:
            raise ValueError("Booking time must use HH:MM format")
        return value


class OrderLineCreate(BaseModel):
    menu_item_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=50)


class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=7, max_length=25)
    email: str = Field(default="", max_length=150)
    order_type: str = Field(default="Dine In")  # Dine In, Takeaway, Delivery
    table_number: str = ""
    delivery_address: str = ""
    special_instructions: str = Field(default="", max_length=1000)
    items: List[OrderLineCreate] = Field(min_length=1)

    @field_validator("customer_name", "phone")
    @classmethod
    def strip_order_required(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank")
        return value

    @field_validator("order_type")
    @classmethod
    def valid_order_type(cls, value: str) -> str:
        allowed = {"dine in": "Dine In", "takeaway": "Takeaway", "delivery": "Delivery"}
        key = value.strip().lower()
        if key not in allowed:
            raise ValueError("order_type must be Dine In, Takeaway or Delivery")
        return allowed[key]

    @field_validator("delivery_address")
    @classmethod
    def delivery_address_required(cls, value: str, info):
        # The cross-field check is performed in create_order for clear API errors.
        return value.strip()


# ------------------------------------------------------------
# Response helpers
# ------------------------------------------------------------
def menu_to_dict(row: MenuItemDB):
    return {
        "id": row.id,
        "item_name": row.item_name,
        "category": row.category,
        "cuisine": row.cuisine,
        "food_type": row.food_type,
        "description": row.description or "",
        "price": row.price,
        "preparation_time": row.preparation_time,
        "spice_level": row.spice_level,
        "availability": row.availability,
        "restaurant_name": row.restaurant_name,
    }


def booking_to_dict(row: BookingDB):
    return {
        "id": row.id,
        "customer_name": row.customer_name,
        "phone": row.phone,
        "email": row.email,
        "booking_date": row.booking_date.isoformat(),
        "booking_time": row.booking_time,
        "guests": row.guests,
        "special_request": row.special_request,
        "status": row.status,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def order_to_dict(row: OrderDB):
    return {
        "id": row.id,
        "customer_name": row.customer_name,
        "phone": row.phone,
        "email": row.email,
        "order_type": row.order_type,
        "table_number": row.table_number,
        "delivery_address": row.delivery_address,
        "special_instructions": row.special_instructions,
        "items": [
            {
                "menu_item_id": item.menu_item_id,
                "item_name": item.item_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "subtotal": item.subtotal,
            }
            for item in row.items
        ],
        "total_amount": row.total_amount,
        "status": row.status,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


# ------------------------------------------------------------
# General endpoints
# ------------------------------------------------------------
@app.get("/")
def home():
    return {"message": "Restaurant Menu, Booking and Food Ordering API is running"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


# ------------------------------------------------------------
# Menu CRUD endpoints (persistent database)
# ------------------------------------------------------------
@app.get("/menu")
def get_menu(db: Session = Depends(get_db)):
    rows = db.query(MenuItemDB).order_by(MenuItemDB.id).all()
    return [menu_to_dict(row) for row in rows]


@app.post("/menu", status_code=201)
def add_menu_item(item: MenuItemCreate, db: Session = Depends(get_db)):
    row = MenuItemDB(**item.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return menu_to_dict(row)


@app.get("/menu/{item_id}")
def get_menu_item(item_id: int, db: Session = Depends(get_db)):
    row = db.query(MenuItemDB).filter(MenuItemDB.id == item_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Item not found")
    return menu_to_dict(row)


@app.get("/menu/filter")
def filter_menu(
    category: Optional[str] = Query(default=None),
    food_type: Optional[str] = Query(default=None),
    cuisine: Optional[str] = Query(default=None),
    availability: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(MenuItemDB)
    if category:
        query = query.filter(MenuItemDB.category.ilike(category))
    if food_type:
        query = query.filter(MenuItemDB.food_type.ilike(food_type))
    if cuisine:
        query = query.filter(MenuItemDB.cuisine.ilike(cuisine))
    if availability:
        query = query.filter(MenuItemDB.availability.ilike(availability))
    return [menu_to_dict(row) for row in query.order_by(MenuItemDB.id).all()]


@app.put("/menu/{item_id}")
def update_menu_item(item_id: int, item: MenuItemCreate, db: Session = Depends(get_db)):
    row = db.query(MenuItemDB).filter(MenuItemDB.id == item_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Item not found")
    for key, value in item.model_dump().items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return menu_to_dict(row)


@app.delete("/menu/{item_id}")
def delete_menu_item(item_id: int, db: Session = Depends(get_db)):
    row = db.query(MenuItemDB).filter(MenuItemDB.id == item_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Item not found")
    deleted = menu_to_dict(row)
    db.delete(row)
    db.commit()
    return {"message": "Menu item deleted successfully", "item": deleted}


# ------------------------------------------------------------
# Table booking endpoints
# ------------------------------------------------------------
@app.post("/bookings", status_code=201)
def create_booking(booking: BookingCreate, db: Session = Depends(get_db)):
    row = BookingDB(**booking.model_dump(), status="Confirmed")
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"message": "Table booking created successfully", "booking": booking_to_dict(row)}


@app.get("/bookings")
def get_bookings(booking_date: Optional[date] = None, db: Session = Depends(get_db)):
    query = db.query(BookingDB)
    if booking_date:
        query = query.filter(BookingDB.booking_date == booking_date)
    rows = query.order_by(BookingDB.booking_date, BookingDB.booking_time).all()
    return [booking_to_dict(row) for row in rows]


@app.get("/bookings/{booking_id}")
def get_booking(booking_id: int, db: Session = Depends(get_db)):
    row = db.query(BookingDB).filter(BookingDB.id == booking_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Booking not found")
    return booking_to_dict(row)


@app.patch("/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: int, db: Session = Depends(get_db)):
    row = db.query(BookingDB).filter(BookingDB.id == booking_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Booking not found")
    row.status = "Cancelled"
    db.commit()
    return {"message": "Booking cancelled successfully", "booking": booking_to_dict(row)}


# ------------------------------------------------------------
# Food ordering endpoints
# ------------------------------------------------------------
@app.post("/orders", status_code=201)
def create_order(order: OrderCreate, db: Session = Depends(get_db)):
    if order.order_type == "Delivery" and not order.delivery_address.strip():
        raise HTTPException(status_code=400, detail="Delivery address is required for delivery orders")

    # Validate all menu items and calculate prices on the server (never trust client totals).
    order_lines = []
    total = 0.0
    for requested in order.items:
        menu_item = db.query(MenuItemDB).filter(MenuItemDB.id == requested.menu_item_id).first()
        if not menu_item:
            raise HTTPException(status_code=404, detail=f"Menu item {requested.menu_item_id} not found")
        if menu_item.availability.strip().lower() not in {"available", "yes", "true"}:
            raise HTTPException(status_code=400, detail=f"{menu_item.item_name} is currently unavailable")
        subtotal = round(menu_item.price * requested.quantity, 2)
        total += subtotal
        order_lines.append((menu_item, requested.quantity, subtotal))

    row = OrderDB(
        customer_name=order.customer_name,
        phone=order.phone,
        email=order.email,
        order_type=order.order_type,
        table_number=order.table_number,
        delivery_address=order.delivery_address,
        special_instructions=order.special_instructions,
        total_amount=round(total, 2),
        status="Placed",
    )
    for menu_item, quantity, subtotal in order_lines:
        row.items.append(OrderItemDB(
            menu_item_id=menu_item.id,
            item_name=menu_item.item_name,
            quantity=quantity,
            unit_price=menu_item.price,
            subtotal=subtotal,
        ))

    db.add(row)
    db.commit()
    db.refresh(row)
    return {"message": "Food order placed successfully", "order": order_to_dict(row)}


@app.get("/orders")
def get_orders(status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(OrderDB)
    if status:
        query = query.filter(OrderDB.status.ilike(status))
    rows = query.order_by(OrderDB.created_at.desc()).all()
    return [order_to_dict(row) for row in rows]


@app.get("/orders/{order_id}")
def get_order(order_id: int, db: Session = Depends(get_db)):
    row = db.query(OrderDB).filter(OrderDB.id == order_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Order not found")
    return order_to_dict(row)


@app.patch("/orders/{order_id}/status")
def update_order_status(order_id: int, status: str = Query(...), db: Session = Depends(get_db)):
    allowed = {"Placed", "Accepted", "Preparing", "Ready", "Completed", "Cancelled"}
    if status not in allowed:
        raise HTTPException(status_code=400, detail=f"Status must be one of: {', '.join(sorted(allowed))}")
    row = db.query(OrderDB).filter(OrderDB.id == order_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Order not found")
    row.status = status
    db.commit()
    db.refresh(row)
    return {"message": "Order status updated", "order": order_to_dict(row)}


@app.delete("/orders/{order_id}")
def delete_order(order_id: int, db: Session = Depends(get_db)):
    row = db.query(OrderDB).filter(OrderDB.id == order_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Order not found")
    db.delete(row)
    db.commit()
    return {"message": "Order deleted successfully", "order_id": order_id}
