"""SQLite data layer for the E-Commerce Order Management System."""
import sqlite3
import hashlib
import hmac
import os
from pathlib import Path

DB_PATH = Path(__file__).with_name("ecommerce.db")


def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def hash_password(password, salt=None):
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 180_000)
    return salt.hex() + "$" + digest.hex()


def verify_password(password, stored):
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 180_000)
        return hmac.compare_digest(actual.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL COLLATE NOCASE UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT NOT NULL COLLATE NOCASE UNIQUE,
            description TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            description TEXT DEFAULT '',
            unit_price REAL NOT NULL CHECK(unit_price >= 0),
            stock_quantity INTEGER NOT NULL CHECK(stock_quantity >= 0),
            FOREIGN KEY(category_id) REFERENCES categories(category_id)
        );
        CREATE TABLE IF NOT EXISTS cart_items (
            cart_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            UNIQUE(customer_id, product_id),
            FOREIGN KEY(customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE,
            FOREIGN KEY(product_id) REFERENCES products(product_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            order_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            total_amount REAL NOT NULL CHECK(total_amount >= 0),
            order_status TEXT NOT NULL DEFAULT 'Pending',
            FOREIGN KEY(customer_id) REFERENCES customers(customer_id)
        );
        CREATE TABLE IF NOT EXISTS order_items (
            order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            unit_price REAL NOT NULL CHECK(unit_price >= 0),
            FOREIGN KEY(order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
            FOREIGN KEY(product_id) REFERENCES products(product_id)
        );
        CREATE TABLE IF NOT EXISTS payments (
            payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL UNIQUE,
            payment_method TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount >= 0),
            payment_status TEXT NOT NULL DEFAULT 'Pending',
            FOREIGN KEY(order_id) REFERENCES orders(order_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS admins (
            admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL
        );
        """)
        if con.execute("SELECT COUNT(*) FROM admins").fetchone()[0] == 0:
            con.execute("INSERT INTO admins(username,password_hash) VALUES(?,?)", ("admin", hash_password("admin123")))
        if con.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
            cats = [("Electronics", "Electronic devices and accessories"), ("Fashion", "Clothing and accessories"),
                    ("Home & Kitchen", "Home and kitchen products"), ("Books", "Books and stationery")]
            con.executemany("INSERT INTO categories(category_name,description) VALUES(?,?)", cats)
            cat_ids = {r["category_name"]: r["category_id"] for r in con.execute("SELECT * FROM categories")}
            samples = [
                (cat_ids["Electronics"], "Wireless Mouse", "2.4 GHz wireless computer mouse", 1800, 25),
                (cat_ids["Electronics"], "USB-C Cable", "1 metre charging and data cable", 650, 40),
                (cat_ids["Electronics"], "Bluetooth Headphones", "Over-ear wireless headphones", 4200, 12),
                (cat_ids["Fashion"], "Cotton T-Shirt", "Regular fit cotton T-shirt", 1200, 30),
                (cat_ids["Fashion"], "Backpack", "Everyday school and travel backpack", 2500, 15),
                (cat_ids["Home & Kitchen"], "Water Bottle", "Reusable 1 litre bottle", 550, 35),
                (cat_ids["Home & Kitchen"], "Coffee Mug", "Ceramic  ceramic mug", 400, 50),
                (cat_ids["Books"], "Notebook", "A4 ruled notebook", 300, 60),
            ]
            con.executemany("INSERT INTO products(category_id,product_name,description,unit_price,stock_quantity) VALUES(?,?,?,?,?)", samples)


def register_customer(name, email, password):
    with connect() as con:
        con.execute("INSERT INTO customers(full_name,email,password_hash) VALUES(?,?,?)",
                    (name.strip(), email.strip().lower(), hash_password(password)))
        return con.execute("SELECT customer_id,full_name,email FROM customers WHERE email=?", (email.strip().lower(),)).fetchone()


def login_customer(email, password):
    with connect() as con:
        row = con.execute("SELECT * FROM customers WHERE email=? COLLATE NOCASE", (email.strip(),)).fetchone()
        if row and verify_password(password, row["password_hash"]):
            return {"customer_id": row["customer_id"], "full_name": row["full_name"], "email": row["email"]}
    return None


def login_admin(username, password):
    with connect() as con:
        row = con.execute("SELECT * FROM admins WHERE username=?", (username.strip(),)).fetchone()
        if row and verify_password(password, row["password_hash"]):
            return {"admin_id": row["admin_id"], "username": row["username"]}
    return None


def list_products(search=""):
    with connect() as con:
        term = f"%{search.strip()}%"
        return con.execute("""SELECT p.*, c.category_name FROM products p JOIN categories c USING(category_id)
            WHERE p.product_name LIKE ? OR c.category_name LIKE ? ORDER BY p.product_name""", (term, term)).fetchall()


def list_categories():
    with connect() as con:
        return con.execute("SELECT * FROM categories ORDER BY category_name").fetchall()


def save_product(product_id, category_id, name, description, price, stock):
    with connect() as con:
        if product_id:
            con.execute("UPDATE products SET category_id=?,product_name=?,description=?,unit_price=?,stock_quantity=? WHERE product_id=?",
                        (category_id, name, description, price, stock, product_id))
        else:
            con.execute("INSERT INTO products(category_id,product_name,description,unit_price,stock_quantity) VALUES(?,?,?,?,?)",
                        (category_id, name, description, price, stock))


def delete_product(product_id):
    with connect() as con:
        con.execute("DELETE FROM products WHERE product_id=?", (product_id,))


def add_to_cart(customer_id, product_id, quantity):
    with connect() as con:
        product = con.execute("SELECT stock_quantity FROM products WHERE product_id=?", (product_id,)).fetchone()
        if not product or quantity < 1:
            raise ValueError("Choose a valid product and quantity.")
        existing = con.execute("SELECT quantity FROM cart_items WHERE customer_id=? AND product_id=?", (customer_id, product_id)).fetchone()
        new_qty = quantity + (existing["quantity"] if existing else 0)
        if new_qty > product["stock_quantity"]:
            raise ValueError("Requested quantity exceeds available stock.")
        con.execute("""INSERT INTO cart_items(customer_id,product_id,quantity) VALUES(?,?,?)
            ON CONFLICT(customer_id,product_id) DO UPDATE SET quantity=excluded.quantity""", (customer_id, product_id, new_qty))


def get_cart(customer_id):
    with connect() as con:
        return con.execute("""SELECT ci.cart_item_id,ci.product_id,ci.quantity,p.product_name,p.unit_price,
            p.stock_quantity,ci.quantity*p.unit_price AS subtotal FROM cart_items ci JOIN products p USING(product_id)
            WHERE ci.customer_id=? ORDER BY p.product_name""", (customer_id,)).fetchall()


def update_cart_item(customer_id, cart_item_id, quantity):
    if quantity < 1:
        raise ValueError("Quantity must be at least 1.")
    with connect() as con:
        row = con.execute("""SELECT ci.product_id,p.stock_quantity FROM cart_items ci JOIN products p USING(product_id)
            WHERE ci.cart_item_id=? AND ci.customer_id=?""", (cart_item_id, customer_id)).fetchone()
        if not row:
            raise ValueError("Cart item not found.")
        if quantity > row["stock_quantity"]:
            raise ValueError("Quantity exceeds available stock.")
        con.execute("UPDATE cart_items SET quantity=? WHERE cart_item_id=?", (quantity, cart_item_id))


def remove_cart_item(customer_id, cart_item_id):
    with connect() as con:
        con.execute("DELETE FROM cart_items WHERE cart_item_id=? AND customer_id=?", (cart_item_id, customer_id))


def checkout(customer_id, payment_method):
    con = connect()
    try:
        con.execute("BEGIN IMMEDIATE")
        items = con.execute("""SELECT ci.product_id,ci.quantity,p.product_name,p.unit_price,p.stock_quantity
            FROM cart_items ci JOIN products p USING(product_id) WHERE ci.customer_id=?""", (customer_id,)).fetchall()
        if not items:
            raise ValueError("Your cart is empty.")
        for item in items:
            if item["quantity"] > item["stock_quantity"]:
                raise ValueError(f"Insufficient stock for {item['product_name']}.")
        total = sum(item["quantity"] * item["unit_price"] for item in items)
        cur = con.execute("INSERT INTO orders(customer_id,total_amount,order_status) VALUES(?,?,'Pending')", (customer_id, total))
        order_id = cur.lastrowid
        for item in items:
            con.execute("INSERT INTO order_items(order_id,product_id,quantity,unit_price) VALUES(?,?,?,?)",
                        (order_id, item["product_id"], item["quantity"], item["unit_price"]))
            changed = con.execute("UPDATE products SET stock_quantity=stock_quantity-? WHERE product_id=? AND stock_quantity>=?",
                                  (item["quantity"], item["product_id"], item["quantity"]))
            if changed.rowcount != 1:
                raise ValueError(f"Stock changed for {item['product_name']}. Please try again.")
        payment_status = "Pending" if payment_method == "Cash on Delivery" else "Recorded (Demo)"
        con.execute("INSERT INTO payments(order_id,payment_method,amount,payment_status) VALUES(?,?,?,?)",
                    (order_id, payment_method, total, payment_status))
        con.execute("DELETE FROM cart_items WHERE customer_id=?", (customer_id,))
        con.commit()
        return order_id, total
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def customer_orders(customer_id):
    with connect() as con:
        return con.execute("""SELECT o.*,p.payment_method,p.payment_status FROM orders o
            LEFT JOIN payments p USING(order_id) WHERE o.customer_id=? ORDER BY o.order_id DESC""", (customer_id,)).fetchall()


def order_details(order_id):
    with connect() as con:
        return con.execute("""SELECT oi.quantity,oi.unit_price,pr.product_name,oi.quantity*oi.unit_price subtotal
            FROM order_items oi JOIN products pr USING(product_id) WHERE oi.order_id=?""", (order_id,)).fetchall()


def admin_orders():
    with connect() as con:
        return con.execute("""SELECT o.*,c.full_name,c.email,p.payment_method,p.payment_status FROM orders o
            JOIN customers c USING(customer_id) LEFT JOIN payments p USING(order_id) ORDER BY o.order_id DESC""").fetchall()


def update_order_status(order_id, status):
    allowed = ("Pending", "Confirmed", "Processing", "Shipped", "Delivered", "Cancelled")
    if status not in allowed:
        raise ValueError("Invalid order status.")
    with connect() as con:
        con.execute("UPDATE orders SET order_status=? WHERE order_id=?", (status, order_id))


def dashboard_stats():
    with connect() as con:
        return {
            "customers": con.execute("SELECT COUNT(*) FROM customers").fetchone()[0],
            "products": con.execute("SELECT COUNT(*) FROM products").fetchone()[0],
            "orders": con.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
            "revenue": con.execute("SELECT COALESCE(SUM(total_amount),0) FROM orders WHERE order_status!='Cancelled'").fetchone()[0],
            "low_stock": con.execute("SELECT COUNT(*) FROM products WHERE stock_quantity<5").fetchone()[0],
        }
