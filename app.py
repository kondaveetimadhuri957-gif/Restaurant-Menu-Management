import streamlit as st
import requests
import pandas as pd

# -----------------------------------
# Backend API URL
# -----------------------------------
BASE_URL = "https://restaurant-menu-management-8f06.onrender.com"

# -----------------------------------
# Page Configuration
# -----------------------------------
st.set_page_config(
    page_title="Restaurant Menu Management",
    page_icon="🍽️",
    layout="wide"
)


# -----------------------------------
# Custom Dashboard Theme
# -----------------------------------
st.markdown("""
<style>
    .stApp {
        background: #faf7f2;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #2b1712 0%, #4a2418 100%);
    }
    [data-testid="stSidebar"] * {
        color: #fff7ed;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        padding: 7px 10px;
        border-radius: 9px;
    }
    .hero-title {
        font-size: 38px;
        font-weight: 800;
        color: #3b2118;
        line-height: 1.15;
        margin-bottom: 5px;
    }
    .hero-subtitle {
        color: #806b5d;
        font-size: 16px;
        margin-bottom: 18px;
    }
    .eyebrow {
        color: #c65d35;
        font-weight: 700;
        letter-spacing: 2px;
        font-size: 12px;
        text-transform: uppercase;
    }
    .stat-card {
        background: #ffffff;
        border: 1px solid #f0e5d9;
        border-radius: 16px;
        padding: 18px 20px;
        box-shadow: 0 5px 18px rgba(65, 37, 22, 0.06);
        min-height: 116px;
    }
    .stat-label {
        color: #88776b;
        font-size: 13px;
        font-weight: 600;
    }
    .stat-value {
        color: #382219;
        font-size: 30px;
        font-weight: 800;
        margin-top: 7px;
    }
    .section-heading {
        color: #3b2118;
        font-size: 23px;
        font-weight: 750;
        margin: 22px 0 10px 0;
    }
    div[data-testid="stMetric"] {
        background: #fff;
        border: 1px solid #f0e5d9;
        padding: 15px;
        border-radius: 14px;
    }
    div.stButton > button {
        border-radius: 10px;
        font-weight: 650;
    }
</style>
""", unsafe_allow_html=True)

# -----------------------------------
# Common Functions
# -----------------------------------

def get_menu():
    """Get all menu items from FastAPI."""
    try:
        response = requests.get(BASE_URL + "/menu")
        if response.status_code == 200:
            return response.json()
        st.error("Unable to load menu items.")
        return []
    except requests.exceptions.ConnectionError:
        st.error("Backend is not running. Please start the FastAPI server.")
        return []


def get_item(item_id):
    """Get one menu item using its ID."""
    try:
        response = requests.get(BASE_URL + f"/menu/{item_id}")

        if response.status_code == 200:
            data = response.json()

            if isinstance(data, dict) and data.get("message") == "Item not found":
                st.error("Item not found.")
                return None

            return data

        st.error("Unable to retrieve item.")
        return None

    except requests.exceptions.ConnectionError:
        st.error("Backend is not running.")
        return None


def show_item_details(item):
    """Display all fields of a menu item."""
    if not item:
        return

    st.subheader(item.get("item_name", "Food Item"))

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Item ID:**", item.get("id"))
        st.write("**Item Name:**", item.get("item_name"))
        st.write("**Category:**", item.get("category"))
        st.write("**Cuisine:**", item.get("cuisine"))
        st.write("**Food Type:**", item.get("food_type"))
        st.write("**Description:**", item.get("description"))

    with col2:
        st.write("**Price:** ₹", item.get("price"))
        st.write("**Preparation Time:**", item.get("preparation_time"), "minutes")
        st.write("**Spice Level:**", item.get("spice_level"))
        st.write("**Availability:**", item.get("availability"))
        st.write("**Restaurant Name:**", item.get("restaurant_name"))


def get_form_data():
    """Collect menu item details from the form."""
    return {
        "item_name": st.session_state.item_name.strip(),
        "category": st.session_state.category,
        "cuisine": st.session_state.cuisine,
        "food_type": st.session_state.food_type,
        "description": st.session_state.description.strip(),
        "price": st.session_state.price,
        "preparation_time": st.session_state.preparation_time,
        "spice_level": st.session_state.spice_level,
        "availability": st.session_state.availability,
        "restaurant_name": st.session_state.restaurant_name.strip()
    }


