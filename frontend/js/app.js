
const CART_KEY = "auto_gear_cart";

const PAYMENT_HELP =
    "If you already sent your GCash payment, please contact 09276693439 and provide your GCash reference number. Our staff will verify your payment before assisting you. Please do not pay again until your transaction is checked.";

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

    count.textContent = getCart().reduce(
        (sum, item) => sum + item.quantity,
        0
    );
}

function money(value) {
    return "₱" + Number(value).toFixed(2);
}

async function api(path, options = {}) {
    let response;

    try {
        response = await fetch(path, {
            ...options,
            headers: {
                "Content-Type": "application/json",
                ...(options.headers || {})
            }
        });

    } catch (error) {
        if (path === "/api/orders") {
            throw new Error(
                "AUTO GEAR cannot connect to the server. " + PAYMENT_HELP
            );
        }

        throw new Error(
            "Cannot connect to the AUTO GEAR server. Please try again later."
        );
    }

    let data;

    try {
        data = await response.json();

    } catch (error) {
        if (path === "/api/orders") {
            throw new Error(
                "We could not confirm your order. " + PAYMENT_HELP
            );
        }

        throw new Error(
            "The server returned an invalid response. Please try again later."
        );
    }

    if (!response.ok || data.success === false) {
        throw new Error(data.error || "Something went wrong.");
    }

    return data;
}

document.addEventListener("DOMContentLoaded", updateCartCount);