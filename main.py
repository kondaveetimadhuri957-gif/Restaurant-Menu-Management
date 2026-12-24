from datetime import date, datetime
from typing import Optional, List
from enum import Enum

from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, EmailStr, field_validator
from sqlalchemy import (
    create_engine, Column, Integer, String, Float, Date, DateTime, Text,
    ForeignKey, Boolean
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship, Session

# ============================================================
# APP CONFIGURATION
# ============================================================
app = FastAPI(
    title="Restaurant Menu, Booking and Order Management API",
    description="Manage menu items, customers, table reservations and food orders.",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict to your frontend domain before production use.
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATABASE_URL = "sqlite:///./restaurant.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============================================================
# DATABASE TABLES
# ============================================================
class CustomerDB(Base):
    __tablename__ = "customers"
    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String(100), nullable=False, index=True)
    phone = Column(String(25), nullable=False, index=True)
    email = Column(String(150), nullable=True)
    address = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    bookings = relationship("BookingDB", back_populates="customer")
    orders = relationship("OrderDB", back_populates="customer")


class MenuItemDB(Base):
    __tablename__ = "menu_items"
    id = Column(Integer, primary_key=True, index=True)
    item_name = Column(String(120), nullable=False, index=True)
    category = Column(String(60), nullable=False)
    cuisine = Column(String(60), nullable=False)
    food_type = Column(String(20), nullable=False)
    description = Column(Text, default="")
    price = Column(Float, nullable=False)
    preparation_time = Column(Integer, nullable=False)
    spice_level = Column(String(30), default="Medium")
    availability = Column(String(30), default="Available")
    restaurant_name = Column(String(120), default="Restaurant")


class BookingDB(Base):
    __tablename__ = "table_bookings"
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    booking_date = Column(Date, nullable=False, index=True)
    booking_time = Column(String(5), nullable=False)
    guests = Column(Integer, nullable=False)
    table_number = Column(String(20), nullable=True)
    table_type = Column(String(40), default="Standard")
    table_amount = Column(Float, default=0.0, nullable=False)
    table_status = Column(String(30), default="Reserved", nullable=False)
    booking_status = Column(String(30), default="Confirmed", nullable=False)
    special_request = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    customer = relationship("CustomerDB", back_populates="bookings")
    orders = relationship("OrderDB", back_populates="booking")


class OrderDB(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    booking_id = Column(Integer, ForeignKey("table_bookings.id"), nullable=True)
    order_type = Column(String(30), default="Dine-in", nullable=False)
    order_status = Column(String(30), default="Pending", nullable=False)
    payment_status = Column(String(30), default="Pending", nullable=False)
    payment_method = Column(String(30), default="Cash", nullable=False)
    subtotal = Column(Float, default=0.0, nullable=False)
    table_amount = Column(Float, default=0.0, nullable=False)
    tax_amount = Column(Float, default=0.0, nullable=False)
    total_amount = Column(Float, default=0.0, nullable=False)
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    customer = relationship("CustomerDB", back_populates="orders")
    booking = relationship("BookingDB", back_populates="orders")
    items = relationship("OrderItemDB", back_populates="order", cascade="all, delete-orphan")


class OrderItemDB(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id"), nullable=True)
    item_name = Column(String(120), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    line_total = Column(Float, nullable=False)
    order = relationship("OrderDB", back_populates="items")


Base.metadata.create_all(bind=engine)


# ============================================================
# PYDANTIC REQUEST SCHEMAS
# ============================================================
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


class CustomerInput(BaseModel):
    customer_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=7, max_length=25)
    email: Optional[str] = None
    address: Optional[str] = ""

    @field_validator("customer_name", "phone")
    @classmethod
    def clean_required(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank")
        return value


class BookingCreate(CustomerInput):
    booking_date: date
    booking_time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    guests: int = Field(ge=1, le=30)
    table_number: Optional[str] = None
    table_type: str = "Standard"
    table_amount: float = Field(default=0.0, ge=0)
    special_request: Optional[str] = ""

    @field_validator("booking_date")
    @classmethod
    def future_date(cls, value):
        if value < date.today():
            raise ValueError("Booking date cannot be in the past")
        return value


class BookingStatusUpdate(BaseModel):
    booking_status: Optional[str] = None  # Confirmed, Cancelled, Completed
    table_status: Optional[str] = None    # Reserved, Occupied, Available, Completed
    table_number: Optional[str] = None


class OrderLineInput(BaseModel):
    menu_item_id: int
    quantity: int = Field(ge=1, le=100)


class OrderCreate(CustomerInput):
    items: List[OrderLineInput] = Field(min_length=1)
    booking_id: Optional[int] = None
    order_type: str = "Dine-in"  # Dine-in, Takeaway, Delivery
    payment_method: str = "Cash"
    table_amount: float = Field(default=0.0, ge=0)
    tax_percent: float = Field(default=0.0, ge=0, le=100)
    notes: Optional[str] = ""


class OrderStatusUpdate(BaseModel):
    order_status: str  # Pending, Confirmed, Preparing, Ready, Served, Completed, Cancelled


class PaymentStatusUpdate(BaseModel):
    payment_status: str  # Pending, Paid, Failed, Refunded
    payment_method: Optional[str] = None


# ============================================================
# SERIALIZERS / HELPERS
# ============================================================
def customer_to_dict(customer):
    return {
        "id": customer.id,
        "customer_name": customer.customer_name,
        "phone": customer.phone,
        "email": customer.email,
        "address": customer.address,
        "created_at": customer.created_at.isoformat() if customer.created_at else None,
    }


def get_or_create_customer(db: Session, data: CustomerInput):
    customer = db.query(CustomerDB).filter(CustomerDB.phone == data.phone).first()
    if customer:
        customer.customer_name = data.customer_name
        customer.email = str(data.email) if data.email else ""
        customer.address = data.address or ""
    else:
        customer = CustomerDB(
            customer_name=data.customer_name,
            phone=data.phone,
            email=str(data.email) if data.email else "",
            address=data.address or "",
        )
        db.add(customer)
        db.flush()
    return customer


def booking_to_dict(row):
    return {
        "id": row.id,
        "customer": customer_to_dict(row.customer),
        "customer_id": row.customer_id,
        "booking_date": row.booking_date.isoformat(),
        "booking_time": row.booking_time,
        "guests": row.guests,
        "table_number": row.table_number,
        "table_type": row.table_type,
        "table_amount": row.table_amount,
        "table_status": row.table_status,
        "booking_status": row.booking_status,
        "status": row.booking_status,  # compatibility with earlier frontend
        "special_request": row.special_request,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def order_to_dict(row):
    return {
        "id": row.id,
        "customer": customer_to_dict(row.customer),
        "customer_id": row.customer_id,
        "booking_id": row.booking_id,
        "order_type": row.order_type,
        "order_status": row.order_status,
        "payment_status": row.payment_status,
        "payment_method": row.payment_method,
        "items": [
            {
                "id": item.id,
                "menu_item_id": item.menu_item_id,
                "item_name": item.item_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "line_total": item.line_total,
            } for item in row.items
        ],
        "subtotal": row.subtotal,
        "table_amount": row.table_amount,
        "tax_amount": row.tax_amount,
        "total_amount": row.total_amount,
        "notes": row.notes,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


# ============================================================
# ROOT / HEALTH
# ============================================================
@app.get("/")
def home():
    return {"message": "Restaurant Management API is running", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok"}


# ============================================================
# MENU MANAGEMENT (persistent SQLite CRUD)
# ============================================================
@app.get("/menu")
def get_menu(db: Session = Depends(get_db)):
    return [{"id": row.id, **{c.name: getattr(row, c.name) for c in MenuItemDB.__table__.columns if c.name != "id"}} for row in db.query(MenuItemDB).order_by(MenuItemDB.id).all()]


@app.post("/menu", status_code=201)
def add_menu_item(item: MenuItemCreate, db: Session = Depends(get_db)):
    row = MenuItemDB(**item.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, **item.model_dump()}


@app.get("/menu/{item_id}")
def get_menu_item(item_id: int, db: Session = Depends(get_db)):
    row = db.query(MenuItemDB).filter(MenuItemDB.id == item_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Menu item not found")
    return {"id": row.id, **{c.name: getattr(row, c.name) for c in MenuItemDB.__table__.columns if c.name != "id"}}


@app.get("/menu/filter")
def filter_menu(
    category: Optional[str] = None,
    food_type: Optional[str] = None,
    cuisine: Optional[str] = None,
    availability: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(MenuItemDB)
    for field, value in [("category", category), ("food_type", food_type), ("cuisine", cuisine), ("availability", availability)]:
        if value:
            query = query.filter(getattr(MenuItemDB, field).ilike(value))
    return [{"id": row.id, **{c.name: getattr(row, c.name) for c in MenuItemDB.__table__.columns if c.name != "id"}} for row in query.all()]


@app.put("/menu/{item_id}")
def update_menu_item(item_id: int, item: MenuItemCreate, db: Session = Depends(get_db)):
    row = db.query(MenuItemDB).filter(MenuItemDB.id == item_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Menu item not found")
    for key, value in item.model_dump().items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return {"id": row.id, **item.model_dump()}


@app.delete("/menu/{item_id}")
def delete_menu_item(item_id: int, db: Session = Depends(get_db)):
    row = db.query(MenuItemDB).filter(MenuItemDB.id == item_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Menu item not found")
    db.delete(row)
    db.commit()
    return {"message": "Menu item deleted successfully", "id": item_id}


# ============================================================
# CUSTOMER DETAILS
# ============================================================
@app.get("/customers")
def get_customers(db: Session = Depends(get_db)):
    return [customer_to_dict(c) for c in db.query(CustomerDB).order_by(CustomerDB.id.desc()).all()]


@app.get("/customers/{customer_id}")
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    customer = db.query(CustomerDB).filter(CustomerDB.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer_to_dict(customer)


@app.get("/customers/{customer_id}/orders")
def get_customer_orders(customer_id: int, db: Session = Depends(get_db)):
    customer = db.query(CustomerDB).filter(CustomerDB.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    orders = db.query(OrderDB).filter(OrderDB.customer_id == customer_id).order_by(OrderDB.created_at.desc()).all()
    return [order_to_dict(o) for o in orders]


# ============================================================
# TABLE BOOKINGS
# ============================================================
@app.post("/bookings", status_code=201)
def create_booking(data: BookingCreate, db: Session = Depends(get_db)):
    customer = get_or_create_customer(db, data)
    # Avoid two active reservations for the same table at the same date/time.
    if data.table_number:
        clash = db.query(BookingDB).filter(
            BookingDB.booking_date == data.booking_date,
            BookingDB.booking_time == data.booking_time,
            BookingDB.table_number == data.table_number,
            BookingDB.booking_status == "Confirmed",
        ).first()
        if clash:
            raise HTTPException(status_code=409, detail="This table is already booked for that date and time")
    row = BookingDB(
        customer_id=customer.id,
        booking_date=data.booking_date,
        booking_time=data.booking_time,
        guests=data.guests,
        table_number=data.table_number,
        table_type=data.table_type,
        table_amount=data.table_amount,
        table_status="Reserved",
        booking_status="Confirmed",
        special_request=data.special_request or "",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"message": "Table booking created successfully", "booking": booking_to_dict(row)}


@app.get("/bookings")
def get_bookings(
    booking_date: Optional[date] = None,
    booking_status: Optional[str] = None,
    table_status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(BookingDB)
    if booking_date:
        query = query.filter(BookingDB.booking_date == booking_date)
    if booking_status:
        query = query.filter(BookingDB.booking_status.ilike(booking_status))
    if table_status:
        query = query.filter(BookingDB.table_status.ilike(table_status))
    return [booking_to_dict(b) for b in query.order_by(BookingDB.booking_date, BookingDB.booking_time).all()]


@app.get("/bookings/{booking_id}")
def get_booking(booking_id: int, db: Session = Depends(get_db)):
    row = db.query(BookingDB).filter(BookingDB.id == booking_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Booking not found")
    return booking_to_dict(row)


@app.patch("/bookings/{booking_id}/status")
def update_booking_status(booking_id: int, data: BookingStatusUpdate, db: Session = Depends(get_db)):
    row = db.query(BookingDB).filter(BookingDB.id == booking_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Booking not found")
    if data.booking_status:
        if data.booking_status not in {"Confirmed", "Cancelled", "Completed"}:
            raise HTTPException(status_code=400, detail="Invalid booking status")
        row.booking_status = data.booking_status
    if data.table_status:
        if data.table_status not in {"Reserved", "Occupied", "Available", "Completed"}:
            raise HTTPException(status_code=400, detail="Invalid table status")
        row.table_status = data.table_status
    if data.table_number is not None:
        row.table_number = data.table_number
    db.commit()
    db.refresh(row)
    return {"message": "Booking updated", "booking": booking_to_dict(row)}


@app.delete("/bookings/{booking_id}")
def cancel_booking(booking_id: int, db: Session = Depends(get_db)):
    row = db.query(BookingDB).filter(BookingDB.id == booking_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Booking not found")
    row.booking_status = "Cancelled"
    row.table_status = "Available"
    db.commit()
    return {"message": "Booking cancelled successfully", "booking_id": booking_id}


# ============================================================
# FOOD ORDERS + ORDER TRACKING
# ============================================================
@app.post("/orders", status_code=201)
def create_order(data: OrderCreate, db: Session = Depends(get_db)):
    customer = get_or_create_customer(db, data)
    booking = None
    if data.booking_id is not None:
        booking = db.query(BookingDB).filter(BookingDB.id == data.booking_id).first()
        if not booking:
            raise HTTPException(status_code=404, detail="Linked table booking not found")
        if booking.customer_id != customer.id:
            raise HTTPException(status_code=400, detail="Booking does not belong to this customer phone number")

    prepared_items = []
    subtotal = 0.0
    for line in data.items:
        menu_item = db.query(MenuItemDB).filter(MenuItemDB.id == line.menu_item_id).first()
        if not menu_item:
            raise HTTPException(status_code=404, detail=f"Menu item {line.menu_item_id} not found")
        if menu_item.availability.lower() != "available":
            raise HTTPException(status_code=400, detail=f"{menu_item.item_name} is not available")
        line_total = round(menu_item.price * line.quantity, 2)
        subtotal += line_total
        prepared_items.append((menu_item, line.quantity, line_total))

    subtotal = round(subtotal, 2)
    tax_amount = round(subtotal * data.tax_percent / 100, 2)
    total_amount = round(subtotal + data.table_amount + tax_amount, 2)
    order = OrderDB(
        customer_id=customer.id,
        booking_id=data.booking_id,
        order_type=data.order_type,
        order_status="Pending",
        payment_status="Pending",
        payment_method=data.payment_method,
        subtotal=subtotal,
        table_amount=data.table_amount,
        tax_amount=tax_amount,
        total_amount=total_amount,
        notes=data.notes or "",
    )
    db.add(order)
    db.flush()
    for menu_item, quantity, line_total in prepared_items:
        db.add(OrderItemDB(
            order_id=order.id,
            menu_item_id=menu_item.id,
            item_name=menu_item.item_name,
            quantity=quantity,
            unit_price=menu_item.price,
            line_total=line_total,
        ))
    db.commit()
    db.refresh(order)
    return {"message": "Order placed successfully", "order": order_to_dict(order)}


@app.get("/orders")
def get_orders(
    order_status: Optional[str] = None,
    payment_status: Optional[str] = None,
    customer_phone: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(OrderDB)
    if order_status:
        query = query.filter(OrderDB.order_status.ilike(order_status))
    if payment_status:
        query = query.filter(OrderDB.payment_status.ilike(payment_status))
    if customer_phone:
        query = query.join(CustomerDB).filter(CustomerDB.phone == customer_phone)
    return [order_to_dict(o) for o in query.order_by(OrderDB.created_at.desc()).all()]


@app.get("/orders/{order_id}")
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(OrderDB).filter(OrderDB.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order_to_dict(order)


@app.get("/orders/{order_id}/track")
def track_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(OrderDB).filter(OrderDB.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return {
        "order_id": order.id,
        "order_status": order.order_status,
        "created_at": order.created_at.isoformat(),
        "updated_at": order.updated_at.isoformat(),
        "tracking_steps": [
            {"status": "Pending", "completed": order.order_status in ["Pending", "Confirmed", "Preparing", "Ready", "Served", "Completed"]},
            {"status": "Confirmed", "completed": order.order_status in ["Confirmed", "Preparing", "Ready", "Served", "Completed"]},
            {"status": "Preparing", "completed": order.order_status in ["Preparing", "Ready", "Served", "Completed"]},
            {"status": "Ready", "completed": order.order_status in ["Ready", "Served", "Completed"]},
            {"status": "Served", "completed": order.order_status in ["Served", "Completed"]},
            {"status": "Completed", "completed": order.order_status == "Completed"},
        ],
    }


@app.patch("/orders/{order_id}/status")
def update_order_status(order_id: int, data: OrderStatusUpdate, db: Session = Depends(get_db)):
    allowed = {"Pending", "Confirmed", "Preparing", "Ready", "Served", "Completed", "Cancelled"}
    if data.order_status not in allowed:
        raise HTTPException(status_code=400, detail=f"Status must be one of: {', '.join(sorted(allowed))}")
    order = db.query(OrderDB).filter(OrderDB.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    order.order_status = data.order_status
    db.commit()
    db.refresh(order)
    return {"message": "Order status updated", "order": order_to_dict(order)}


@app.patch("/orders/{order_id}/payment")
def update_payment_status(order_id: int, data: PaymentStatusUpdate, db: Session = Depends(get_db)):
    if data.payment_status not in {"Pending", "Paid", "Failed", "Refunded"}:
        raise HTTPException(status_code=400, detail="Invalid payment status")
    order = db.query(OrderDB).filter(OrderDB.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    order.payment_status = data.payment_status
    if data.payment_method:
        order.payment_method = data.payment_method
    db.commit()
    db.refresh(order)
    return {"message": "Payment status updated", "order": order_to_dict(order)}


@app.delete("/orders/{order_id}")
def cancel_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(OrderDB).filter(OrderDB.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.order_status in {"Served", "Completed"}:
        raise HTTPException(status_code=400, detail="A served or completed order cannot be cancelled")
    order.order_status = "Cancelled"
    db.commit()
    return {"message": "Order cancelled successfully", "order_id": order_id}


# ============================================================
# DASHBOARD SUMMARY
# ============================================================
@app.get("/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    return {
        "total_menu_items": db.query(MenuItemDB).count(),
        "total_customers": db.query(CustomerDB).count(),
        "total_bookings": db.query(BookingDB).count(),
        "active_bookings": db.query(BookingDB).filter(BookingDB.booking_status == "Confirmed").count(),
        "total_orders": db.query(OrderDB).count(),
        "active_orders": db.query(OrderDB).filter(OrderDB.order_status.in_(["Pending", "Confirmed", "Preparing", "Ready"])).count(),
        "completed_orders": db.query(OrderDB).filter(OrderDB.order_status == "Completed").count(),
        "revenue_from_orders": round(sum((r[0] or 0) for r in db.query(OrderDB.total_amount).filter(OrderDB.payment_status == "Paid").all()), 2),
        "booking_table_amount_total": round(sum((r[0] or 0) for r in db.query(BookingDB.table_amount).filter(BookingDB.booking_status == "Confirmed").all()), 2),
    }
