-- Raiser Order: các câu hỏi kinh doanh (SQLite, bảng order_lines)
-- Lợi nhuận = giá bán - giá vốn (LỢI NHUẬN GỘP).

-- name: kpi
-- Q1. Quy mô và hiệu quả chung
SELECT COUNT(*) AS order_lines, COUNT(DISTINCT customer_id) AS customers,
       SUM(revenue_vnd) AS revenue, SUM(cost_vnd) AS cost, SUM(profit_vnd) AS profit,
       ROUND(100.0 * SUM(profit_vnd) / SUM(revenue_vnd), 1) AS margin_pct
FROM order_lines;

-- name: business
-- Q2. Nhóm sheet nào tạo doanh thu, nhóm nào tạo lãi?
-- 'Order theo yêu cầu' = sheet JP/CN/KR; 'Gom đợt Hàn' = sheet Delpi, G-Rework, GunPrimer.
-- (Xem Q6 để phân tích theo loại sản phẩm.)
SELECT business, COUNT(*) AS order_lines, SUM(revenue_vnd) AS revenue, SUM(profit_vnd) AS profit,
       ROUND(100.0 * SUM(profit_vnd) / SUM(revenue_vnd), 1) AS margin_pct,
       ROUND(1.0 * SUM(revenue_vnd) / COUNT(*)) AS avg_line_value,
       ROUND(100.0 * SUM(revenue_vnd) / SUM(SUM(revenue_vnd)) OVER (), 1) AS revenue_share_pct,
       ROUND(100.0 * SUM(profit_vnd) / SUM(SUM(profit_vnd)) OVER (), 1) AS profit_share_pct
FROM order_lines GROUP BY business ORDER BY revenue DESC;

-- name: monthly
-- Q3. Xu hướng theo tháng (tháng cuối chưa trọn)
SELECT order_month, business, COUNT(*) AS order_lines, SUM(revenue_vnd) AS revenue, SUM(profit_vnd) AS profit
FROM order_lines GROUP BY order_month, business ORDER BY order_month, business;

-- name: market
-- Q4. Order mô hình: thị trường nào lãi tốt hơn?
SELECT market, COUNT(*) AS order_lines, SUM(revenue_vnd) AS revenue, SUM(profit_vnd) AS profit,
       ROUND(100.0 * SUM(profit_vnd) / SUM(revenue_vnd), 1) AS margin_pct,
       SUM(profit_vnd < 0) AS loss_lines
FROM order_lines WHERE business = 'Order theo yêu cầu' GROUP BY market ORDER BY revenue DESC;

-- name: source
-- Q5. Nguồn mua hàng
SELECT source, market, COUNT(*) AS order_lines, SUM(revenue_vnd) AS revenue, SUM(profit_vnd) AS profit,
       ROUND(100.0 * SUM(profit_vnd) / SUM(revenue_vnd), 1) AS margin_pct
FROM order_lines WHERE business = 'Order theo yêu cầu' GROUP BY source, market
HAVING COUNT(*) >= 5 ORDER BY profit DESC;

-- name: category
-- Q6. Loại sản phẩm (theo quy tắc phân loại của shop)
SELECT category, COUNT(*) AS order_lines, SUM(revenue_vnd) AS revenue, SUM(profit_vnd) AS profit,
       ROUND(100.0 * SUM(profit_vnd) / SUM(revenue_vnd), 1) AS margin_pct,
       ROUND(100.0 * SUM(revenue_vnd) / SUM(SUM(revenue_vnd)) OVER (), 1) AS revenue_share_pct,
       ROUND(100.0 * SUM(profit_vnd) / SUM(SUM(profit_vnd)) OVER (), 1) AS profit_share_pct
FROM order_lines GROUP BY category ORDER BY revenue DESC;

-- name: price_band
-- Q7. Giá trị đơn ảnh hưởng thế nào tới biên lãi?
SELECT CASE WHEN revenue_vnd < 500000 THEN '1. < 500k'
            WHEN revenue_vnd < 1000000 THEN '2. 500k - <1tr'
            WHEN revenue_vnd < 2000000 THEN '3. 1 - <2tr'
            WHEN revenue_vnd < 4000000 THEN '4. 2 - <4tr'
            ELSE '5. từ 4tr' END AS price_band,
       COUNT(*) AS order_lines, SUM(revenue_vnd) AS revenue, SUM(profit_vnd) AS profit,
       ROUND(100.0 * SUM(profit_vnd) / SUM(revenue_vnd), 1) AS margin_pct,
       SUM(profit_vnd < 0) AS loss_lines
