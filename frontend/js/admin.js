
const loginPanel = document.getElementById("login-panel");
const adminPanel = document.getElementById("admin-panel");
const loginForm = document.getElementById("login-form");

// ADMIN LOGIN
loginForm.addEventListener("submit", async event => {
    event.preventDefault();

    const form = new FormData(loginForm);

    try {
        await api("/api/admin/login", {
            method: "POST",
            body: JSON.stringify({
                username: form.get("username"),
                password: form.get("password")
            })
        });

        loginPanel.hidden = true;
        adminPanel.hidden = false;

        loadOrders();
        loadInventory();

    } catch (error) {
        document.getElementById("login-message").textContent = error.message;
    }
});


// LOAD CUSTOMER ORDERS
async function loadOrders() {
    const area = document.getElementById("orders-list");

    area.textContent = "Loading orders...";

    try {
        const data = await api("/api/admin/orders");

        if (!data.orders.length) {
            area.textContent = "No customer orders yet.";
            return;
        }

        area.innerHTML = data.orders.map(order => `
            <div class="order-card">
                <h3>${order.order_number} — ${order.customer_name}</h3>

                <p>Email: ${order.customer_email}</p>
                <p>Phone: ${order.customer_phone}</p>
                <p>Delivery address: ${order.delivery_address}</p>
                <p>Order date: ${order.order_date}</p>

                <h4>Products ordered</h4>

                ${order.items.map(item => `
                    <p>${item.product_name} × ${item.quantity} — ${money(item.unit_price)}</p>
                `).join("")}

                <p><strong>Order total: ${money(order.total_amount)}</strong></p>

                <p>GCash reference: ${order.gcash_reference}</p>
                <p>Customer says paid: ${money(order.amount_paid)}</p>

                <p>Payment status: <strong>${order.payment_status}</strong></p>
                <p>Order status: <strong>${order.order_status}</strong></p>

                ${order.order_status === "Pending Verification" ? `
                    <button onclick="changeStatus(${order.order_id}, 'Approved')">
                        Approve
                    </button>

                    <button class="danger" onclick="changeStatus(${order.order_id}, 'Rejected')">
                        Reject
                    </button>
                ` : ""}
            </div>
        `).join("");

    } catch (error) {
        area.textContent = error.message;
    }
}


// APPROVE OR REJECT ORDER
async function changeStatus(id, status) {

    if (!confirm(`Are you sure you want to ${status.toLowerCase()} this order? Check the GCash transaction first.`)) {
        return;
    }

    try {
        await api(`/api/admin/orders/${id}/status`, {
            method: "POST",
            body: JSON.stringify({ status })
        });

        loadOrders();
        loadInventory();

    } catch (error) {
        document.getElementById("admin-message").textContent = error.message;
    }
}


// LOAD PRODUCT INVENTORY
async function loadInventory() {
    const area = document.getElementById("inventory-list");
    const restockSelect = document.getElementById("restock-product");
    const priceSelect = document.getElementById("price-product");

    area.textContent = "Loading inventory...";

    try {
        const data = await api("/api/admin/products");

        if (!data.products.length) {
            area.textContent = "No products available.";

            restockSelect.innerHTML = '<option value="">No products available</option>';
            priceSelect.innerHTML = '<option value="">No products available</option>';

            return;
        }

        // DISPLAY INVENTORY
        area.innerHTML = data.products.map(product => `
            <div class="order-card">
                <h3>${product.product_name}</h3>
                <p>Category: ${product.category}</p>
                <p>Price: ${money(product.price)}</p>
                <p>Available Stock: <strong>${product.stock}</strong></p>
            </div>
        `).join("");

        // RESTOCK PRODUCT DROPDOWN
        restockSelect.innerHTML = `
            <option value="">Select a product</option>
            ${data.products.map(product => `
                <option value="${product.product_id}">
                    ${product.product_name} (${product.stock} in stock)
                </option>
            `).join("")}
        `;

        // EDIT PRICE DROPDOWN
        priceSelect.innerHTML = `
            <option value="">Select a product</option>
            ${data.products.map(product => `
                <option value="${product.product_id}">
                    ${product.product_name} - ${money(product.price)}
                </option>
            `).join("")}
        `;

    } catch (error) {
        area.textContent = error.message;
    }
}


// RESTOCK PRODUCT
document.getElementById("restock-form").addEventListener("submit", async event => {
    event.preventDefault();

    const productId = document.getElementById("restock-product").value;
    const quantity = Number(document.getElementById("restock-quantity").value);
    const message = document.getElementById("restock-message");

    if (!productId || !Number.isSafeInteger(quantity) || quantity <= 0) {
        message.textContent = "Please select a product and enter a valid quantity.";
        return;
    }

    if (!confirm(`Add ${quantity} units to this product's stock?`)) {
        return;
    }

    try {
        const data = await api("/api/admin/restock", {
            method: "POST",
            body: JSON.stringify({
                product_id: Number(productId),
                quantity: quantity
            })
        });

        message.textContent = data.message;

        document.getElementById("restock-form").reset();

        loadInventory();

    } catch (error) {
        message.textContent = error.message;
    }
});


// UPDATE PRODUCT PRICE
document.getElementById("price-form").addEventListener("submit", async event => {
    event.preventDefault();

    const productId = document.getElementById("price-product").value;
    const price = Number(document.getElementById("new-price").value);
    const message = document.getElementById("price-message");

    if (!productId || !Number.isFinite(price) || price <= 0) {
        message.textContent = "Please select a product and enter a valid price.";
        return;
    }

    if (!confirm(`Change this product's price to ${money(price)}?`)) {
        return;
    }

    try {
        const data = await api("/api/admin/update-price", {
            method: "POST",
            body: JSON.stringify({
                product_id: Number(productId),
                price: price
            })
        });

        message.textContent = data.message;

        document.getElementById("price-form").reset();

        loadInventory();

    } catch (error) {
        message.textContent = error.message;
    }
});


// REFRESH BUTTONS
document.getElementById("refresh-orders").addEventListener("click", loadOrders);

document.getElementById("refresh-inventory").addEventListener("click", loadInventory);


// ADMIN LOGOUT
document.getElementById("logout").addEventListener("click", async () => {

    try {
        await api("/api/admin/logout", {
            method: "POST",
            body: "{}"
        });

    } finally {
        adminPanel.hidden = true;
        loginPanel.hidden = false;
    }
});