# E-Commerce Order Management System

A desktop e-commerce order-processing and inventory application built with Python 3, Tkinter and SQLite.

## Features
- Customer registration and login with salted PBKDF2 password hashes
- Product catalogue, category display and search
- Shopping cart: add, update and remove items; calculate subtotals
- Checkout validates stock and saves the order, order items, payment record and stock changes in one SQLite transaction
- Customer order history and order-item details
- Administrator dashboard, product CRUD and order-status management

## Requirements
- Python 3
- Tkinter (included with most standard Python installations)
- SQLite (included through Python's `sqlite3` module)

No third-party Python packages are required.

## Run
Open a terminal in this folder and run:

```bash
py ecommerce_app.py
```

The `ecommerce.db` database is created automatically on first run and is stored beside the Python files.

## Demo administrator account
- Username: `admin`
- Password: `admin123`

Change the demo administrator password before using the application with real customer data. The project is intended for academic demonstration; payment options marked Demo do not process real payments.

## Project files
- `ecommerce_app.py` — Tkinter screens and user workflows
- `database.py` — SQLite schema, authentication and database operations
- `schema.sql` — schema reference file
- `ecommerce.db` — created automatically at runtime

## Important scope note
This is a local desktop application. It does not include a live payment gateway, courier API, web hosting or multi-warehouse support.