FROM order_lines WHERE business = 'Order theo yêu cầu' GROUP BY price_band ORDER BY price_band;

-- name: pricing
-- Q8. Giá bán thực tế so với giá đề xuất (vốn x 1.1)
SELECT COUNT(*) AS order_lines,
       SUM(revenue_vnd < suggested_price_vnd) AS below_suggested,
       ROUND(100.0 * SUM(revenue_vnd < suggested_price_vnd) / COUNT(*), 1) AS below_suggested_pct,
       SUM(profit_vnd < 0) AS loss_lines,
       SUM(CASE WHEN profit_vnd < 0 THEN profit_vnd ELSE 0 END) AS total_loss
FROM order_lines WHERE business = 'Order theo yêu cầu';

-- name: repeat
-- Q9. Khách mua lại (mua từ 2 ngày khác nhau trở lên)
WITH c AS (
  SELECT customer_id, COUNT(DISTINCT order_date) AS buy_days,
         SUM(revenue_vnd) AS revenue, SUM(profit_vnd) AS profit
  FROM order_lines GROUP BY customer_id)
SELECT CASE WHEN buy_days = 1 THEN 'Mua 1 lần' WHEN buy_days <= 4 THEN 'Mua 2-4 lần'
            ELSE 'Mua từ 5 lần' END AS segment,
       COUNT(*) AS customers, SUM(revenue) AS revenue, SUM(profit) AS profit,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 1) AS revenue_share_pct
FROM c GROUP BY segment ORDER BY MIN(buy_days);

-- name: concentration
-- Q10. Mức độ phụ thuộc vào khách lớn
WITH c AS (
  SELECT customer_id, SUM(revenue_vnd) AS revenue, SUM(profit_vnd) AS profit
  FROM order_lines GROUP BY customer_id),
r AS (SELECT *, ROW_NUMBER() OVER (ORDER BY revenue DESC) AS rn, COUNT(*) OVER () AS n,
             SUM(revenue) OVER () AS total FROM c)
SELECT top_n, ROUND(100.0 * SUM(revenue) / MAX(total), 1) AS revenue_share_pct
FROM r JOIN (SELECT 5 AS top_n UNION ALL SELECT 10 UNION ALL SELECT 20) t ON r.rn <= t.top_n
GROUP BY top_n;

-- name: top_customers
SELECT customer_id, COUNT(*) AS order_lines, COUNT(DISTINCT order_date) AS buy_days,
       SUM(revenue_vnd) AS revenue, SUM(profit_vnd) AS profit
FROM order_lines GROUP BY customer_id ORDER BY revenue DESC LIMIT 10;

-- name: cross_sell
-- Q11. Khách mua cả 2 mảng có chi tiêu cao hơn không?
WITH c AS (
  SELECT customer_id, COUNT(DISTINCT business) AS k, MIN(business) AS only_one, SUM(revenue_vnd) AS revenue
  FROM order_lines GROUP BY customer_id)
SELECT CASE WHEN k = 2 THEN 'Cả hai mảng' ELSE 'Chỉ ' || only_one END AS segment,
       COUNT(*) AS customers, ROUND(AVG(revenue)) AS avg_revenue_per_customer
FROM c GROUP BY segment ORDER BY avg_revenue_per_customer DESC;

-- name: payment
-- Q12. Hình thức thanh toán đang ghi nhận
SELECT payment_status, COUNT(*) AS order_lines, SUM(revenue_vnd) AS revenue,
       ROUND(100.0 * SUM(revenue_vnd) / SUM(SUM(revenue_vnd)) OVER (), 1) AS revenue_share_pct
FROM order_lines GROUP BY payment_status ORDER BY revenue DESC;

-- name: fx
-- Q13. Tỷ giá áp dụng theo tháng (bình quân các dòng)
SELECT order_month, currency, ROUND(AVG(fx_rate), 1) AS avg_fx, COUNT(*) AS order_lines
FROM order_lines WHERE fx_rate IS NOT NULL GROUP BY order_month, currency ORDER BY currency, order_month;

