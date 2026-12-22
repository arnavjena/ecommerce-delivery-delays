-- One row per delivered order. Aggregate each one-to-many table BEFORE the join.
WITH basket AS (
  SELECT i.order_id, COUNT(*) AS items, COUNT(DISTINCT i.seller_id) AS sellers,
         MIN(i.seller_id) AS first_seller,
         MIN(s.seller_state) AS origin, SUM(i.price) AS amount,
         SUM(i.freight_value) AS shipping,
         CASE WHEN COUNT(p.product_weight_g)=COUNT(*) THEN SUM(p.product_weight_g)/1000.0 END AS kilos
  FROM order_items i
  JOIN sellers s USING(seller_id)
  LEFT JOIN products p USING(product_id)
  GROUP BY i.order_id
), ratings AS (
  SELECT order_id, AVG(review_score) AS stars
  FROM order_reviews GROUP BY order_id
)
SELECT o.order_id, o.order_approved_at AS approved,
       date(o.order_estimated_delivery_date) AS promised,
       date(o.order_delivered_customer_date) AS delivered,
       c.customer_state AS destination,
       CASE WHEN b.sellers=1 THEN origin ELSE 'Multiple' END AS origin,
       CASE WHEN b.sellers=1 THEN b.first_seller END AS seller,
       b.sellers,b.items,round(b.amount,2) AS amount,round(b.shipping,2) AS shipping,
       round(b.kilos,3) AS kilos, r.stars
FROM orders o
JOIN customers c USING(customer_id)
JOIN basket b USING(order_id)
LEFT JOIN ratings r USING(order_id)
WHERE o.order_status='delivered' AND o.order_approved_at IS NOT NULL
  AND o.order_delivered_customer_date IS NOT NULL AND o.order_estimated_delivery_date IS NOT NULL
  AND o.order_approved_at <= o.order_delivered_carrier_date
  AND o.order_delivered_carrier_date <= o.order_delivered_customer_date
ORDER BY approved,o.order_id
