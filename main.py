
from datetime import datetime, date, time
import json

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import (
    create_engine, Column, Integer, String, Float,
    DateTime, Date, Time, Text, ForeignKey
)
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship

# DATABASE
DATABASE_URL = "sqlite:///./spice_garden.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()

app = FastAPI(title="Spice Garden Restaurant API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# DATABASE TABLES

class MenuItem(Base):
    __tablename__ = "menu_items"

    id = Column(Integer, primary_key=True, index=True)
    item_name = Column(String(100), nullable=False)
    category = Column(String(50))
    food_type = Column(String(20))
    price = Column(Float, nullable=False)
    description = Column(Text, default="")
    availability = Column(String(30), default="Available")


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=False, unique=True)
    email = Column(String(100), default="")
    address = Column(Text, default="")


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    booking_date = Column(Date)
    booking_time = Column(Time)
    guests = Column(Integer)
    table_number = Column(String(20), default="Not Assigned")
    table_amount = Column(Float, default=0)
    booking_status = Column(String(30), default="Confirmed")
    table_status = Column(String(30), default="Reserved")
    special_requests = Column(Text, default="")

    customer = relationship("Customer")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    items = Column(Text)
    order_type = Column(String(30))
    table_number = Column(String(20), default="")
    subtotal = Column(Float)
    tax = Column(Float)
    table_amount = Column(Float, default=0)
    total_amount = Column(Float)
    order_status = Column(String(30), default="Placed")
    payment_status = Column(String(30), default="Pending")
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer")


Base.metadata.create_all(bind=engine)


# DATABASE CONNECTION

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# REQUEST MODELS

class MenuInput(BaseModel):
    item_name: str
    category: str
    food_type: str
    price: float = Field(gt=0)
    description: str = ""


class BookingInput(BaseModel):
    customer_name: str
    phone: str
    email: str = ""
    booking_date: date
    booking_time: time
    guests: int = Field(ge=1, le=30)
    table_number: str = "Not Assigned"
    table_amount: float = Field(default=0, ge=0)
    special_requests: str = ""


class BookingUpdate(BaseModel):
    booking_status: str
    table_status: str
    table_number: str = "Not Assigned"
    table_amount: float = Field(default=0, ge=0)


class OrderLine(BaseModel):
    menu_item_id: int
    quantity: int = Field(ge=1)


class OrderInput(BaseModel):
    customer_name: str
    phone: str
    email: str = ""
    address: str = ""
    order_type: str = "Dine-in"
    table_number: str = ""
    items: list[OrderLine]
    tax_percent: float = Field(default=5, ge=0, le=30)
    table_amount: float = Field(default=0, ge=0)


class OrderUpdate(BaseModel):
    order_status: str


class PaymentUpdate(BaseModel):
    payment_status: str


def get_customer(db, name, phone, email="", address=""):
    customer = db.query(Customer).filter(
        Customer.phone == phone
    ).first()

    if customer:
        customer.customer_name = name
        customer.email = email
        customer.address = address
    else:
        customer = Customer(
            customer_name=name,
            phone=phone,
            email=email,
            address=address
        )
        db.add(customer)
        db.flush()

    return customer


# HOME

@app.get("/")
def home():
    return {
        "restaurant": "Spice Garden",
        "message": "Restaurant API is running",
        "documentation": "/docs"
    }


# MENU MANAGEMENT

