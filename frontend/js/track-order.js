// CUSTOMER ORDER TRACKING
document.getElementById("track-form").addEventListener("submit", async event => {
    event.preventDefault();

    const form = new FormData(event.currentTarget);

    const params = new URLSearchParams({
        order_number: form.get("order_number"),
        email: form.get("email")
    });

    const resultArea = document.getElementById("track-result");

    resultArea.textContent = "Checking order...";

    try {
        const data = await api("/api/order-status?" + params.toString());

        const order = data.order;

        resultArea.innerHTML = `
            <div class="order-card">

                <h3>${order.order_number}</h3>

                <p>
                    Order status:
                    <strong>${order.order_status}</strong>
                </p>

                <p>
                    Payment status:
                    <strong>${order.payment_status}</strong>
                </p>

                ${order.order_status === "Rejected" && order.rejection_reason ? `
                    <div class="rejection-notice">
                        <h4>Reason for Rejection</h4>
                        <p>${order.rejection_reason}</p>
                    </div>
                ` : ""}

                <p>Order total: ${money(order.total_amount)}</p>

                <p>Amount entered as paid: ${money(order.amount_paid)}</p>

                <h4>Products</h4>

                ${order.items.map(item => `
                    <p>
                        ${item.product_name} × ${item.quantity}
                        — ${money(item.unit_price)}
                    </p>
                `).join("")}

            </div>
        `;

    } catch (error) {
        resultArea.textContent = error.message;
    }
});