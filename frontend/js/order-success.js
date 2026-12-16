// Retrieve saved order
const order = JSON.parse(
    localStorage.getItem("smartCartOrder")
);


// Check whether an order exists
if (order) {

    document.getElementById("order-id").textContent =
        order.orderId;

    document.getElementById("customer-name").textContent =
        order.customerName;

    document.getElementById("delivery-address").textContent =
        order.address + ", " + order.city + " - " + order.pincode;

    document.getElementById("payment-method").textContent =
        order.paymentMethod;

    document.getElementById("order-status").textContent =
        order.orderStatus;

    document.getElementById("order-total").textContent =
        order.subtotal.toLocaleString("en-IN");

} else {

    document.querySelector(".success-container").innerHTML = `
        <h2>No Order Found</h2>
        <p>Please place an order before viewing this page.</p>
        <a href="product.html">Continue Shopping</a>
    `;

}