def validate_item(item):
    """Check required fields and numeric values."""
    for field, value in item.items():
        if isinstance(value, str) and not value.strip():
            st.error(f"{field.replace('_', ' ').title()} cannot be empty.")
            return False

    if item["price"] <= 0:
        st.error("Price must be greater than 0.")
        return False

    if item["preparation_time"] <= 0:
        st.error("Preparation time must be greater than 0.")
        return False

    return True


def menu_item_form(prefix, item=None):
    """Display the common add/update form."""
    if item is None:
        item = {}

    with st.form(prefix + "_form"):
        item_name = st.text_input(
            "Item Name",
            value=item.get("item_name", ""),
            key=prefix + "_name"
        )

        description = st.text_area(
            "Description",
            value=item.get("description", ""),
            key=prefix + "_description"
        )

        col1, col2 = st.columns(2)

        with col1:
            category = st.selectbox(
                "Category",
                ["Starter", "Main Course", "Dessert", "Beverage", "Snacks"],
                index=(
                    ["Starter", "Main Course", "Dessert", "Beverage", "Snacks"].index(
                        item["category"]
                    )
                    if item.get("category") in
                    ["Starter", "Main Course", "Dessert", "Beverage", "Snacks"]
                    else 0
                ),
                key=prefix + "_category"
            )

            cuisine = st.selectbox(
                "Cuisine",
                ["Indian", "Chinese", "Italian", "Mexican", "Continental"],
                index=(
                    ["Indian", "Chinese", "Italian", "Mexican", "Continental"].index(
                        item["cuisine"]
                    )
                    if item.get("cuisine") in
                    ["Indian", "Chinese", "Italian", "Mexican", "Continental"]
                    else 0
                ),
                key=prefix + "_cuisine"
            )

            food_type = st.selectbox(
                "Food Type",
                ["Veg", "Non-Veg"],
                index=(
                    ["Veg", "Non-Veg"].index(item["food_type"])
                    if item.get("food_type") in ["Veg", "Non-Veg"]
                    else 0
                ),
                key=prefix + "_food_type"
            )

            price = st.number_input(
                "Price (₹)",
                min_value=0.0,
                value=float(item.get("price", 100)),
                step=10.0,
                key=prefix + "_price"
            )

        with col2:
            preparation_time = st.number_input(
                "Preparation Time (minutes)",
                min_value=0,
                value=int(item.get("preparation_time", 10)),
                step=1,
                key=prefix + "_time"
            )

            spice_level = st.selectbox(
                "Spice Level",
                ["Mild", "Medium", "Spicy"],
                index=(
                    ["Mild", "Medium", "Spicy"].index(item["spice_level"])
                    if item.get("spice_level") in ["Mild", "Medium", "Spicy"]
                    else 0
                ),
                key=prefix + "_spice"
            )

            availability = st.selectbox(
                "Availability",
                ["Available", "Not Available"],
                index=(
                    ["Available", "Not Available"].index(item["availability"])
                    if item.get("availability") in
                    ["Available", "Not Available"]
                    else 0
                ),
                key=prefix + "_availability"
            )

            restaurant_name = st.text_input(
                "Restaurant Name",
                value=item.get("restaurant_name", "Spice Garden"),
                key=prefix + "_restaurant"
            )

        submitted = st.form_submit_button("Submit")

    if submitted:
        data = {
            "item_name": item_name.strip(),
            "category": category,
            "cuisine": cuisine,
            "food_type": food_type,
            "description": description.strip(),
            "price": price,
            "preparation_time": preparation_time,
            "spice_level": spice_level,
            "availability": availability,
            "restaurant_name": restaurant_name.strip()
        }

        if validate_item(data):
            return data

    return None


# -----------------------------------
# Sidebar Navigation
# -----------------------------------

st.sidebar.title("🍽️ Restaurant Menu")
st.sidebar.write("Menu Management System")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "View All Menu Items",
        "Search and Filter Menu",
        "View Food Item Details",
        "Add New Food Item",
        "Update Food Item",
        "Delete Food Item",
        "Book a Table"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Restaurant Menu Management System")


