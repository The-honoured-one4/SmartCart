def calculate_discount(subtotal, membership="Guest", seasonal_active=False):

    # Step 1: Validate the original cart subtotal
    subtotal = float(subtotal)

    if subtotal < 0:
        raise ValueError("Cart subtotal cannot be negative.")

    # Step 2: Membership discount rates
    membership_rates = {
        "Guest": 0.00,
        "Member": 0.10,
        "Premium": 0.20
    }

    if membership not in membership_rates:
        raise ValueError("Invalid membership category.")

    membership_rate = membership_rates[membership]

    # Step 3: Calculate membership discount
    membership_discount = subtotal * membership_rate

    amount_after_membership = subtotal - membership_discount

    # Step 4: Select cart-value discount
    # The slab is based on the ORIGINAL subtotal.
    if subtotal > 4000:
        cart_rate = 0.04
    elif subtotal > 3000:
        cart_rate = 0.03
    else:
        cart_rate = 0.00

    # Step 5: Calculate cart-value discount
    cart_discount = amount_after_membership * cart_rate

    amount_after_cart = amount_after_membership - cart_discount

    # Step 6: Calculate seasonal discount
    if seasonal_active:
        seasonal_rate = 0.05
    else:
        seasonal_rate = 0.00

    seasonal_discount = amount_after_cart * seasonal_rate

    # Step 7: Calculate final payable amount
    final_amount = amount_after_cart - seasonal_discount

    # Step 8: Calculate total savings
    total_savings = subtotal - final_amount

    # Step 9: Return the complete discount breakdown
    return {
        "original_subtotal": round(subtotal, 2),
        "membership": membership,
        "membership_discount": round(membership_discount, 2),
        "cart_discount": round(cart_discount, 2),
        "seasonal_discount": round(seasonal_discount, 2),
        "total_savings": round(total_savings, 2),
        "final_amount": round(final_amount, 2)
    }


# Test the discount engine independently
if __name__ == "__main__":

    result = calculate_discount(
        subtotal=5000,
        membership="Premium",
        seasonal_active=True
    )

    print("\nSMARTCART DISCOUNT CALCULATION")
    print("--------------------------------")

    print("Original Subtotal: ₹", result["original_subtotal"])
    print("Membership: ", result["membership"])
    print("Membership Discount: ₹", result["membership_discount"])
    print("Cart Discount: ₹", result["cart_discount"])
    print("Seasonal Discount: ₹", result["seasonal_discount"])
    print("Total Savings: ₹", result["total_savings"])
    print("Final Payable Amount: ₹", result["final_amount"])