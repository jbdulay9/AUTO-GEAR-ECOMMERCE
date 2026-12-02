import json
import secrets
import time
from http.server import HTTPServer, SimpleHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import urlparse, parse_qs

from config import HOST, PORT, FRONTEND_DIR, ADMIN_USERNAME, ADMIN_PASSWORD
from db import get_connection
from algorithms import merge_sort, binary_search_prefix
from doubly_linked_list import DoublyLinkedList
from order_queue import OrderQueue

admin_sessions = set()


class AutoGearHandler(SimpleHTTPRequestHandler):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIR), **kwargs)

    def send_json(self, status, data, extra_headers=None):
        body = json.dumps(data, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")

        if extra_headers:
            for name, value in extra_headers:
                self.send_header(name, value)

        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        raw_data = self.rfile.read(length)
        return json.loads(raw_data.decode("utf-8") or "{}")

    def get_session(self):
        cookie = SimpleCookie()
        cookie.load(self.headers.get("Cookie", ""))

        if "autogear_session" not in cookie:
            return None

        token = cookie["autogear_session"].value

        return token if token in admin_sessions else None

    def require_admin(self):
        return self.get_session() is not None

    # Safely roll back a database transaction.
    def rollback_safely(self, connection):
        if connection:
            try:
                connection.rollback()
            except Exception:
                print("Could not roll back the database transaction.")

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            self.path = "/index.html"
            return super().do_GET()

        if path == "/admin":
            self.path = "/admin.html"
            return super().do_GET()

        if path == "/admin.html":
            self.send_error(404)
            return

        if path == "/api/products":
            self.get_products(parse_qs(parsed.query))
            return

        if path == "/api/admin/orders":
            if not self.require_admin():
                self.send_json(401, {
                    "success": False,
                    "error": "Please log in as admin."
                })
                return

            self.get_admin_orders()
            return

        if path == "/api/admin/products":
            if not self.require_admin():
                self.send_json(401, {
                    "success": False,
                    "error": "Please log in as admin."
                })
                return

            self.get_admin_products()
            return

        if path == "/api/order-status":
            self.get_order_status(parse_qs(parsed.query))
            return

        return super().do_GET()

    # GET PRODUCTS
    def get_products(self, params):
        connection = None

        try:
            connection = get_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT
                    p.product_id,
                    p.product_name,
                    c.category_name AS category,
                    p.price,
                    p.stock,
                    p.description
                FROM products p
                JOIN categories c
                    ON p.category_id = c.category_id
            """)

            products = cursor.fetchall()
            cursor.close()

            search = params.get("search", [""])[0].strip()
            sort = params.get("sort", ["name"])[0]

            
            if search:
                start_time = time.perf_counter()

                sorted_names = merge_sort(
                    products,
                    key=lambda item: item["product_name"].lower()
                )

                merge_sort_time = time.perf_counter() - start_time

                start_time = time.perf_counter()

                products = binary_search_prefix(sorted_names, search)

                binary_search_time = time.perf_counter() - start_time

                print(f"Merge Sort Execution Time: {merge_sort_time:.8f} seconds")
                print(f"Binary Search Execution Time: {binary_search_time:.8f} seconds")


            
            start_time = time.perf_counter()

            if sort == "price-low":
                products = merge_sort(
                    products,
                    key=lambda item: float(item["price"])
                )

            elif sort == "price-high":
                products = merge_sort(
                    products,
                    key=lambda item: -float(item["price"])
                )

            else:
                products = merge_sort(
                    products,
                    key=lambda item: item["product_name"].lower()
                )

            sorting_time = time.perf_counter() - start_time

            print(f"Product Sorting Execution Time: {sorting_time:.8f} seconds")

            self.send_json(200, {
                "success": True,
                "products": products
            })

        except Exception as error:
            print("Product error:", error)

            self.send_json(500, {
                "success": False,
                "error": "Could not load products. Check MySQL and your products table."
            })

        finally:
            if connection:
                try:
                    if connection.is_connected():
                        connection.close()
                except Exception:
                    pass

    # GET ADMIN INVENTORY
    def get_admin_products(self):
        connection = None

        try:
            connection = get_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT
                    p.product_id,
                    p.product_name,
                    c.category_name AS category,
                    p.price,
                    p.stock
                FROM products p
                JOIN categories c
                    ON p.category_id = c.category_id
                ORDER BY p.product_name
            """)

            products = cursor.fetchall()
            cursor.close()

            self.send_json(200, {
                "success": True,
                "products": products
            })

        except Exception as error:
            print("Admin inventory error:", error)

            self.send_json(500, {
                "success": False,
                "error": "Could not load product inventory."
            })

        finally:
            if connection:
                try:
                    if connection.is_connected():
                        connection.close()
                except Exception:
                    pass

    # RESTOCK PRODUCT
    def restock_product(self):
        connection = None

        try:
            data = self.read_json()

            product_id = data.get("product_id")
            quantity = data.get("quantity")

            if type(product_id) is not int or product_id <= 0:
                raise ValueError("Invalid product.")

            if type(quantity) is not int or quantity <= 0:
                raise ValueError("Enter a valid stock quantity.")

            connection = get_connection()
            connection.start_transaction()

            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                "SELECT product_id, product_name, stock FROM products WHERE product_id = %s FOR UPDATE",
                (product_id,)
            )

            product = cursor.fetchone()

            if not product:
                raise ValueError("Product not found.")

            new_stock = int(product["stock"]) + quantity

            cursor.execute(
                "UPDATE products SET stock = %s WHERE product_id = %s",
                (new_stock, product_id)
            )

            connection.commit()
            cursor.close()

            self.send_json(200, {
                "success": True,
                "message": f"Successfully added {quantity} units to {product['product_name']}. New stock: {new_stock}."
            })

        except ValueError as error:
            self.rollback_safely(connection)

            self.send_json(400, {
                "success": False,
                "error": str(error)
            })

        except Exception as error:
            self.rollback_safely(connection)

            print("Restock error:", error)

            self.send_json(500, {
                "success": False,
                "error": "Could not update product stock."
            })

        finally:
            if connection:
                try:
                    if connection.is_connected():
                        connection.close()
                except Exception:
                    pass

    # UPDATE PRODUCT PRICE
    def update_product_price(self):
        connection = None

        try:
            data = self.read_json()

            product_id = data.get("product_id")
            price = data.get("price")

            if type(product_id) is not int or product_id <= 0:
                raise ValueError("Invalid product.")

            if type(price) not in [int, float] or price <= 0:
                raise ValueError("Enter a valid product price.")

            connection = get_connection()
            connection.start_transaction()

            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                "SELECT product_id, product_name FROM products WHERE product_id = %s FOR UPDATE",
                (product_id,)
            )

            product = cursor.fetchone()

            if not product:
                raise ValueError("Product not found.")

            cursor.execute(
                "UPDATE products SET price = %s WHERE product_id = %s",
                (round(price, 2), product_id)
            )

            connection.commit()
            cursor.close()

            self.send_json(200, {
                "success": True,
                "message": f"Successfully updated the price of {product['product_name']} to ₱{price:,.2f}."
            })

        except ValueError as error:
            self.rollback_safely(connection)

            self.send_json(400, {
                "success": False,
                "error": str(error)
            })

        except Exception as error:
            self.rollback_safely(connection)

            print("Price update error:", error)

            self.send_json(500, {
                "success": False,
                "error": "Could not update product price."
            })

        finally:
            if connection:
                try:
                    if connection.is_connected():
                        connection.close()
                except Exception:
                    pass

    def do_POST(self):
        path = urlparse(self.path).path

        if path == "/api/orders":
            self.create_order()
            return

        if path == "/api/admin/login":
            self.admin_login()
            return

        if path == "/api/admin/logout":
            token = self.get_session()

            if token:
                admin_sessions.discard(token)

            self.send_json(
                200,
                {"success": True},
                [("Set-Cookie", "autogear_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict")]
            )
            return

        if path.startswith("/api/admin/orders/") and path.endswith("/status"):
            if not self.require_admin():
                self.send_json(401, {
                    "success": False,
                    "error": "Please log in as admin."
                })
                return

            self.update_order_status(path)
            return

        if path == "/api/admin/restock":
            if not self.require_admin():
                self.send_json(401, {
                    "success": False,
                    "error": "Please log in as admin."
                })
                return

            self.restock_product()
            return

        if path == "/api/admin/update-price":
            if not self.require_admin():
                self.send_json(401, {
                    "success": False,
                    "error": "Please log in as admin."
                })
                return

            self.update_product_price()
            return

        self.send_json(404, {
            "success": False,
            "error": "Page not found."
        })

    # ADMIN LOGIN
    def admin_login(self):
        try:
            data = self.read_json()

            if data.get("username") != ADMIN_USERNAME or data.get("password") != ADMIN_PASSWORD:
                self.send_json(401, {
                    "success": False,
                    "error": "Incorrect username or password."
                })
                return

            token = secrets.token_urlsafe(24)
            admin_sessions.add(token)

            self.send_json(
                200,
                {"success": True},
                [("Set-Cookie", f"autogear_session={token}; Path=/; HttpOnly; SameSite=Strict")]
            )

        except Exception:
            self.send_json(400, {
                "success": False,
                "error": "Could not process login."
            })

    # CREATE ORDER
    def create_order(self):
        connection = None

        try:
            data = self.read_json()

            name = data.get("customer_name", "").strip()
            email = data.get("customer_email", "").strip()
            phone = data.get("customer_phone", "").strip()
            address = data.get("delivery_address", "").strip()
            reference = data.get("gcash_reference", "").strip()
            amount_paid = float(data.get("amount_paid", 0))
            raw_items = data.get("items", [])

            if not all([name, email, phone, address, reference]):
                self.send_json(400, {
                    "success": False,
                    "error": "Please complete all checkout fields."
                })
                return

            cart = DoublyLinkedList()

            for item in raw_items:
                product_id = int(item["product_id"])
                quantity = int(item["quantity"])

                if product_id <= 0 or quantity <= 0:
                    raise ValueError("Invalid product or quantity.")

                cart.add(product_id, quantity)

            items = cart.to_list()

            if not items:
                self.send_json(400, {
                    "success": False,
                    "error": "Your cart is empty."
                })
                return

            connection = get_connection()
            connection.start_transaction()

            cursor = connection.cursor(dictionary=True)

            total = 0
            checked_items = []

            for item in items:
                cursor.execute(
                    "SELECT product_id, product_name, price, stock FROM products WHERE product_id = %s FOR UPDATE",
                    (item["product_id"],)
                )

                product = cursor.fetchone()

                if not product:
                    raise ValueError("A product in your cart no longer exists.")

                if item["quantity"] > int(product["stock"]):
                    raise ValueError(f"Not enough stock for {product['product_name']}.")

                subtotal = float(product["price"]) * item["quantity"]
                total += subtotal

                checked_items.append({
                    "product_id": product["product_id"],
                    "quantity": item["quantity"],
                    "price": product["price"]
                })

            if amount_paid <= 0:
                raise ValueError("Please enter the amount you paid.")

            cursor.execute(
                """INSERT INTO customers
                   (customer_name, customer_email, customer_phone, delivery_address)
                   VALUES (%s, %s, %s, %s)""",
                (name, email, phone, address)
            )

            customer_id = cursor.lastrowid

            cursor.execute(
                """INSERT INTO orders (customer_id, total_amount, order_status)
                   VALUES (%s, %s, 'Pending Verification')""",
                (customer_id, total)
            )

            order_id = cursor.lastrowid

            for item in checked_items:
                cursor.execute(
                    """INSERT INTO order_items
                       (order_id, product_id, quantity, unit_price)
                       VALUES (%s, %s, %s, %s)""",
                    (order_id, item["product_id"], item["quantity"], item["price"])
                )

                cursor.execute(
                    "UPDATE products SET stock = stock - %s WHERE product_id = %s",
                    (item["quantity"], item["product_id"])
                )

            cursor.execute(
                """INSERT INTO payments
                   (order_id, payment_method, gcash_reference, amount_paid, payment_status)
                   VALUES (%s, 'GCash', %s, %s, 'Pending Verification')""",
                (order_id, reference, amount_paid)
            )

            connection.commit()
            cursor.close()

            self.send_json(200, {
                "success": True,
                "order_number": f"AG-{order_id:06d}",
                "order_total": round(total, 2),
                "amount_paid": round(amount_paid, 2),
                "message": "Order submitted. Your payment is waiting for staff verification."
            })

        except ValueError as error:
            self.rollback_safely(connection)

            self.send_json(400, {
                "success": False,
                "error": str(error)
            })

        except MemoryError as error:
            self.rollback_safely(connection)

            print("Memory Error:", error)

            self.send_json(503, {
                "success": False,
                "error": (
                    "The system currently has insufficient memory "
                    "to process your order. Please try again later. "
                    "If you have already sent your GCash payment, "
                    "contact 09276693439 and provide your GCash reference number. "
                    "Please do not pay again until your transaction is checked."
                )
            })

        except Exception as error:
            self.rollback_safely(connection)

            print("Order error:", error)

            self.send_json(500, {
                "success": False,
                "error": (
                    "We could not confirm that your order was saved. "
                    "If you already sent your GCash payment, please contact "
                    "09276693439 and provide your GCash reference number. "
                    "Our staff will verify your payment before assisting you. "
                    "Please do not pay again until your transaction is checked."
                )
            })

        finally:
            if connection:
                try:
                    if connection.is_connected():
                        connection.close()
                except Exception:
                    pass

    # GET ADMIN ORDERS
        # GET ADMIN ORDERS
    def get_admin_orders(self):
        connection = None

        try:
            connection = get_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT o.order_id, o.order_date, o.total_amount, o.order_status,
                       o.rejection_reason,
                       c.customer_name, c.customer_email, c.customer_phone,
                       c.delivery_address, p.gcash_reference, p.amount_paid,
                       p.payment_status
                FROM orders o
                JOIN customers c ON o.customer_id = c.customer_id
                JOIN payments p ON o.order_id = p.order_id
                ORDER BY o.order_id DESC
            """)

            orders = cursor.fetchall()

            # BUILD THE PENDING ORDER VERIFICATION QUEUE
            order_queue = OrderQueue()

            # Collect orders that are awaiting verification.
            pending_orders = [
                order for order in orders
                if order["order_status"] == "Pending Verification"
            ]

            # Reverse the pending orders so the oldest enters first.
            pending_orders.reverse()

            # Add pending orders to the FIFO Queue.
            for order in pending_orders:
                order_queue.enqueue(order)

            # Retrieve pending orders in FIFO order.
            queued_pending_orders = []

            while not order_queue.is_empty():
                queued_pending_orders.append(order_queue.dequeue())

            # Keep previously reviewed orders after pending orders.
            other_orders = [
                order for order in orders
                if order["order_status"] != "Pending Verification"
            ]

            # Display pending orders first, followed by reviewed orders.
            orders = queued_pending_orders + other_orders

            for order in orders:
                
                cursor.execute("""
                    SELECT p.product_name, oi.quantity, oi.unit_price
                    FROM order_items oi
                    JOIN products p ON oi.product_id = p.product_id
                    WHERE oi.order_id = %s
                """, (order["order_id"],))

                order["items"] = cursor.fetchall()
                order["order_number"] = f"AG-{order['order_id']:06d}"

            cursor.close()

            self.send_json(200, {
                "success": True,
                "orders": orders
            })

        except Exception as error:
            print("Admin orders error:", error)

            self.send_json(500, {
                "success": False,
                "error": "Could not load orders."
            })

        finally:
            if connection:
                try:
                    if connection.is_connected():
                        connection.close()
                except Exception:
                    pass

    # CHECK ORDER STATUS
    def get_order_status(self, params):
        order_number = params.get("order_number", [""])[0].strip().upper()
        email = params.get("email", [""])[0].strip().lower()

        if not order_number.startswith("AG-") or not email:
            self.send_json(400, {
                "success": False,
                "error": "Enter your order number and checkout email."
            })
            return

        try:
            order_id = int(order_number[3:])

        except ValueError:
            self.send_json(400, {
                "success": False,
                "error": "Invalid order number."
            })
            return

        connection = None

        try:
            connection = get_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT o.order_id, o.total_amount, o.order_status,
                       o.rejection_reason,
                       c.customer_email, p.amount_paid, p.payment_status
                FROM orders o
                JOIN customers c ON o.customer_id = c.customer_id
                JOIN payments p ON o.order_id = p.order_id
                WHERE o.order_id = %s
            """, (order_id,))

            order = cursor.fetchone()

            if not order or order["customer_email"].lower() != email:
                self.send_json(404, {
                    "success": False,
                    "error": "We could not find an order matching those details."
                })
                return

            cursor.execute("""
                SELECT p.product_name, oi.quantity, oi.unit_price
                FROM order_items oi
                JOIN products p ON oi.product_id = p.product_id
                WHERE oi.order_id = %s
            """, (order_id,))

            order["items"] = cursor.fetchall()

            order.pop("customer_email", None)
            order["order_number"] = order_number

            cursor.close()

            self.send_json(200, {
                "success": True,
                "order": order
            })

        except Exception as error:
            print("Order tracking error:", error)

            self.send_json(500, {
                "success": False,
                "error": "Could not check this order."
            })

        finally:
            if connection:
                try:
                    if connection.is_connected():
                        connection.close()
                except Exception:
                    pass

    # APPROVE OR REJECT ORDER
    def update_order_status(self, path):
        connection = None
        cursor = None

        try:
            order_id = int(path.split("/")[-2])
            data = self.read_json()

            status = data.get("status")
            reason_category = data.get("reason_category", "").strip()
            rejection_reason = data.get("rejection_reason", "").strip()

            allowed_reasons = [
                "Outside Delivery Coverage",
                "Payment Verification Failed",
                "Invalid Customer Information",
                "Product Unavailable",
                "Other"
            ]

            if status not in ["Approved", "Rejected"]:
                self.send_json(400, {
                    "success": False,
                    "error": "Choose Approved or Rejected."
                })
                return

            if status == "Rejected":

                if reason_category not in allowed_reasons:
                    self.send_json(400, {
                        "success": False,
                        "error": "Choose a valid rejection reason."
                    })
                    return

                if not rejection_reason:
                    self.send_json(400, {
                        "success": False,
                        "error": "Please provide an explanation for the customer."
                    })
                    return

            connection = get_connection()
            connection.start_transaction()

            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT order_status
                FROM orders
                WHERE order_id = %s
                FOR UPDATE
                """,
                (order_id,)
            )

            order = cursor.fetchone()

            if not order:
                raise ValueError("Order not found.")

            if order["order_status"] != "Pending Verification":
                raise ValueError("This order has already been reviewed.")

            if status == "Rejected":

                cursor.execute(
                    """
                    SELECT product_id, quantity
                    FROM order_items
                    WHERE order_id = %s
                    """,
                    (order_id,)
                )

                items = cursor.fetchall()

                for item in items:
                    cursor.execute(
                        """
                        UPDATE products
                        SET stock = stock + %s
                        WHERE product_id = %s
                        """,
                        (item["quantity"], item["product_id"])
                    )

                cursor.execute(
                    """
                    UPDATE orders
                    SET order_status = %s,
                        rejection_reason = %s
                    WHERE order_id = %s
                    """,
                    (status, rejection_reason, order_id)
                )

            else:

                cursor.execute(
                    """
                    UPDATE orders
                    SET order_status = %s,
                        rejection_reason = NULL
                    WHERE order_id = %s
                    """,
                    (status, order_id)
                )

            cursor.execute(
                """
                UPDATE payments
                SET payment_status = %s
                WHERE order_id = %s
                """,
                (status, order_id)
            )

            connection.commit()

            self.send_json(200, {
                "success": True,
                "message": f"Order {status.lower()}."
            })

        except ValueError as error:
            self.rollback_safely(connection)

            self.send_json(400, {
                "success": False,
                "error": str(error)
            })

        except Exception as error:
            self.rollback_safely(connection)

            print("Status update error:", error)

            self.send_json(500, {
                "success": False,
                "error": "Could not update this order."
            })

        finally:
            if cursor:
                try:
                    cursor.close()
                except Exception:
                    pass

            if connection:
                try:
                    if connection.is_connected():
                        connection.close()
                except Exception:
                    pass

    def log_message(self, format_string, *args):
        print("[AUTO GEAR]", format_string % args)


def main():
    server = HTTPServer((HOST, PORT), AutoGearHandler)

    print(f"AUTO GEAR is running at http://{HOST}:{PORT}")
    print(f"Admin page: http://{HOST}:{PORT}/admin")
    print("Press Ctrl+C to stop.")

    try:
        server.serve_forever()

    except KeyboardInterrupt:
        print("\nAUTO GEAR server stopped.")

    finally:
        server.server_close()


if __name__ == "__main__":
    main()