-- ===== Đào sâu: công thức giá vốn và nguyên nhân giảm ở nửa cuối năm =====
-- Giai đoạn so sánh: T1-6 (6 tháng) và T7-11 (5 tháng); tháng 12 chưa trọn nên bỏ.
-- Giá vốn = đơn giá ngoại tệ x phí dịch vụ (1.03) x tỷ giá + ship (chỉ có ở sheet JP, CN, KR).

-- name: cost_structure
-- Q14. Giá vốn gồm những gì, so với lãi?
SELECT market, COUNT(*) AS order_lines,
       ROUND(100.0 * SUM(goods_vnd) / SUM(cost_vnd), 1) AS goods_pct_cost,
       ROUND(100.0 * SUM(service_fee_vnd) / SUM(cost_vnd), 1) AS fee_pct_cost,
       ROUND(100.0 * SUM(ship_vnd) / SUM(cost_vnd), 1) AS ship_pct_cost,
       ROUND(100.0 * SUM(service_fee_vnd) / SUM(profit_vnd), 1) AS fee_vs_profit_pct,
       ROUND(100.0 * SUM(ship_vnd) / SUM(profit_vnd), 1) AS ship_vs_profit_pct
FROM order_lines WHERE business = 'Order theo yêu cầu' AND goods_vnd IS NOT NULL
GROUP BY market UNION ALL
SELECT 'Tất cả', COUNT(*),
       ROUND(100.0 * SUM(goods_vnd) / SUM(cost_vnd), 1), ROUND(100.0 * SUM(service_fee_vnd) / SUM(cost_vnd), 1),
       ROUND(100.0 * SUM(ship_vnd) / SUM(cost_vnd), 1), ROUND(100.0 * SUM(service_fee_vnd) / SUM(profit_vnd), 1),
       ROUND(100.0 * SUM(ship_vnd) / SUM(profit_vnd), 1)
FROM order_lines WHERE business = 'Order theo yêu cầu' AND goods_vnd IS NOT NULL;

-- name: ship_by_period
-- Q15. Ship trên doanh thu: nửa đầu và nửa cuối năm
SELECT market, CASE WHEN order_month <= '2026-06' THEN 'T1-6' ELSE 'T7-11' END AS period,
       COUNT(*) AS order_lines, ROUND(AVG(ship_vnd) / 1000) AS avg_ship_k,
       ROUND(100.0 * SUM(ship_vnd) / SUM(revenue_vnd), 1) AS ship_pct_revenue,
       ROUND(100.0 * SUM(profit_vnd) / SUM(revenue_vnd), 1) AS margin_pct
FROM order_lines
WHERE business = 'Order theo yêu cầu' AND goods_vnd IS NOT NULL AND order_month <= '2026-11'
GROUP BY market, period ORDER BY market, period;

-- name: volume_vs_margin
-- Q16. Lãi giảm vì bán ít đi hay vì biên mỏng đi? (lãi/tháng = doanh thu/tháng x biên)
WITH p AS (
  SELECT business, CASE WHEN order_month <= '2026-06' THEN 1 ELSE 2 END AS h,
         SUM(revenue_vnd) / CASE WHEN order_month <= '2026-06' THEN 6.0 ELSE 5.0 END AS rev_m,
         SUM(profit_vnd) * 1.0 / SUM(revenue_vnd) AS margin
  FROM order_lines WHERE order_month <= '2026-11' GROUP BY business, h)
SELECT a.business,
       ROUND(a.rev_m * a.margin / 1e6, 2) AS profit_m_h1, ROUND(b.rev_m * b.margin / 1e6, 2) AS profit_m_h2,
       ROUND((b.rev_m - a.rev_m) * a.margin / 1e6, 2) AS due_to_revenue,
       ROUND(b.rev_m * (b.margin - a.margin) / 1e6, 2) AS due_to_margin
FROM p a JOIN p b ON a.business = b.business AND a.h = 1 AND b.h = 2;

-- name: customer_flow
-- Q17. Doanh thu/tháng: khách bỏ đi, khách còn mua, khách mới (T1-6 so với T7-11)
WITH c AS (
  SELECT customer_id,
         SUM(CASE WHEN order_month <= '2026-06' THEN revenue_vnd END) / 6.0 AS r1,
         SUM(CASE WHEN order_month BETWEEN '2026-07' AND '2026-11' THEN revenue_vnd END) / 5.0 AS r2
  FROM order_lines GROUP BY customer_id)
