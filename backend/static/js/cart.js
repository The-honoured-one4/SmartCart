// Load cart from browser storage
let smartCartItems = JSON.parse(localStorage.getItem("smartCart")) || [];

// Add products to cart
const addButtons = document.querySelectorAll(".add-to-cart");

addButtons.forEach(button => {

    button.addEventListener("click", function () {

        const id = this.dataset.id;
        const name = this.dataset.name;
        const price = Number(this.dataset.price);

        const existingProduct = cart.find(item => item.id === id);

        if (existingProduct) {
            existingProduct.quantity++;
        } else {
            cart.push({
                id: id,
                name: name,
                price: price,
                quantity: 1
            });
        }

        localStorage.setItem("smartCart", JSON.stringify(cart));

        alert(name + " added to your cart!");

    });

});


// Display products on cart page
function displayCart() {

    const cartItems = document.getElementById("cart-items");
    const subtotalElement = document.getElementById("cart-subtotal");

    if (!cartItems || !subtotalElement) {
        return;
    }

    cart = JSON.parse(localStorage.getItem("smartCart")) || [];

    cartItems.innerHTML = "";

    let subtotal = 0;

    if (cart.length === 0) {
        cartItems.innerHTML = "<p>Your cart is empty.</p>";
        subtotalElement.textContent = "0";
        return;
    }

    cart.forEach((item, index) => {

        const itemTotal = item.price * item.quantity;

        subtotal += itemTotal;

        cartItems.innerHTML += `
            <div class="cart-item">

                <div>
                    <h3>${item.name}</h3>
                    <p>Price: ₹${item.price}</p>
                </div>

                <div>
                    <button onclick="changeQuantity(${index}, -1)">-</button>
                    <span>${item.quantity}</span>
                    <button onclick="changeQuantity(${index}, 1)">+</button>
                </div>

                <p>₹${itemTotal}</p>

                <button onclick="removeProduct(${index})">
                    Remove
                </button>

            </div>
        `;
    });

    subtotalElement.textContent =
        subtotal.toLocaleString("en-IN");
}


// Change product quantity
function changeQuantity(index, change) {

    cart = JSON.parse(localStorage.getItem("smartCart")) || [];

    cart[index].quantity += change;

    if (cart[index].quantity <= 0) {
        cart.splice(index, 1);
    }

    localStorage.setItem("smartCart", JSON.stringify(cart));

    displayCart();
}


// Remove product
function removeProduct(index) {

    cart = JSON.parse(localStorage.getItem("smartCart")) || [];

    cart.splice(index, 1);

    localStorage.setItem("smartCart", JSON.stringify(cart));

    displayCart();
}


// Run when page loads
displayCart();