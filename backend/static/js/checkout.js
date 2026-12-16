// ==========================================
// SMARTCART CHECKOUT
// ==========================================

(function () {
    "use strict";

    let checkoutCart = [];

    function getCart() {
        try {
            return JSON.parse(
                localStorage.getItem("smartCart") || "[]"
            );
        } catch (error) {
            return [];
        }
    }

    function formatCurrency(amount) {
        return Number(amount || 0).toLocaleString("en-IN", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    }

    function setText(id, value) {
        const element = document.getElementById(id);

        if (element) {
            element.textContent = value;
        }
    }

    // ======================================
    // DISPLAY CART ITEMS
    // ======================================

    function displayCartItems() {

        const itemsContainer =
            document.getElementById("checkout-items");

        const checkoutForm =
            document.getElementById("checkout-form");

        if (!itemsContainer) return;

        checkoutCart = getCart();
        itemsContainer.innerHTML = "";

        if (checkoutCart.length === 0) {

            itemsContainer.textContent =
                "Your cart is empty. Please add products first.";

            if (checkoutForm) {
                checkoutForm.style.display = "none";
            }

            return;
        }

        if (checkoutForm) {
            checkoutForm.style.display = "block";
        }

        checkoutCart.forEach(item => {

            const row = document.createElement("div");

            row.className = "summary-row";

            const total =
                Number(item.price) * Number(item.quantity);

            row.textContent =
                `${item.name} × ${item.quantity} — ₹${formatCurrency(total)}`;

            itemsContainer.appendChild(row);
        });
    }

    // ======================================
    // FETCH PYTHON DISCOUNT CALCULATION
    // ======================================

    async function calculateDiscountPreview() {

        checkoutCart = getCart();

        if (checkoutCart.length === 0) return;

        setText("checkout-final", "Calculating...");

        try {

            const response = await fetch(
                "/api/discount-preview",
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        items: checkoutCart
                    })
                }
            );

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(
                    result.message || "Discount calculation failed."
                );
            }

            // Display Python-calculated values

            setText(
                "checkout-subtotal",
                formatCurrency(result.original_subtotal)
            );

            setText(
                "checkout-membership",
                result.membership
            );

            setText(
                "checkout-membership-discount",
                formatCurrency(result.membership_discount)
            );

            setText(
                "checkout-cart-discount",
                formatCurrency(result.cart_discount)
            );

            setText(
                "checkout-seasonal-discount",
                formatCurrency(result.seasonal_discount)
            );

            setText(
                "checkout-savings",
                formatCurrency(result.total_savings)
            );

            setText(
                "checkout-final",
                formatCurrency(result.final_amount)
            );

        } catch (error) {

            setText(
                "checkout-final",
                "Unable to calculate"
            );

            console.error(
                "Discount preview error:",
                error
            );
        }
    }

    // ======================================
    // PLACE ORDER
    // ======================================

    function initializeCheckout() {

        const checkoutForm =
            document.getElementById("checkout-form");

        if (!checkoutForm) return;

        checkoutForm.addEventListener(
            "submit",
            async function (event) {

                event.preventDefault();

                checkoutCart = getCart();

                if (checkoutCart.length === 0) {
                    alert("Your cart is empty!");
                    return;
                }

                const orderData = {

                    items: checkoutCart,

                    customer_name:
                        document.getElementById(
                            "customer-name"
                        ).value.trim(),

                    phone:
                        document.getElementById(
                            "phone"
                        ).value.trim(),

                    address:
                        document.getElementById(
                            "address"
                        ).value.trim(),

                    city:
                        document.getElementById(
                            "city"
                        ).value.trim(),

                    pincode:
                        document.getElementById(
                            "pincode"
                        ).value.trim(),

                    payment_method:
                        document.getElementById(
                            "payment-method"
                        ).value
                };

                const submitButton =
                    checkoutForm.querySelector(
                        'button[type="submit"]'
                    );

                submitButton.disabled = true;
                submitButton.textContent = "Placing Order...";

                try {

                    const response = await fetch(
                        "/api/place-order",
                        {
                            method: "POST",

                            headers: {
                                "Content-Type": "application/json"
                            },

                            body: JSON.stringify(orderData)
                        }
                    );

                    const result = await response.json();

                    if (!response.ok || !result.success) {
                        throw new Error(
                            result.message ||
                            "Order placement failed."
                        );
                    }

                    localStorage.removeItem("smartCart");

                    window.location.href =
                        "/order-successful";

                } catch (error) {

                    alert(error.message);

                    submitButton.disabled = false;

                    submitButton.textContent = "Place Order";
                }
            }
        );
    }

    // ======================================
    // INITIALIZE CHECKOUT
    // ======================================

    document.addEventListener(
        "DOMContentLoaded",
        function () {

            displayCartItems();

            initializeCheckout();

            calculateDiscountPreview();
        }
    );

})();