SELECT CASE WHEN r1 IS NOT NULL AND r2 IS NOT NULL THEN '2. Mua ở cả hai giai đoạn'
            WHEN r1 IS NOT NULL THEN '1. Chỉ mua ở T1-6'
            ELSE '3. Chỉ mua ở T7-11' END AS segment,
       COUNT(*) AS customers, ROUND(SUM(COALESCE(r1, 0)) / 1e6, 1) AS rev_m_h1,
       ROUND(SUM(COALESCE(r2, 0)) / 1e6, 1) AS rev_m_h2
FROM c WHERE r1 IS NOT NULL OR r2 IS NOT NULL GROUP BY segment ORDER BY segment;

-- name: cohort_repeat
-- Q18. Khách mới theo quý đầu tiên: bao nhiêu % mua lại trong 90 ngày? (chỉ xét khách có đủ 90 ngày quan sát)
WITH f AS (SELECT customer_id, MIN(order_date) AS first_date FROM order_lines GROUP BY customer_id)
SELECT CASE WHEN first_date < '2026-04-01' THEN 'Lần đầu T1-3'
            WHEN first_date < '2026-07-01' THEN 'Lần đầu T4-6' ELSE 'Lần đầu T7-9' END AS cohort,
       COUNT(*) AS customers,
       SUM(EXISTS (SELECT 1 FROM order_lines o WHERE o.customer_id = f.customer_id AND o.order_date > f.first_date
                   AND julianday(o.order_date) - julianday(f.first_date) <= 90)) AS repeated_90d,
       ROUND(100.0 * SUM(EXISTS (SELECT 1 FROM order_lines o WHERE o.customer_id = f.customer_id
             AND o.order_date > f.first_date AND julianday(o.order_date) - julianday(f.first_date) <= 90)) / COUNT(*), 1) AS repeat_pct
FROM f WHERE first_date <= '2026-09-14' GROUP BY cohort ORDER BY cohort;

-- name: silent_customers
-- Q19. Khách từng mua đều (từ 3 ngày khác nhau) nhưng đã im lặng hơn 90 ngày (danh sách chăm sóc lại)
SELECT customer_id, COUNT(DISTINCT order_date) AS buy_days, MAX(order_date) AS last_order,
       CAST(julianday('2026-12-13') - julianday(MAX(order_date)) AS INT) AS days_silent,
       ROUND(SUM(revenue_vnd) / 1e6, 1) AS revenue_m, ROUND(SUM(profit_vnd) / 1e6, 1) AS profit_m
FROM order_lines GROUP BY customer_id
HAVING COUNT(DISTINCT order_date) >= 3 AND julianday('2026-12-13') - julianday(MAX(order_date)) > 90
ORDER BY revenue_m DESC;

-- name: first_purchase
-- Q20. Khách bắt đầu từ nhóm nào, sau đó có mua nhóm còn lại không?
WITH f AS (SELECT customer_id, business, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date, line_id) AS rn FROM order_lines),
s AS (SELECT customer_id, business AS first_group FROM f WHERE rn = 1),
b AS (SELECT customer_id, COUNT(DISTINCT business) AS k FROM order_lines GROUP BY customer_id)
SELECT first_group, COUNT(*) AS customers, SUM(k = 2) AS bought_both,
       ROUND(100.0 * SUM(k = 2) / COUNT(*), 1) AS bought_both_pct
FROM s JOIN b USING (customer_id) GROUP BY first_group;

-- name: fx_pass_through
-- Q21. Tỷ giá KRW tăng: biên decal có mỏng đi không? (decal Hàn, theo mức tỷ giá áp dụng)
SELECT CASE WHEN fx_rate <= 19 THEN 'KRW <= 19' WHEN fx_rate <= 20 THEN 'KRW 19-20' ELSE 'KRW > 20' END AS fx_band,
       COUNT(*) AS order_lines, ROUND(100.0 * SUM(profit_vnd) / SUM(revenue_vnd), 1) AS margin_pct
FROM order_lines WHERE category = 'Decal' AND sheet IN ('Delpi', 'G-Rework') GROUP BY fx_band ORDER BY MIN(fx_rate);
