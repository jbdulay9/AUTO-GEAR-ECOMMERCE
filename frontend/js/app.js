const CART_KEY = "auto_gear_cart";

function getCart() {
    return JSON.parse(localStorage.getItem(CART_KEY) || "[]");
}

function saveCart(cart) {
    localStorage.setItem(CART_KEY, JSON.stringify(cart));
    updateCartCount();
}

function updateCartCount() {
    const count = document.getElementById("cart-count");
    if (!count) return;
    count.textContent = getCart().reduce((sum, item) => sum + item.quantity, 0);
}

function money(value) {
    return "₱" + Number(value).toFixed(2);
}

async function api(path, options = {}) {
    const response = await fetch(path, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        }
    });
    const data = await response.json();
    if (!response.ok || data.success === false) {
        throw new Error(data.error || "Something went wrong.");
    }
    return data;
}

document.addEventListener("DOMContentLoaded", updateCartCount);
