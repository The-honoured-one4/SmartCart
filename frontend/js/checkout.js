// SmartCart Checkout Script
// Use a private scope to avoid conflicts with other JS files.

(function () {
    "use strict";

    let checkoutCart = [];

    function displayCheckout() {

        const itemsContainer = document.getElementById("checkout-items");
        const subtotalElement = document.getElementById("checkout-subtotal");
        const finalElement = document.getElementById("checkout-final");
        const checkoutForm = document.getElementById("checkout-form");

        if (!itemsContainer || !subtotalElement || !finalElement) {
            return;
        }

        checkoutCart = JSON.parse(
            localStorage.getItem("smartCart") || "[]"
        );

        itemsContainer.innerHTML = "";

        let subtotal = 0;

        if (checkoutCart.length === 0) {

            itemsContainer.innerHTML =
                "<p>Your cart is empty. Please add products first.</p>";

            if (checkoutForm) {
                checkoutForm.style.display = "none";
            }

            return;
        }

        checkoutCart.forEach(item => {

            const total = Number(item.price) * Number(item.quantity);

            subtotal += total;

            itemsContainer.innerHTML += `
                <div class="summary-row">
                    <span>${item.name} × ${item.quantity}</span>
                    <strong>₹${total.toLocaleString("en-IN")}</strong>
                </div>
            `;
        });

        subtotalElement.textContent =
            subtotal.toLocaleString("en-IN");

        finalElement.textContent =
            subtotal.toLocaleString("en-IN");
    }

    function initializeCheckout() {

        const checkoutForm = document.getElementById("checkout-form");

        if (!checkoutForm) {
            return;
        }

        checkoutForm.addEventListener("submit", function (event) {

            event.preventDefault();

            checkoutCart = JSON.parse(
                localStorage.getItem("smartCart") || "[]"
            );

            if (checkoutCart.length === 0) {
                alert("Your cart is empty!");
                return;
            }

            alert(
                "Checkout script is working. Backend order submission still needs to be connected."
            );

        });
    }

    document.addEventListener("DOMContentLoaded", function () {
        displayCheckout();
        initializeCheckout();
    });

})();