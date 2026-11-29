const loginPanel = document.getElementById("login-panel");
const adminPanel = document.getElementById("admin-panel");
const loginForm = document.getElementById("login-form");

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
    } catch (error) {
        document.getElementById("login-message").textContent = error.message;
    }
});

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
                ${order.items.map(item => `<p>${item.product_name} × ${item.quantity} — ${money(item.unit_price)}</p>`).join("")}
                <p><strong>Order total: ${money(order.total_amount)}</strong></p>
                <p>GCash reference: ${order.gcash_reference}</p>
                <p>Customer says paid: ${money(order.amount_paid)}</p>
                <p>Payment status: <strong>${order.payment_status}</strong></p>
                <p>Order status: <strong>${order.order_status}</strong></p>
                ${order.order_status === "Pending Verification" ? `
                    <button onclick="changeStatus(${order.order_id}, 'Approved')">Approve</button>
                    <button class="danger" onclick="changeStatus(${order.order_id}, 'Rejected')">Reject</button>
                ` : ""}
            </div>
        `).join("");
    } catch (error) {
        area.textContent = error.message;
    }
}

async function changeStatus(id, status) {
    if (!confirm(`Are you sure you want to ${status.toLowerCase()} this order? Check the GCash transaction first.`)) return;

    try {
        await api(`/api/admin/orders/${id}/status`, {
            method: "POST",
            body: JSON.stringify({ status })
        });
        loadOrders();
    } catch (error) {
        document.getElementById("admin-message").textContent = error.message;
    }
}

document.getElementById("refresh-orders").addEventListener("click", loadOrders);

document.getElementById("logout").addEventListener("click", async () => {
    try {
        await api("/api/admin/logout", { method: "POST", body: "{}" });
    } finally {
        adminPanel.hidden = true;
        loginPanel.hidden = false;
    }
});