# -----------------------------------
# 1. Dashboard
# -----------------------------------

if page == "Dashboard":

    menu = get_menu()

    # Hero section
    hero_col1, hero_col2 = st.columns([1.35, 1])

    with hero_col1:
        st.markdown('<div class="eyebrow">Restaurant overview</div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="hero-title">Good food. Great management.</div>',
                    unsafe_allow_html=True)
        st.markdown(
            '<div class="hero-subtitle">Your menu at a glance. Manage dishes, '
            'availability and prices from one place.</div>',
            unsafe_allow_html=True
        )
        st.markdown("### 🍽️ Welcome to your Restaurant Dashboard")
        st.caption("A simple overview of your restaurant menu.")

    with hero_col2:
        st.image(
            "https://images.unsplash.com/photo-1546069901-ba9599a7e63c"
            "?auto=format&fit=crop&w=1100&q=85",
            use_container_width=True
        )

    st.markdown('<div class="section-heading">📊 Menu performance</div>',
                unsafe_allow_html=True)

    # Calculate dashboard statistics
    total_items = len(menu) if isinstance(menu, list) else 0

    available_items = sum(
        1 for item in menu
        if item.get("availability") == "Available"
    ) if isinstance(menu, list) else 0

    unavailable_items = sum(
        1 for item in menu
        if item.get("availability") == "Not Available"
    ) if isinstance(menu, list) else 0

    veg_items = sum(
        1 for item in menu
        if item.get("food_type") == "Veg"
    ) if isinstance(menu, list) else 0

    nonveg_items = sum(
        1 for item in menu
        if item.get("food_type") == "Non-Veg"
    ) if isinstance(menu, list) else 0

    average_price = (
        sum(float(item.get("price", 0)) for item in menu) / total_items
        if total_items else 0
    )

    def dashboard_card(column, icon, label, value, note):
        with column:
            st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-label">{icon} &nbsp; {label}</div>
                    <div class="stat-value">{value}</div>
                    <div style="color:#a18d80;font-size:12px;margin-top:5px;">
                        {note}
                    </div>
                </div>
            """, unsafe_allow_html=True)

    row1 = st.columns(3)
    dashboard_card(row1[0], "🍴", "TOTAL MENU ITEMS",
                   total_items, "Items in your menu")
    dashboard_card(row1[1], "🟢", "AVAILABLE",
                   available_items, "Ready to serve")
    dashboard_card(row1[2], "🔴", "UNAVAILABLE",
                   unavailable_items, "Currently not available")

    st.write("")
    row2 = st.columns(3)
    dashboard_card(row2[0], "🥬", "VEGETARIAN",
                   veg_items, "Veg menu items")
    dashboard_card(row2[1], "🍗", "NON-VEGETARIAN",
                   nonveg_items, "Non-veg menu items")
    dashboard_card(row2[2], "₹", "AVERAGE PRICE",
                   f"₹{average_price:.2f}", "Average price per item")

    # Category chart and food type breakdown
    st.markdown('<div class="section-heading">📈 Menu insights</div>',
                unsafe_allow_html=True)

    if menu:
        category_counts = {}
        for item in menu:
            category = item.get("category", "Other")
            category_counts[category] = category_counts.get(category, 0) + 1

        chart_col, detail_col = st.columns([1.5, 1])

        with chart_col:
            st.markdown("**Items by category**")
            st.bar_chart(category_counts, color="#D97745")

        with detail_col:
            st.markdown("**Food type split**")
            st.progress(veg_items / total_items if total_items else 0)
            st.caption(f"🥬 Vegetarian: {veg_items} ({veg_items / total_items:.0%})")
            st.progress(nonveg_items / total_items if total_items else 0)
            st.caption(
                f"🍗 Non-vegetarian: {nonveg_items} "
                f"({nonveg_items / total_items:.0%})"
            )

        # Recent menu cards with illustrative category images
        st.markdown('<div class="section-heading">🍽️ Explore your menu</div>',
                    unsafe_allow_html=True)
        st.caption(
            "Images are illustrative category photos. Your actual menu data "
            "comes from the FastAPI backend."
        )

        category_images = {
            "Starter": "https://images.unsplash.com/photo-1541014741259-de529411b96a?auto=format&fit=crop&w=700&q=80",
            "Main Course": "https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=700&q=80",
            "Dessert": "https://images.unsplash.com/photo-1563805042-7684c019e1cb?auto=format&fit=crop&w=700&q=80",
            "Beverage": "https://images.unsplash.com/photo-1517701604599-bb29b565090c?auto=format&fit=crop&w=700&q=80",
            "Snacks": "https://images.unsplash.com/photo-1573080496219-bb080dd4f877?auto=format&fit=crop&w=700&q=80"
        }

        # Use safe fallback image URLs for categories without a valid photo URL
        category_images["Dessert"] = "https://images.unsplash.com/photo-1563805042-7684c019e1cb?auto=format&fit=crop&w=700&q=80"
        category_images["Beverage"] = "https://images.unsplash.com/photo-1517701604599-bb29b565090c?auto=format&fit=crop&w=700&q=80"

        display_items = menu[:6]
        cards = st.columns(3)

        for index, item in enumerate(display_items):
            category = item.get("category", "Main Course")
            image_url = category_images.get(
                category,
                "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?auto=format&fit=crop&w=700&q=80"
            )

            with cards[index % 3]:
                with st.container(border=True):
                    st.image(image_url, use_container_width=True)
                    st.markdown(f"**{item.get('item_name', 'Food item')}**")
                    st.caption(
                        f"{category} • {item.get('food_type', 'Food')}"
                    )
                    st.markdown(f"### ₹{item.get('price', 0)}")
                    if item.get("availability") == "Available":
                        st.success("Available")
                    else:
                        st.warning("Not available")

    else:
        st.info("Your menu is empty. Add your first food item from the sidebar.")

    st.divider()
    st.caption("Restaurant Menu Management System • Powered by Streamlit + FastAPI")


# -----------------------------------
# 2. View All Menu Items
# -----------------------------------

elif page == "View All Menu Items":

    st.title("📋 All Menu Items")

    if st.button("Load / Refresh Menu"):
        st.session_state.refresh_menu = True

    menu = get_menu()

    if menu:
        st.dataframe(
            pd.DataFrame(menu),
            use_container_width=True,
            hide_index=True
        )
        st.success(f"Total {len(menu)} menu items found.")
    else:
        st.warning("No menu items available.")


# -----------------------------------
# 3. Search and Filter Menu
# -----------------------------------

elif page == "Search and Filter Menu":

    st.title("🔍 Search and Filter Menu")

    st.subheader("Search by Item ID or Name")

    search_type = st.radio(
        "Choose search type",
        ["Item ID", "Item Name"],
        horizontal=True
    )

    search_id = None
    search_name = None

    if search_type == "Item ID":
        search_id = st.number_input(
            "Enter Item ID",
            min_value=1,
            step=1
        )
    else:
        search_name = st.text_input("Enter Item Name")

    st.divider()
    st.subheader("Filter Menu Items")

    col1, col2 = st.columns(2)

    with col1:
        category = st.selectbox(
            "Category",
            ["All", "Starter", "Main Course", "Dessert", "Beverage", "Snacks"]
        )

        cuisine = st.selectbox(
            "Cuisine",
            ["All", "Indian", "Chinese", "Italian", "Mexican", "Continental"]
        )

        food_type = st.selectbox(
            "Food Type",
            ["All", "Veg", "Non-Veg"]
        )

    with col2:
        availability = st.selectbox(
            "Availability",
            ["All", "Available", "Not Available"]
        )

        spice_level = st.selectbox(
            "Spice Level",
            ["All", "Mild", "Medium", "Spicy"]
        )

        min_price = st.number_input(
            "Minimum Price (₹)",
            min_value=0.0,
            value=0.0
        )

        max_price = st.number_input(
            "Maximum Price (₹)",
            min_value=0.0,
            value=0.0,
            help="Enter 0 if you do not want to set a maximum price."
        )

    if st.button("Search / Apply Filters"):

        try:
            if search_type == "Item ID" and search_id > 0:
                response = requests.get(
                    BASE_URL + f"/menu/{int(search_id)}"
                )

                if response.status_code == 200:
                    result = response.json()

                    if isinstance(result, dict) and result.get("message") == "Item not found":
                        st.warning("No matching item found.")
                    else:
                        st.dataframe(
                            pd.DataFrame([result]),
                            use_container_width=True,
                            hide_index=True
                        )
                else:
                    st.error("Item not found.")

            else:
                params = {}

                if search_name and search_name.strip():
                    params["item_name"] = search_name.strip()

                if category != "All":
                    params["category"] = category

                if cuisine != "All":
                    params["cuisine"] = cuisine

                if food_type != "All":
                    params["food_type"] = food_type

                if availability != "All":
                    params["availability"] = availability

                if spice_level != "All":
                    params["spice_level"] = spice_level

                if min_price > 0:
                    params["min_price"] = min_price

                if max_price > 0:
                    params["max_price"] = max_price

                response = requests.get(
                    BASE_URL + "/menu/filter",
                    params=params
                )

                if response.status_code == 200:
                    result = response.json()

                    if result:
                        st.success(f"{len(result)} matching items found.")
                        st.dataframe(
                            pd.DataFrame(result),
                            use_container_width=True,
                            hide_index=True
                        )
                    else:
                        st.warning("No matching items found.")
                else:
                    st.error("Unable to filter menu items.")

        except requests.exceptions.ConnectionError:
            st.error("Backend is not running.")


# -----------------------------------
# 4. View Food Item Details
# -----------------------------------

elif page == "View Food Item Details":

    st.title("🔎 View Food Item Details")

    item_id = st.number_input(
        "Enter Food Item ID",
        min_value=1,
        step=1
    )

    if st.button("View Details"):

        item = get_item(int(item_id))

        if item:
            show_item_details(item)


# -----------------------------------
# 5. Add New Food Item
# -----------------------------------

elif page == "Add New Food Item":

    st.title("➕ Add New Food Item")
    st.write("Enter the details of the new food item.")

    data = menu_item_form("add")

    if data:

        try:
            response = requests.post(
                BASE_URL + "/menu",
                json=data
            )

            result = response.json()

            if response.status_code == 200 or response.status_code == 201:
                if result.get("message") == "Item added successfully":
                    new_item = result.get("item", {})
                    st.success(
                        f"Food item added successfully! "
                        f"New Item ID: {new_item.get('id')}"
                    )
                    show_item_details(new_item)
                else:
                    st.error(result.get("message", "Unable to add item."))
            else:
                st.error(result.get("message", "Unable to add item."))

        except requests.exceptions.ConnectionError:
            st.error("Backend is not running.")


# -----------------------------------
# 6. Update Food Item
# -----------------------------------

elif page == "Update Food Item":

    st.title("✏️ Update Food Item")

    item_id = st.number_input(
        "Enter Item ID to Update",
        min_value=1,
        step=1,
        key="update_item_id"
    )

    if st.button("Get Item Details"):

        item = get_item(int(item_id))

        if item:
            st.session_state["update_item"] = item
            st.session_state["update_loaded_id"] = int(item_id)

    if "update_item" in st.session_state:

        item = st.session_state["update_item"]

        st.divider()
        st.subheader("Existing Item Details")
        show_item_details(item)

        st.divider()
        st.subheader("Edit Food Item Details")

        data = menu_item_form("update", item)

        if data:

            try:
                response = requests.put(
                    BASE_URL + f"/menu/{item['id']}",
                    json=data
                )

                result = response.json()

                if response.status_code == 200:
                    if result.get("message") == "Item updated successfully":
                        st.success("Food item updated successfully!")

                        updated_item = result.get("item", data)
                        updated_item["id"] = item["id"]

                        st.session_state["update_item"] = updated_item

                        show_item_details(updated_item)
                    else:
                        st.error(
                            result.get("message", "Unable to update item.")
                        )
                else:
                    st.error(
                        result.get("message", "Unable to update item.")
                    )

            except requests.exceptions.ConnectionError:
                st.error("Backend is not running.")


# -----------------------------------
# 7. Delete Food Item
# -----------------------------------

elif page == "Delete Food Item":

    st.title("🗑️ Delete Food Item")

    item_id = st.number_input(
        "Enter Item ID to Delete",
        min_value=1,
        step=1,
        key="delete_item_id"
    )

    if st.button("Find Item"):

        item = get_item(int(item_id))

        if item:
            st.session_state["delete_item"] = item

    if "delete_item" in st.session_state:

        item = st.session_state["delete_item"]

        st.divider()
        st.subheader("Item Details")
        show_item_details(item)

        st.warning("Are you sure you want to delete this food item?")

        confirm = st.checkbox(
            "Yes, I confirm that I want to delete this item."
        )

        if st.button("Delete Item", type="primary"):

            if confirm:

                try:
                    response = requests.delete(
                        BASE_URL + f"/menu/{item['id']}"
                    )

                    result = response.json()

                    if response.status_code == 200:
                        if result.get("message") == "Item deleted successfully":
                            st.success("Food item deleted successfully!")

                            del st.session_state["delete_item"]

                        else:
                            st.error(
                                result.get("message", "Unable to delete item.")
                            )
                    else:
                        st.error(
                            result.get("message", "Unable to delete item.")
                        )

                except requests.exceptions.ConnectionError:
                    st.error("Backend is not running.")

            else:
                st.warning("Please confirm before deleting the item.")


# -----------------------------------
# 8. Book a Table
# -----------------------------------
elif page == "Book a Table":
    st.markdown('<div class="hero-title">Book Your Table 🍽️</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hero-subtitle">Reserve your table and enjoy a delicious dining experience.</div>',
        unsafe_allow_html=True
    )

    st.info("Please enter your details below. Your reservation will be submitted to the restaurant.")

    with st.form("table_booking_form"):
        st.subheader("Customer Details")
        c1, c2 = st.columns(2)
        with c1:
            customer_name = st.text_input("Full Name *", placeholder="Enter your name")
            phone = st.text_input("Phone Number *", placeholder="Enter your phone number")
        with c2:
            email = st.text_input("Email Address", placeholder="Enter your email (optional)")
            guests = st.number_input("Number of Guests *", min_value=1, max_value=20, value=2, step=1)

        st.subheader("Reservation Details")
        d1, d2 = st.columns(2)
        with d1:
            booking_date = st.date_input("Booking Date *", min_value=__import__("datetime").date.today())
        with d2:
            booking_time = st.selectbox(
                "Booking Time *",
                ["11:00", "11:30", "12:00", "12:30", "13:00", "13:30",
                 "18:00", "18:30", "19:00", "19:30", "20:00", "20:30", "21:00"]
            )

        special_request = st.text_area(
            "Special Requests",
            placeholder="Birthday celebration, preferred seating, food allergies, etc. (optional)"
        )
        submitted = st.form_submit_button("Confirm Table Booking", use_container_width=True)

    if submitted:
        if not customer_name.strip() or not phone.strip():
            st.error("Please enter your name and phone number.")
        elif not phone.strip().replace("+", "").replace("-", "").replace(" ", "").isdigit():
            st.error("Please enter a valid phone number.")
        else:
            booking_data = {
                "customer_name": customer_name.strip(),
                "phone": phone.strip(),
                "email": email.strip(),
                "booking_date": booking_date.isoformat(),
                "booking_time": booking_time,
                "guests": int(guests),
                "special_request": special_request.strip()
            }
            try:
                response = requests.post(BASE_URL + "/bookings", json=booking_data, timeout=20)
                if response.status_code in (200, 201):
                    result = response.json() if response.content else {}
                    st.success("Your table booking request was submitted successfully!")
                    st.write("**Booking details**")
                    st.write(f"Name: {customer_name}")
                    st.write(f"Date: {booking_date}")
                    st.write(f"Time: {booking_time}")
                    st.write(f"Guests: {guests}")
                    if result.get("message"):
                        st.caption(result["message"])
                elif response.status_code == 404:
                    st.error("The booking API is not available yet. Add the POST /bookings endpoint to your FastAPI backend before using table reservations.")
                else:
                    try:
                        detail = response.json().get("detail", response.text)
                    except ValueError:
                        detail = response.text
                    st.error(f"Booking failed: {detail}")
            except requests.exceptions.ConnectionError:
                st.error("Cannot connect to the backend. Please check that your FastAPI server is running.")
            except requests.exceptions.Timeout:
                st.error("The booking request timed out. Please try again.")


# -----------------------------------
# Footer
# -----------------------------------

st.sidebar.divider()
st.sidebar.caption("Developed using Python, Streamlit and FastAPI")
