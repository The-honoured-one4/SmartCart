import os
import secrets
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from modules.database import initialize_database, get_connection
from modules.discount_engine import calculate_discount

import uuid
import json
from datetime import datetime

# ==========================================
# FLASK CONFIGURATION
# ==========================================

app = Flask(__name__)

app.secret_key = "smartcart-development-secret-key"

# Change to True to test seasonal discounts.
SEASONAL_OFFER_ACTIVE = False

initialize_database()


# ==========================================
# DATABASE SCHEMA UPDATES
# ==========================================

def update_order_schema():

    connection = get_connection()

    try:
        columns = [
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(orders)"
            ).fetchall()
        ]

        if "user_id" not in columns:
            connection.execute(
                "ALTER TABLE orders ADD COLUMN user_id INTEGER"
            )

        if "created_at" not in columns:
            connection.execute(
                "ALTER TABLE orders ADD COLUMN created_at TEXT"
            )

        connection.commit()

    finally:
        connection.close()


update_order_schema()


# ==========================================
# ADMIN AUTHENTICATION
# ==========================================

def is_admin():

    if "user_id" not in session:
        return False

    connection = get_connection()

    try:
        admin = connection.execute(
            "SELECT role FROM users WHERE id = ?",
            (session["user_id"],)
        ).fetchone()

        return admin is not None and admin["role"] == "admin"

    finally:
        connection.close()


def require_admin():

    if "user_id" not in session:
        flash("Please log in first.")
        return False

    if not is_admin():
        flash("Administrator access required.")
        return False

    return True


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():

    return render_template("index.html")


# ==========================================
# PRODUCT PAGE
# ==========================================

@app.route("/product")
def product():

    connection = get_connection()

    try:
        products = connection.execute(
            "SELECT * FROM products ORDER BY id"
        ).fetchall()

    finally:
        connection.close()

    return render_template(
        "product.html",
        products=products
    )


# ==========================================
# REGISTRATION
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        membership = request.form.get("membership", "Member")

        if not all([name, email, username, password]):
            flash("Please fill in all required fields.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        if membership not in ["Member", "Premium"]:
            flash("Invalid membership category.")
            return redirect(url_for("register"))

        password_hash = generate_password_hash(password)

        connection = get_connection()

        try:
            connection.execute("""
                INSERT INTO users
                (name, email, username, password_hash, membership, role)
                VALUES (?, ?, ?, ?, ?, 'customer')
            """, (
                name,
                email,
                username,
                password_hash,
                membership
            ))

            connection.commit()

            flash("Registration successful! Please log in.")
            return redirect(url_for("login"))

        except Exception:
            flash("Username or email already exists.")

        finally:
            connection.close()

    return render_template("register.html")


# ==========================================
# LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        connection = get_connection()

        try:
            user = connection.execute("""
                SELECT *
                FROM users
                WHERE username = ?
            """, (username,)).fetchone()

        finally:
            connection.close()

        if user and check_password_hash(
            user["password_hash"], password
        ):

            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["membership"] = user["membership"]

            flash("Login successful!")

            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))

            return redirect(url_for("home"))

        flash("Invalid username or password.")

    return render_template("login.html")


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()

    flash("You have been logged out.")

    return redirect(url_for("home"))


# ==========================================
# CART PAGE
# ==========================================

@app.route("/cart")
def cart():

    return render_template("cart.html")


# ==========================================
# CHECKOUT PAGE
# ==========================================

@app.route("/checkout")
def checkout():

    return render_template("checkout.html")


# ==========================================
# VERIFY CART PRODUCTS
# ==========================================

