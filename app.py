
import streamlit as st
import requests
import pandas as pd
from datetime import date

st.set_page_config(
    page_title="Spice Garden",
    page_icon="🍽️",
    layout="wide"
)

API = "https://restaurant-menu-management-1-oorh.onrender.com"

# CUSTOM DESIGN
st.markdown("""
<style>
.stApp {
    background: #f8f4ed;
    color: #39251a;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#281710,#68402b);
}
[data-testid="stSidebar"] * {
    color: white;
}
.hero {
    padding: 30px;
    border-radius: 18px;
    background: linear-gradient(110deg,#321b12,#9b6237);
    color: white;
    margin-bottom: 25px;
}
.hero h1 {
    color: white;
    font-size: 40px;
}
div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #eadfd2;
    padding: 18px;
    border-radius: 14px;
}
.stButton button {
    border-radius: 10px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)


def api(method, endpoint, **kwargs):
    try:
        response = requests.request(
            method,
            API + endpoint,
            timeout=20,
            **kwargs
        )

        if not response.ok:
            try:
                detail = response.json().get("detail", response.text)
            except ValueError:
                detail = response.text[:300]

            st.error(f"API Error {response.status_code}: {detail}")
            return None

        return response.json()

    except requests.RequestException as error:
        st.error(f"Backend connection failed: {error}")
        return None


st.sidebar.title("🍽️ SPICE GARDEN")
st.sidebar.caption("Restaurant Management System")

page = st.sidebar.radio(
    "MAIN MENU",
    [
        "Dashboard",
        "Menu Management",
        "Book a Table",
        "Booking Management",
        "Place an Order",
        "Order Tracking",
        "Customers"
    ]
)

st.markdown("""
<div class="hero">
<h1>🌿 Spice Garden</h1>
<p>Fresh Flavours | Great Taste | Happy Customers</p>
</div>
""", unsafe_allow_html=True)


# DASHBOARD
if page == "Dashboard":

    menu = api("GET", "/menu") or []
    bookings = api("GET", "/bookings") or []
    orders = api("GET", "/orders") or []
    customers = api("GET", "/customers") or []

    total_sales = sum(
        float(o["total_amount"])
        for o in orders
        if o["payment_status"] == "Paid"
    )

    st.subheader("Restaurant Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("🍛 Menu Items", len(menu))
    c2.metric("🪑 Bookings", len(bookings))
    c3.metric("🛍️ Orders", len(orders))
    c4.metric("👥 Customers", len(customers))

    c5, c6 = st.columns(2)

    c5.metric("💰 Paid Revenue", f"₹{total_sales:,.2f}")
    c6.metric(
        "⏳ Pending Orders",
        sum(1 for o in orders if o["order_status"] not in ["Completed", "Cancelled"])
    )

    st.divider()

    st.subheader("📊 Order Status Analytics")

    if orders:
        status_counts = pd.Series(
            [o["order_status"] for o in orders]
        ).value_counts()

        st.bar_chart(status_counts)
    else:
        st.info("No orders available yet.")

    st.subheader("Recent Orders")

    if orders:
        st.dataframe(
            pd.DataFrame(orders),
            use_container_width=True
        )


# MENU MANAGEMENT
elif page == "Menu Management":

    st.subheader("🍛 Manage Restaurant Menu")

    with st.form("add_menu"):

        name = st.text_input("Food Name")

        category = st.selectbox(
            "Category",
            ["Starter", "Main Course", "Dessert", "Beverage", "Snacks"]
        )

        food_type = st.selectbox(
            "Food Type",
            ["Veg", "Non-Veg"]
        )

        price = st.number_input(
            "Price ₹",
            min_value=1.0,
            value=150.0
        )

        description = st.text_area("Description")

        submit = st.form_submit_button("Add Food Item")

        if submit:

            if not name.strip():
                st.warning("Enter food name.")
            else:
                result = api(
                    "POST",
                    "/menu",
                    json={
                        "item_name": name,
                        "category": category,
                        "food_type": food_type,
                        "price": price,
                        "description": description
                    }
                )

                if result:
                    st.success("Food item added successfully!")

    items = api("GET", "/menu") or []

    if items:
        st.subheader("All Food Items")
        st.dataframe(
            pd.DataFrame(items),
            use_container_width=True
        )

        selected = st.selectbox(
            "Select item to delete",
            items,
            format_func=lambda x: f'{x["id"]} - {x["item_name"]}'
        )

        if st.button("Delete Selected Item"):
            result = api("DELETE", f'/menu/{selected["id"]}')
            if result:
                st.success("Item deleted.")
                st.rerun()


# BOOK A TABLE
elif page == "Book a Table":

    st.subheader("🪑 Reserve Your Table")

    with st.form("booking_form"):

        a, b = st.columns(2)

        customer = a.text_input("Customer Name *")
        phone = b.text_input("Phone Number *")

        email = a.text_input("Email")
        guests = b.number_input(
            "Number of Guests",
            min_value=1,
            max_value=30,
            value=2
        )

        booking_date = a.date_input(
            "Booking Date",
            min_value=date.today()
        )

        booking_time = b.selectbox(
            "Booking Time",
            [
                f"{h:02d}:{m:02d}"
                for h in range(11, 23)
                for m in [0, 30]
            ]
        )

        table_number = a.text_input(
            "Table Number",
            "Not Assigned"
        )

        table_amount = b.number_input(
            "Table Charge / Deposit ₹",
            min_value=0.0
        )

        special = st.text_area("Special Requests")

        submit = st.form_submit_button(
            "Confirm Table Booking",
            use_container_width=True
        )

        if submit:

            if not customer.strip() or not phone.strip():
                st.warning("Enter customer name and phone.")
            else:

                result = api(
                    "POST",
                    "/bookings",
                    json={
                        "customer_name": customer,
                        "phone": phone,
                        "email": email,
                        "booking_date": booking_date.isoformat(),
                        "booking_time": booking_time,
                        "guests": guests,
                        "table_number": table_number,
                        "table_amount": table_amount,
                        "special_requests": special
                    }
                )

                if result:
                    st.success(
                        f'Booking successful! ID: {result["booking_id"]}'
                    )


# BOOKING MANAGEMENT
elif page == "Booking Management":

    st.subheader("📅 Manage Reservations")

    bookings = api("GET", "/bookings") or []

    if bookings:

        st.dataframe(
            pd.DataFrame(bookings),
            use_container_width=True
        )

        selected = st.selectbox(
            "Select Booking",
            bookings,
            format_func=lambda x: f'Booking #{x["id"]} - {x["customer_name"]}'
        )

        status = st.selectbox(
            "Booking Status",
            ["Confirmed", "Seated", "Completed", "Cancelled"]
        )

        table_status = st.selectbox(
            "Table Status",
            ["Reserved", "Occupied", "Available", "Cleaning"]
        )

        table_number = st.text_input(
            "Table Number",
            selected["table_number"]
        )

        amount = st.number_input(
            "Table Amount ₹",
            min_value=0.0,
            value=float(selected["table_amount"])
        )

        if st.button("Update Booking"):

            result = api(
                "PATCH",
                f'/bookings/{selected["id"]}',
                json={
                    "booking_status": status,
                    "table_status": table_status,
                    "table_number": table_number,
                    "table_amount": amount
                }
            )

            if result:
                st.success("Booking updated.")
                st.rerun()

    else:
        st.info("No bookings available.")


# PLACE AN ORDER
elif page == "Place an Order":

    st.subheader("🛍️ Create Food Order")

    menu = api("GET", "/menu") or []

    available = [
        x for x in menu
        if x["availability"] == "Available"
    ]

    if not available:
        st.warning("Add food items to the menu first.")

    else:

        with st.form("order_form"):

            customer = st.text_input("Customer Name")
            phone = st.text_input("Phone Number")
            email = st.text_input("Email")
            address = st.text_input("Address")

            order_type = st.selectbox(
                "Order Type",
                ["Dine-in", "Takeaway", "Delivery"]
            )

            table_number = st.text_input("Table Number")

            st.markdown("### Select Food Items")

            selected_items = []

            for item in available:

                quantity = st.number_input(
                    f'{item["item_name"]} - ₹{item["price"]}',
                    min_value=0,
                    max_value=20,
                    value=0,
                    key=f'qty_{item["id"]}'
                )

                if quantity > 0:
                    selected_items.append({
                        "menu_item_id": item["id"],
                        "quantity": quantity
                    })

            tax = st.number_input(
                "Tax Percentage",
                min_value=0.0,
                max_value=30.0,
                value=5.0
            )

            table_charge = st.number_input(
                "Table / Service Charge ₹",
                min_value=0.0
            )

            submit = st.form_submit_button("Place Order")

            if submit:

                if not customer.strip() or not phone.strip():
                    st.warning("Enter customer details.")

                elif not selected_items:
                    st.warning("Select at least one food item.")

                else:

                    result = api(
                        "POST",
                        "/orders",
                        json={
                            "customer_name": customer,
                            "phone": phone,
                            "email": email,
                            "address": address,
                            "order_type": order_type,
                            "table_number": table_number,
                            "items": selected_items,
                            "tax_percent": tax,
                            "table_amount": table_charge
                        }
                    )

                    if result:
                        st.success(
                            f'Order #{result["order_id"]} placed! '
                            f'Total: ₹{result["total_amount"]:.2f}'
                        )


# ORDER TRACKING
elif page == "Order Tracking":

    st.subheader("📦 Order Tracking & Status")

    orders = api("GET", "/orders") or []

    if orders:

        st.dataframe(
            pd.DataFrame(orders),
            use_container_width=True
        )

        selected = st.selectbox(
            "Select Order",
            orders,
            format_func=lambda x: f'Order #{x["id"]} - {x["customer_name"]}'
        )

        st.metric(
            "Order Amount",
            f'₹{selected["total_amount"]:.2f}'
        )

        st.write("Food Items")

        for item in selected["items"]:
            st.write(
                f'{item["item_name"]} × {item["quantity"]}'
            )

        status = st.selectbox(
            "Order Status",
            [
                "Placed",
                "Confirmed",
                "Preparing",
                "Ready",
                "Out for Delivery",
                "Completed",
                "Cancelled"
            ]
        )

        if st.button("Update Order Status"):

            result = api(
                "PATCH",
                f'/orders/{selected["id"]}/status',
                json={"order_status": status}
            )

            if result:
                st.success("Order status updated.")
                st.rerun()

        payment = st.selectbox(
            "Payment Status",
            ["Pending", "Paid", "Refunded"]
        )

        if st.button("Update Payment"):

            result = api(
                "PATCH",
                f'/orders/{selected["id"]}/payment',
                json={"payment_status": payment}
            )

            if result:
                st.success("Payment updated.")
                st.rerun()

        tracking = api("GET", f'/orders/{selected["id"]}')

        if tracking:
            st.info(
                f'Current Status: {tracking["order_status"]}'
            )

    else:
        st.info("No orders available.")


# CUSTOMER MANAGEMENT
elif page == "Customers":

    st.subheader("👥 Customer Information")

    customers = api("GET", "/customers") or []

    if customers:
        st.dataframe(
            pd.DataFrame(customers),
            use_container_width=True
        )
    else:
        st.info("Customers appear here after their first booking or order.")


st.sidebar.divider()
st.sidebar.caption("Spice Garden Restaurant")
