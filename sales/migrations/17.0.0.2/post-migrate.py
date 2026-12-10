"""Price conditions: move the header rules into the product and customer grids.

Until 0.1 a condition had one price/discount/minimum quantity in its header and
applied to all, a category of, or specific products and customers. Now it
applies to exactly the products and customers listed in its grids and each
product row has its own price, discount and minimum quantity.
"""


def migrate(cr, version):
    # Grid rows that the old "apply on" setting ignored would become active
    cr.execute("""
        DELETE FROM sales_price_condition_product l USING sales_price_condition c
        WHERE l.price_id = c.id AND c.applied_on IS DISTINCT FROM 'product'
    """)
    cr.execute("""
        DELETE FROM sales_price_condition_customer l USING sales_price_condition c
        WHERE l.price_id = c.id AND c.customer_applied_on IS DISTINCT FROM 'customer'
    """)

    # "All" and "category" become explicit rows
    cr.execute("""
        INSERT INTO sales_price_condition_product (price_id, product_id)
        SELECT c.id, p.id
        FROM sales_price_condition c
        JOIN sales_products p ON p.sales_ok AND (
            c.applied_on = 'all'
            OR c.applied_on = 'category' AND EXISTS (
                SELECT 1 FROM sales_price_condition_sales_product_category_rel r
                WHERE r.sales_price_condition_id = c.id
                AND r.sales_product_category_id = p.product_category))
        ORDER BY c.id, p.id
    """)
    cr.execute("""
        INSERT INTO sales_price_condition_customer (price_id, customer_id)
        SELECT c.id, cu.id
        FROM sales_price_condition c
        JOIN sales_customer cu ON (
            c.customer_applied_on = 'all'
            OR c.customer_applied_on = 'category' AND EXISTS (
                SELECT 1 FROM sales_cust_category_sales_price_condition_rel r
                WHERE r.sales_price_condition_id = c.id
                AND r.sales_cust_category_id = cu.cust_category))
        ORDER BY c.id, cu.id
    """)

    # Header price, discount and minimum quantity go to every product row
    cr.execute("""
        UPDATE sales_price_condition_product l
        SET price = CASE WHEN c.compute_price = 'discount' THEN p.base_price ELSE c.fixed_price END,
            discount = CASE WHEN c.compute_price = 'discount' THEN COALESCE(c.percent_price, 0) ELSE 0 END,
            min_quantity = COALESCE(c.min_quantity, 1)
        FROM sales_price_condition c, sales_products p
        WHERE c.id = l.price_id AND p.id = l.product_id
    """)