def get_verified_cart(items):

    if not isinstance(items, list) or not items:
        raise ValueError("Your cart is empty.")

    connection = get_connection()

    verified_items = []
    quantities = {}

    try:

        for item in items:

            if not isinstance(item, dict):
                raise ValueError("Invalid cart item.")

            product_id = int(
                item.get("id", item.get("product_id"))
            )

            quantity = int(item.get("quantity", 1))

            if quantity <= 0:
                raise ValueError("Invalid product quantity.")

            quantities[product_id] = (
                quantities.get(product_id, 0) + quantity
            )

        for product_id, quantity in quantities.items():

            product = connection.execute("""
                SELECT * FROM products
                WHERE id = ?
            """, (product_id,)).fetchone()

            if product is None:
                raise ValueError("A product is no longer available.")

            if quantity > product["stock"]:
                raise ValueError(
                    "Insufficient stock for " + product["name"]
                )

            verified_items.append({
                "id": product["id"],
                "product_id": product["id"],
                "name": product["name"],
                "price": float(product["price"]),
                "quantity": quantity,
                "stock": product["stock"],
                "line_total": round(
                    float(product["price"]) * quantity, 2
                )
            })

        return verified_items

    finally:
        connection.close()


# ==========================================
# CALCULATE COMPLETE ORDER
# ==========================================

def calculate_order(items):

    verified_items = get_verified_cart(items)

    subtotal = sum(
        item["line_total"] for item in verified_items
    )

    membership = session.get("membership", "Guest")

    result = calculate_discount(
        subtotal=subtotal,
        membership=membership,
        seasonal_active=SEASONAL_OFFER_ACTIVE
    )

    result["items"] = verified_items
    result["subtotal"] = round(subtotal, 2)

    return result


# ==========================================
# CHECKOUT PREVIEW API
# ==========================================

@app.route("/api/checkout-preview", methods=["POST"])
def checkout_preview():

    try:

        data = request.get_json(silent=True) or {}

        items = data.get("items", data.get("cart", []))

        result = calculate_order(items)

        return jsonify({
            "success": True,
            "items": result["items"],
            "subtotal": result["original_subtotal"],
            "membership": result["membership"],
            "membership_discount": result["membership_discount"],
            "cart_discount": result["cart_discount"],
            "seasonal_discount": result["seasonal_discount"],
            "total_savings": result["total_savings"],
            "final_amount": result["final_amount"],
            "discounts": result
        })

    except (ValueError, TypeError) as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

# ==========================================
# DISCOUNT PREVIEW API
# ==========================================

@app.route("/api/discount-preview", methods=["POST"])
def discount_preview():

    data = request.get_json(silent=True) or {}
    items = data.get("items", [])

    try:
        result = calculate_order(items)

        return jsonify({
            "success": True,
            "membership": result["membership"],
            "original_subtotal": result["original_subtotal"],
            "membership_discount": result["membership_discount"],
            "cart_discount": result["cart_discount"],
            "seasonal_discount": result["seasonal_discount"],
            "total_savings": result["total_savings"],
            "final_amount": result["final_amount"]
        })

    except (ValueError, TypeError) as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:

        app.logger.exception("Discount preview failed")

        return jsonify({
            "success": False,
            "message": "Unable to calculate discount."
        }), 500
# ==========================================
# PLACE ORDER API
# ==========================================

