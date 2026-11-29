function showCart() {
    const cart = getCart();
    const area = document.getElementById("cart-items");

    if (!cart.length) {
        area.textContent = "Your cart is empty.";
        document.getElementById("cart-total").textContent = "";
        return;
    }

    area.innerHTML = cart.map((item, index) => `
        <div class="product-card">
            <strong>${item.product_name}</strong>
            <p>${money(item.price)} each</p>
            <label>Quantity
                <input type="number" min="1" value="${item.quantity}" onchange="changeQuantity(${index}, this.value)">
            </label>
            <button class="danger" onclick="removeItem(${index})">Remove</button>
        </div>
    `).join("");

    const total = cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
    document.getElementById("cart-total").textContent = "Total: " + money(total);
}

function changeQuantity(index, value) {
    const cart = getCart();
    const quantity = Number(value);
    if (!Number.isInteger(quantity) || quantity < 1) return;
    cart[index].quantity = quantity;
    saveCart(cart);
    showCart();
}

function removeItem(index) {
    const cart = getCart();
    cart.splice(index, 1);
    saveCart(cart);
    showCart();
}

showCart();
