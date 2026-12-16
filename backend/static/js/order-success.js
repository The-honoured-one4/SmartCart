// SmartCart Order Confirmation

async function displayOrder() {

    try {

        const response = await fetch("/api/last-order");

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error("No recent order found.");
        }

        const order = result.order;

        document.getElementById("order-id").textContent =
            order.order_id;

        document.getElementById("customer-name").textContent =
            order.customer_name;

        document.getElementById("delivery-address").textContent =
            order.delivery_address;

        document.getElementById("payment-method").textContent =
            order.payment_method;

        document.getElementById("order-status").textContent =
            order.order_status;

        document.getElementById("order-total").textContent =
            Number(order.order_total).toFixed(2);

    } catch (error) {

        document.querySelector(".success-container").innerHTML =
            "<h2>No recent order found.</h2>" +
            '<a href="/">Return to Home</a>';
    }
}

displayOrder();