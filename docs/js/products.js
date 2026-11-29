const productList = document.getElementById("product-list");
const searchInput = document.getElementById("search");
const sortSelect = document.getElementById("sort");

async function loadProducts() {
    productList.innerHTML = "Loading products...";
    try {
        const params = new URLSearchParams({
            search: searchInput.value.trim(),
            sort: sortSelect.value
        });
        const data = await api("/api/products?" + params.toString());
        if (!data.products.length) {
            productList.textContent = "No products found.";
            return;
        }

        productList.innerHTML = data.products.map(product => `
            <div class="product-card">
                <h3>${escapeText(product.product_name)}</h3>
                <p>${escapeText(product.description || "")}</p>
                <p>Category: ${escapeText(product.category || "General")}</p>
                <p><strong>${money(product.price)}</strong></p>
                <p>Stock: ${product.stock}</p>
                <button onclick="addToCart(${product.product_id}, '${escapeText(product.product_name).replace(/'/g, "\\'")}', ${Number(product.price)}, ${Number(product.stock)})">Add to Cart</button>
            </div>
        `).join("");
    } catch (error) {
        productList.textContent = error.message;
    }
}

function escapeText(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[character]));
}

function addToCart(id, name, price, stock) {
    const cart = getCart();
    const existing = cart.find(item => item.product_id === id);
    if (existing) {
        if (existing.quantity >= stock) {
            alert("You cannot add more than the available stock.");
            return;
        }
        existing.quantity += 1;
    } else {
        if (stock < 1) {
            alert("This product is out of stock.");
            return;
        }
        cart.push({ product_id: id, product_name: name, price: price, quantity: 1 });
    }
    saveCart(cart);
    alert("Added to cart.");
}

document.getElementById("search-button").addEventListener("click", loadProducts);
sortSelect.addEventListener("change", loadProducts);
loadProducts();
