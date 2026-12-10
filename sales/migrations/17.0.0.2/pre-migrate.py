def migrate(cr, version):
    # Grid rows whose product/customer was deleted: both are required from now on
    cr.execute("DELETE FROM sales_price_condition_product WHERE product_id IS NULL")
    cr.execute("DELETE FROM sales_price_condition_customer WHERE customer_id IS NULL")
