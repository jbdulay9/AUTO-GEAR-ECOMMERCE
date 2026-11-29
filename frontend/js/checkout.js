const form = document.getElementById("checkout-form");
const message = document.getElementById("checkout-message");
const cart = getCart();

const total = cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
document.getElementById("checkout-summary").innerHTML =
    `<h3>Order total: ${money(total)}</h3>`;

if (!cart.length) {
    form.hidden = false;
    message.textContent = "Your cart is empty. Add products before checking out.";
}

form.addEventListener("submit", async event => {
    event.preventDefault();

    const formData = new FormData(form);
    const order = {
        customer_name: formData.get("customer_name"),
        customer_email: formData.get("customer_email"),
        customer_phone: formData.get("customer_phone"),
        delivery_address: formData.get("delivery_address"),
        gcash_reference: formData.get("gcash_reference"),
        amount_paid: Number(formData.get("amount_paid")),
        items: cart.map(item => ({
            product_id: item.product_id,
            quantity: item.quantity
        }))
    };

    try {
        const result = await api("/api/orders", {
            method: "POST",
            body: JSON.stringify(order)
        });

        saveCart([]);
        form.hidden = true;
        message.className = "message success";
        message.innerHTML = `Order submitted! Your order number is <strong>${result.order_number}</strong>.
            Save this number. Track your order using this number and your checkout email.`;
    } catch (error) {
        message.textContent = error.message;
    }
});
