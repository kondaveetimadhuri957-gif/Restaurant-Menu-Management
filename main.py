from fastapi import FastAPI, Query, Path, Body
from fastapi.responses import JSONResponse

# Create FastAPI application
app = FastAPI(title="Restaurant Menu Management System")


# ==========================================
# 1. SAMPLE MENU DATA
# ==========================================

menu_items = [
    {
        "id": 1,
        "item_name": "Paneer Butter Masala",
        "category": "Main Course",
        "cuisine": "Indian",
        "food_type": "Veg",
        "description": "Paneer cooked in creamy tomato gravy",
        "price": 250,
        "preparation_time": 20,
        "spice_level": "Medium",
        "availability": "Available",
        "restaurant_name": "Spice Garden"
    },

    {
        "id": 2,
        "item_name": "Chilli Chicken",
        "category": "Starter",
        "cuisine": "Chinese",
        "food_type": "Non-Veg",
        "description": "Fried chicken tossed in chilli sauce",
        "price": 280,
        "preparation_time": 25,
        "spice_level": "Spicy",
        "availability": "Available",
        "restaurant_name": "Spice Garden"
    },

    {
        "id": 3,
        "item_name": "Margherita Pizza",
        "category": "Main Course",
        "cuisine": "Italian",
        "food_type": "Veg",
        "description": "Tomato, mozzarella and basil pizza",
        "price": 320,
        "preparation_time": 18,
        "spice_level": "Mild",
        "availability": "Not Available",
        "restaurant_name": "Spice Garden"
    },

    {
        "id": 4,
        "item_name": "Veg Nachos",
        "category": "Snacks",
        "cuisine": "Mexican",
        "food_type": "Veg",
        "description": "Corn chips with beans and cheese",
        "price": 190,
        "preparation_time": 12,
        "spice_level": "Medium",
        "availability": "Available",
        "restaurant_name": "Spice Garden"
    },

    {
        "id": 5,
        "item_name": "Cold Coffee",
        "category": "Beverage",
        "cuisine": "Continental",
        "food_type": "Veg",
        "description": "Chilled coffee blended with milk",
        "price": 120,
        "preparation_time": 5,
        "spice_level": "Mild",
        "availability": "Available",
        "restaurant_name": "Spice Garden"
    }
]


# ==========================================
# 2. VALIDATION FUNCTION
# ==========================================

def validate_item(item):

    required_fields = [
        "item_name",
        "category",
        "cuisine",
        "food_type",
        "description",
        "price",
        "preparation_time",
        "spice_level",
        "availability",
        "restaurant_name"
    ]

    for field in required_fields:

        if field not in item:
            return f"Missing field: {field}"

        if isinstance(item[field], str) and not item[field].strip():
            return f"{field} cannot be empty"

    try:
        price = float(item["price"])
        preparation_time = int(item["preparation_time"])

    except (ValueError, TypeError):
        return "Price and preparation time must be valid numbers"

    if price <= 0:
        return "Price must be greater than 0"

    if preparation_time <= 0:
        return "Preparation time must be greater than 0"

    return None


# ==========================================
# 3. HOME API
# GET /
# ==========================================

@app.get("/")
def home():

    return {
        "message": "Welcome to Menu API"
    }


# ==========================================
# 4. GET ALL MENU ITEMS
# GET /menu
# ==========================================

@app.get("/menu")
def get_all_items():

    return menu_items


# ==========================================
# 5. FILTER MENU ITEMS
# GET /menu/filter
# ==========================================

# IMPORTANT: Keep this endpoint above /menu/{item_id}

@app.get("/menu/filter")
def filter_items(

    item_name: str = Query(None),
    category: str = Query(None),
    cuisine: str = Query(None),
    food_type: str = Query(None),
    availability: str = Query(None),
    spice_level: str = Query(None),
    min_price: float = Query(None),
    max_price: float = Query(None)

):

    results = []

    for item in menu_items:

        # Search by item name
        if item_name and item_name.lower() not in item["item_name"].lower():
            continue

        # Filter by category
        if category and item["category"].lower() != category.lower():
            continue

        # Filter by cuisine
        if cuisine and item["cuisine"].lower() != cuisine.lower():
            continue

        # Filter by food type
        if food_type and item["food_type"].lower() != food_type.lower():
            continue

        # Filter by availability
        if availability and item["availability"].lower() != availability.lower():
            continue

        # Filter by spice level
        if spice_level and item["spice_level"].lower() != spice_level.lower():
            continue

        # Minimum price
        if min_price is not None and item["price"] < min_price:
            continue

        # Maximum price
        if max_price is not None and item["price"] > max_price:
            continue

        results.append(item)

    return results


# ==========================================
# 6. GET SINGLE MENU ITEM
# GET /menu/{item_id}
# ==========================================

@app.get("/menu/{item_id}")
def get_one_item(item_id: int = Path(..., gt=0)):

    for item in menu_items:

        if item["id"] == item_id:

            return item

    return JSONResponse(
        status_code=404,
        content={"message": "Item not found"}
    )


# ==========================================
# 7. ADD NEW MENU ITEM
# POST /menu
# ==========================================

@app.post("/menu")
def add_item(item: dict = Body(...)):

    # Validate item details
    error = validate_item(item)

    if error:

        return JSONResponse(
            status_code=400,
            content={"message": error}
        )

    # Generate unique ID
    new_id = max(
        [food["id"] for food in menu_items],
        default=0
    ) + 1

    # Create new item
    new_item = {
        "id": new_id,
        "item_name": item["item_name"],
        "category": item["category"],
        "cuisine": item["cuisine"],
        "food_type": item["food_type"],
        "description": item["description"],
        "price": float(item["price"]),
        "preparation_time": int(item["preparation_time"]),
        "spice_level": item["spice_level"],
        "availability": item["availability"],
        "restaurant_name": item["restaurant_name"]
    }

    # Add item to menu list
    menu_items.append(new_item)

    return {
        "message": "Item added successfully",
        "item": new_item
    }


# ==========================================
# 8. UPDATE MENU ITEM
# PUT /menu/{item_id}
# ==========================================

@app.put("/menu/{item_id}")
def update_item(

    item_id: int,
    item: dict = Body(...)

):

    # Find existing item
    existing_item = None

    for food in menu_items:

        if food["id"] == item_id:

            existing_item = food
            break

    if existing_item is None:

        return JSONResponse(
            status_code=404,
            content={"message": "Item not found"}
        )

    # Validate new details before updating
    error = validate_item(item)

    if error:

        return JSONResponse(
            status_code=400,
            content={"message": error}
        )

    # Update item details
    updated_item = {

        "id": item_id,
        "item_name": item["item_name"],
        "category": item["category"],
        "cuisine": item["cuisine"],
        "food_type": item["food_type"],
        "description": item["description"],
        "price": float(item["price"]),
        "preparation_time": int(item["preparation_time"]),
        "spice_level": item["spice_level"],
        "availability": item["availability"],
        "restaurant_name": item["restaurant_name"]

    }

    existing_item.update(updated_item)

    return {
        "message": "Item updated successfully",
        "item": existing_item
    }


# ==========================================
# 9. DELETE MENU ITEM
# DELETE /menu/{item_id}
# ==========================================

@app.delete("/menu/{item_id}")
def delete_item(item_id: int):

    for index, item in enumerate(menu_items):

        if item["id"] == item_id:

            deleted_item = menu_items.pop(index)

            return {
                "message": "Item deleted successfully",
                "item": deleted_item
            }

    return JSONResponse(
        status_code=404,
        content={"message": "Item not found"}
    )
