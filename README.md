SmartCart – E-Commerce Discount Engine

1. Project Overview

SmartCart is a Python-based e-commerce web application developed using Flask. It provides product browsing, shopping cart management, customer registration, login, checkout, and automated discount calculation.

2. Technologies Used

- Python
- Flask
- HTML
- CSS
- JavaScript
- SQLite
- Visual Studio Code

3. Main Features

- Customer registration and login
- Admin login and dashboard
- Product management
- Shopping cart
- Membership-based discounts
- Cart-value-based discounts
- Seasonal discounts
- Checkout and order placement
- Order storage in SQLite database
- Admin order viewing

4. Discount Rules

- Guest: 0%
- Member: 10%
- Premium: 20%
- Seasonal discount: 5% when activated
- Cart above ₹3,000: additional 3%
- Cart above ₹4,000: additional 4%

Discounts are calculated sequentially.

5. Project Structure

The project contains a Flask backend, Python modules, HTML templates, static CSS/JavaScript files, and an SQLite database.

6. How to Run

1. Open the backend folder in VS Code.
2. Open the terminal.
3. Run "python app.py".
4. Open "http://127.0.0.1:5000" in your browser.

7. Database

SmartCart uses SQLite to store customer accounts, products, orders, and order items.

8. Conclusion

SmartCart demonstrates the development of a full-stack e-commerce application using Python and Flask, with an automated discount engine and database integration.