@app.post("/menu")
def add_menu(payload: MenuInput, db: Session = Depends(get_db)):
    item = MenuItem(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.get("/menu")
def get_menu(db: Session = Depends(get_db)):
    return db.query(MenuItem).all()


@app.put("/menu/{item_id}")
def update_menu(
    item_id: int,
    payload: MenuInput,
    db: Session = Depends(get_db)
):
    item = db.query(MenuItem).filter(
        MenuItem.id == item_id
    ).first()

    if not item:
        raise HTTPException(404, "Menu item not found")

    for key, value in payload.model_dump().items():
        setattr(item, key, value)

    db.commit()
    db.refresh(item)
    return item


@app.delete("/menu/{item_id}")
def delete_menu(item_id: int, db: Session = Depends(get_db)):
    item = db.query(MenuItem).filter(
        MenuItem.id == item_id
    ).first()

    if not item:
        raise HTTPException(404, "Menu item not found")

    db.delete(item)
    db.commit()
    return {"message": "Menu item deleted"}


# CUSTOMER MANAGEMENT

@app.get("/customers")
def get_customers(db: Session = Depends(get_db)):
    return db.query(Customer).all()


# TABLE BOOKING

@app.post("/bookings")
def create_booking(
    payload: BookingInput,
    db: Session = Depends(get_db)
):
    if payload.booking_date < date.today():
        raise HTTPException(400, "Booking date cannot be in the past")

    customer = get_customer(
        db,
        payload.customer_name,
        payload.phone,
        payload.email
    )

    # Avoid assigning the same table at the same time.
    if payload.table_number != "Not Assigned":
        conflict = db.query(Booking).filter(
            Booking.booking_date == payload.booking_date,
            Booking.booking_time == payload.booking_time,
            Booking.table_number == payload.table_number,
            Booking.booking_status != "Cancelled"
        ).first()

        if conflict:
            raise HTTPException(409, "Table is already booked for this time")

    booking = Booking(
        customer_id=customer.id,
        booking_date=payload.booking_date,
        booking_time=payload.booking_time,
        guests=payload.guests,
        table_number=payload.table_number,
        table_amount=payload.table_amount,
        special_requests=payload.special_requests
    )

    db.add(booking)
    db.commit()
    db.refresh(booking)

    return {
        "message": "Table booked successfully",
        "booking_id": booking.id,
        "booking_status": booking.booking_status
    }


@app.get("/bookings")
def get_bookings(db: Session = Depends(get_db)):
    bookings = db.query(Booking).all()

    return [
        {
            "id": b.id,
            "customer_name": b.customer.customer_name,
            "phone": b.customer.phone,
            "email": b.customer.email,
            "booking_date": b.booking_date,
            "booking_time": b.booking_time,
            "guests": b.guests,
            "table_number": b.table_number,
            "table_amount": b.table_amount,
            "booking_status": b.booking_status,
            "table_status": b.table_status,
            "special_requests": b.special_requests
        }
        for b in bookings
    ]


@app.patch("/bookings/{booking_id}")
def update_booking(
    booking_id: int,
    payload: BookingUpdate,
    db: Session = Depends(get_db)
):
    booking = db.query(Booking).filter(
        Booking.id == booking_id
    ).first()

    if not booking:
        raise HTTPException(404, "Booking not found")

    booking.booking_status = payload.booking_status
    booking.table_status = payload.table_status
    booking.table_number = payload.table_number
    booking.table_amount = payload.table_amount

    db.commit()

    return {"message": "Booking updated successfully"}


# FOOD ORDERS

@app.post("/orders")
def create_order(
    payload: OrderInput,
    db: Session = Depends(get_db)
):
    if not payload.items:
        raise HTTPException(400, "Select at least one food item")

    customer = get_customer(
        db,
        payload.customer_name,
        payload.phone,
        payload.email,
        payload.address
    )

    order_items = []
    subtotal = 0

    for line in payload.items:
        item = db.query(MenuItem).filter(
            MenuItem.id == line.menu_item_id
        ).first()

        if not item:
            raise HTTPException(404, "Menu item not found")

        if item.availability != "Available":
            raise HTTPException(400, f"{item.item_name} is unavailable")

        amount = item.price * line.quantity
        subtotal += amount

        order_items.append({
            "menu_item_id": item.id,
            "item_name": item.item_name,
            "quantity": line.quantity,
            "price": item.price,
            "amount": amount
        })

    tax = round(subtotal * payload.tax_percent / 100, 2)
    total = round(subtotal + tax + payload.table_amount, 2)

    order = Order(
        customer_id=customer.id,
        items=json.dumps(order_items),
        order_type=payload.order_type,
        table_number=payload.table_number,
        subtotal=subtotal,
        tax=tax,
        table_amount=payload.table_amount,
        total_amount=total
    )

    db.add(order)
    db.commit()
    db.refresh(order)

    return {
        "message": "Order placed successfully",
        "order_id": order.id,
        "total_amount": total,
        "order_status": order.order_status
    }


@app.get("/orders")
def get_orders(db: Session = Depends(get_db)):
    orders = db.query(Order).order_by(
        Order.id.desc()
    ).all()

    return [
        {
            "id": o.id,
            "customer_name": o.customer.customer_name,
            "phone": o.customer.phone,
            "email": o.customer.email,
            "address": o.customer.address,
            "items": json.loads(o.items),
            "order_type": o.order_type,
            "table_number": o.table_number,
            "subtotal": o.subtotal,
            "tax": o.tax,
            "table_amount": o.table_amount,
            "total_amount": o.total_amount,
            "order_status": o.order_status,
            "payment_status": o.payment_status,
            "created_at": o.created_at
        }
        for o in orders
    ]


@app.get("/orders/{order_id}")
def track_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(404, "Order not found")

    return {
        "order_id": order.id,
        "customer_name": order.customer.customer_name,
        "items": json.loads(order.items),
        "total_amount": order.total_amount,
        "order_status": order.order_status,
        "payment_status": order.payment_status,
        "created_at": order.created_at
    }


@app.patch("/orders/{order_id}/status")
def update_order_status(
    order_id: int,
    payload: OrderUpdate,
    db: Session = Depends(get_db)
):
    allowed = [
        "Placed", "Confirmed", "Preparing",
        "Ready", "Out for Delivery", "Completed", "Cancelled"
    ]

    if payload.order_status not in allowed:
        raise HTTPException(400, "Invalid order status")

    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(404, "Order not found")

    order.order_status = payload.order_status
    db.commit()

    return {"message": "Order status updated"}


@app.patch("/orders/{order_id}/payment")
def update_payment(
    order_id: int,
    payload: PaymentUpdate,
    db: Session = Depends(get_db)
):
    if payload.payment_status not in ["Pending", "Paid", "Refunded"]:
        raise HTTPException(400, "Invalid payment status")

    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(404, "Order not found")

    order.payment_status = payload.payment_status
    db.commit()

    return {"message": "Payment status updated"}