@app.route("/api/place-order", methods=["POST"])
def place_order():

    data = request.get_json(silent=True)

    if data is None:
        data = request.form.to_dict()

    items = data.get("items", data.get("cart", []))

    if isinstance(items, str):
        try:
            items = json.loads(items)
        except ValueError:
            return jsonify({
                "success": False,
                "message": "Invalid cart information."
            }), 400

    customer_name = (
        data.get("customer_name")
        or data.get("name", "")
    ).strip()

    phone = data.get("phone", "").strip()
    address = data.get("address", "").strip()
    city = data.get("city", "").strip()
    pincode = data.get("pincode", "").strip()

    payment_method = data.get("payment_method", "")

    if not all([
        customer_name,
        phone,
        address,
        city,
        pincode,
        payment_method
    ]):

        return jsonify({
            "success": False,
            "message": "Please complete all delivery details."
        }), 400

    if payment_method not in [
        "Cash on Delivery",
        "Demo Online Payment"
    ]:

        return jsonify({
            "success": False,
            "message": "Invalid payment method."
        }), 400

    connection = get_connection()

    try:

        result = calculate_order(items)

        order_number = "SC-" + uuid.uuid4().hex[:10].upper()

        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO orders (
                user_id,
                order_number,
                customer_name,
                phone,
                address,
                city,
                pincode,
                payment_method,
                subtotal,
                membership_discount,
                cart_discount,
                seasonal_discount,
                total,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session.get("user_id"),
            order_number,
            customer_name,
            phone,
            address,
            city,
            pincode,
            payment_method,
            result["original_subtotal"],
            result["membership_discount"],
            result["cart_discount"],
            result["seasonal_discount"],
            result["final_amount"],
            "Processing"
        ))

        order_id = cursor.lastrowid

        for item in result["items"]:

            cursor.execute("""
                INSERT INTO order_items (
                    order_id,
                    product_id,
                    product_name,
                    price,
                    quantity
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                order_id,
                item["id"],
                item["name"],
                item["price"],
                item["quantity"]
            ))

            cursor.execute("""
                UPDATE products
                SET stock = stock - ?
                WHERE id = ? AND stock >= ?
            """, (
                item["quantity"],
                item["id"],
                item["quantity"]
            ))

            if cursor.rowcount != 1:
                raise ValueError(
                    "Stock changed. Please review your cart."
                )

        connection.commit()

        session["last_order_id"] = order_id

        return jsonify({
            "success": True,
            "message": "Order placed successfully!",
            "order_id": order_id,
            "order_number": order_number,
            "total": result["final_amount"],
            "final_amount": result["final_amount"]
        })

    except (ValueError, TypeError) as error:

        connection.rollback()

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:

        connection.rollback()

        app.logger.exception("Order placement failed")

        return jsonify({
            "success": False,
            "message": "Unable to place order. Please try again."
        }), 500

    finally:
        connection.close()


# ==========================================
# ORDER SUCCESS PAGE
# ==========================================

@app.route("/order-successful")
def order_successful():

    return render_template("order-successful.html")


# ==========================================
# LAST ORDER API
# ==========================================

@app.route("/api/last-order")
def last_order():

    order_id = session.get("last_order_id")

    if not order_id:
        return jsonify({
            "success": False,
            "message": "No recent order found."
        }), 404

    connection = get_connection()

    try:
        order = connection.execute("""
            SELECT *
            FROM orders
            WHERE id = ?
        """, (order_id,)).fetchone()

        if order is None:
            return jsonify({
                "success": False,
                "message": "Order not found."
            }), 404

        items = connection.execute("""
            SELECT *
            FROM order_items
            WHERE order_id = ?
        """, (order_id,)).fetchall()

        return jsonify({
            "success": True,
            "order": dict(order),
            "items": [dict(item) for item in items]
        })

    finally:
        connection.close()


# ==========================================
# CUSTOMER DASHBOARD
# ==========================================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        flash("Please log in to view your dashboard.")
        return redirect(url_for("login"))

    connection = get_connection()

    try:
        user = connection.execute("""
            SELECT *
            FROM users
            WHERE id = ?
        """, (session["user_id"],)).fetchone()

        if user is None:
            session.clear()
            return redirect(url_for("login"))

        orders = connection.execute("""
            SELECT *,
                   COALESCE(created_at, 'Date unavailable') AS order_date
            FROM orders
            WHERE user_id = ?
            ORDER BY id DESC
        """, (session["user_id"],)).fetchall()

        statistics = connection.execute("""
            SELECT
                COUNT(*) AS total_orders,
                COALESCE(SUM(total), 0) AS total_spending
            FROM orders
            WHERE user_id = ?
        """, (session["user_id"],)).fetchone()

        last_order = connection.execute("""
            SELECT status
            FROM orders
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 1
        """, (session["user_id"],)).fetchone()

    finally:
        connection.close()

    last_order_status = (
        last_order["status"] if last_order else "No orders yet"
    )

    return render_template(
        "dashboard.html",
        user=user,
        orders=orders,
        total_orders=statistics["total_orders"],
        total_spending=statistics["total_spending"],
        last_order_status=last_order_status
    )


# ==========================================
# ORDER DETAILS
# ==========================================

@app.route("/order-details/<int:order_id>")
def order_details(order_id):

    if "user_id" not in session:
        flash("Please log in to view order details.")
        return redirect(url_for("login"))

    connection = get_connection()

    try:
        order = connection.execute("""
            SELECT *,
                   COALESCE(created_at, 'Date unavailable') AS order_date
            FROM orders
            WHERE id = ? AND user_id = ?
        """, (
            order_id,
            session["user_id"]
        )).fetchone()

        if order is None:
            flash("Order not found.")
            return redirect(url_for("dashboard"))

        items = connection.execute("""
            SELECT *
            FROM order_items
            WHERE order_id = ?
        """, (order_id,)).fetchall()

    finally:
        connection.close()

    return render_template(
        "order-details.html",
        order=order,
        items=items
    )


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.route("/admin")
def admin_dashboard():

    if not require_admin():
        return redirect(
            url_for("login")
            if "user_id" not in session
            else url_for("home")
        )

    connection = get_connection()

    try:
        admin = connection.execute("""
            SELECT name FROM users
            WHERE id = ?
        """, (session["user_id"],)).fetchone()

        total_products = connection.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        total_customers = connection.execute("""
            SELECT COUNT(*) FROM users
            WHERE role = 'customer'
        """).fetchone()[0]

        total_orders = connection.execute(
            "SELECT COUNT(*) FROM orders"
        ).fetchone()[0]

        total_sales = connection.execute("""
            SELECT COALESCE(SUM(total), 0)
            FROM orders
        """).fetchone()[0]

    finally:
        connection.close()

    return render_template(
        "admin.html",
        admin_name=admin["name"],
        total_products=total_products,
        total_customers=total_customers,
        total_orders=total_orders,
        total_sales=total_sales
    )
# ==========================================
# MANAGE PRODUCTS PAGE
# ==========================================

@app.route("/admin/products")
def manage_products():

    if not require_admin():
        return redirect(
            url_for("login")
            if "user_id" not in session
            else url_for("home")
        )

    connection = get_connection()

    try:
        products = connection.execute("""
            SELECT *
            FROM products
            ORDER BY id DESC
        """).fetchall()

    finally:
        connection.close()

    return render_template(
        "manage-products.html",
        products=products
    )
# ==========================================
# ADMIN ORDER MANAGEMENT
# ==========================================

@app.route("/admin/orders")
def admin_orders():

    if not require_admin():
        return redirect(
            url_for("login")
            if "user_id" not in session
            else url_for("home")
        )

    connection = get_connection()

    try:
        orders = connection.execute("""
            SELECT *
            FROM orders
            ORDER BY id DESC
        """).fetchall()

    finally:
        connection.close()

    return render_template(
        "admin-orders.html",
        orders=orders
    )


@app.route("/admin/order/<int:order_id>")
def admin_order_details(order_id):

    if not require_admin():
        return redirect(
            url_for("login")
            if "user_id" not in session
            else url_for("home")
        )

    connection = get_connection()

    try:
        order = connection.execute("""
            SELECT *
            FROM orders
            WHERE id = ?
        """, (order_id,)).fetchone()

        if order is None:
            flash("Order not found.")
            return redirect(url_for("admin_orders"))

        items = connection.execute("""
            SELECT *
            FROM order_items
            WHERE order_id = ?
        """, (order_id,)).fetchall()

        return render_template(
            "order-details.html",
            order=order,
            items=items
        )

    finally:
        connection.close()
# ==========================================
# ADD PRODUCT
# ==========================================

@app.route("/admin/products/add", methods=["POST"])
def add_product():

    if not require_admin():
        return redirect(
            url_for("login")
            if "user_id" not in session
            else url_for("home")
        )

    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()

    try:
        price = float(request.form.get("price", ""))
        stock = int(request.form.get("stock", ""))

    except (ValueError, TypeError):

        flash("Please enter a valid price and stock.")
        return redirect(url_for("manage_products"))

    if (
        not name
        or not description
        or price <= 0
        or stock < 0
    ):

        flash("Please enter valid product details.")
        return redirect(url_for("manage_products"))

    connection = get_connection()

    try:
        connection.execute("""
            INSERT INTO products
            (name, price, description, stock)
            VALUES (?, ?, ?, ?)
        """, (
            name,
            price,
            description,
            stock
        ))

        connection.commit()
        flash("Product added successfully!")

    except Exception:

        connection.rollback()
        app.logger.exception("Adding product failed")
        flash("Unable to add product.")

    finally:
        connection.close()

    return redirect(url_for("manage_products"))


# ==========================================
# EDIT PRODUCT
# ==========================================

@app.route(
    "/admin/products/edit/<int:product_id>",
    methods=["GET", "POST"]
)
def edit_product(product_id):

    if not require_admin():
        return redirect(
            url_for("login")
            if "user_id" not in session
            else url_for("home")
        )

    connection = get_connection()

    try:
        product = connection.execute("""
            SELECT *
            FROM products
            WHERE id = ?
        """, (product_id,)).fetchone()

        if product is None:
            flash("Product not found.")
            return redirect(url_for("manage_products"))

        if request.method == "POST":

            name = request.form.get("name", "").strip()
            description = request.form.get("description", "").strip()

            try:
                price = float(request.form.get("price", ""))
                stock = int(request.form.get("stock", ""))

            except (ValueError, TypeError):
                flash("Enter a valid price and stock.")
                return redirect(
                    url_for("edit_product", product_id=product_id)
                )

            if (
                not name
                or not description
                or price <= 0
                or stock < 0
            ):
                flash("Please enter valid product details.")
                return redirect(
                    url_for("edit_product", product_id=product_id)
                )

            connection.execute("""
                UPDATE products
                SET name = ?,
                    price = ?,
                    description = ?,
                    stock = ?
                WHERE id = ?
            """, (
                name,
                price,
                description,
                stock,
                product_id
            ))

            connection.commit()

            flash("Product updated successfully!")
            return redirect(url_for("manage_products"))

        return render_template(
            "edit-product.html",
            product=product
        )

    finally:
        connection.close()


# ==========================================
# DELETE PRODUCT
# ==========================================

@app.route(
    "/admin/products/delete/<int:product_id>",
    methods=["POST"]
)
def delete_product(product_id):

    if not require_admin():
        return redirect(
            url_for("login")
            if "user_id" not in session
            else url_for("home")
        )

    connection = get_connection()

    try:
        product = connection.execute("""
            SELECT id
            FROM products
            WHERE id = ?
        """, (product_id,)).fetchone()

        if product is None:
            flash("Product not found.")
            return redirect(url_for("manage_products"))

        # Preserve products already used in order history.
        ordered = connection.execute("""
            SELECT COUNT(*)
            FROM order_items
            WHERE product_id = ?
        """, (product_id,)).fetchone()[0]

        if ordered > 0:
            flash(
                "This product belongs to an order history. "
                "It cannot be deleted."
            )
            return redirect(url_for("manage_products"))

        connection.execute("""
            DELETE FROM products
            WHERE id = ?
        """, (product_id,))

        connection.commit()

        flash("Product deleted successfully!")

    except Exception:

        connection.rollback()
        app.logger.exception("Deleting product failed")
        flash("Unable to delete this product.")

    finally:
        connection.close()

    return redirect(url_for("manage_products"))
# ==========================================
# TEMPORARY ADMIN SETUP
# REMOVE AFTER USE
# ==========================================

@app.route("/temporary-admin-setup", methods=["GET", "POST"])
def temporary_admin_setup():

    if "user_id" not in session:
        return "Please log in first.", 401

    setup_token = os.environ.get("ADMIN_SETUP_TOKEN")

    if not setup_token:
        return "Admin setup is disabled.", 403

    if request.method == "POST":

        submitted_token = request.form.get("token", "")

        if not secrets.compare_digest(
            submitted_token,
            setup_token
        ):
            return "Invalid setup token.", 403

        connection = get_connection()

        try:
            connection.execute(
                "UPDATE users SET role = 'admin' WHERE id = ?",
                (session["user_id"],)
            )

            connection.commit()

            return "Administrator access successfully granted! You can now open /admin."

        finally:
            connection.close()

    return """
    <h2>SmartCart Admin Setup</h2>
    <form method="POST">
        <label>Enter setup token:</label>
        <input type="password" name="token" required>
        <button type="submit">Activate Administrator</button>
    </form>
    """

# ==========================================
# RUN SMARTCART
# ==========================================

if __name__ == "__main__":

    print("\n========== REGISTERED ROUTES ==========")

    for rule in app.url_map.iter_rules():
        print(rule, "->", rule.endpoint)

    print("========================================\n")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )