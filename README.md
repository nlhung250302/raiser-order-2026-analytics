# Raiser Order: phân tích hiệu quả kinh doanh shop order mô hình (2026)

> **EN summary:** End-to-end analysis of my own hobby-model pre-order shop: messy multi-sheet Excel → Python cleaning & anonymisation → SQLite/SQL → interactive HTML dashboard. 756 order lines, 205 customers, VND 657.8M revenue, 20.5% gross margin.

![Dashboard](images/dashboard.png)

## 1. Bối cảnh
Raiser Order là shop tôi tự vận hành, nhận order mô hình lắp ráp và figure từ Nhật, Trung, Hàn, kèm decal và dụng cụ. Dữ liệu được ghi trong một file Excel nhiều sheet, từ 02/01 đến 13/12/2026.

**Câu hỏi:** Lãi đến từ đâu, và nên thay đổi gì về giá, sản phẩm và khách hàng?

## 2. Quy trình
| Bước | Công cụ | File |
|---|---|---|
| Gộp 6 sheet, xử lý ô merge và bảng chia theo đợt, tách tỷ giá từ công thức, ẩn danh khách | Python (openpyxl, pandas) | `src/clean.py` |
| Ghi nhận lỗi và ngoại lệ dữ liệu | Python | `data/processed/data_quality_log.csv` |
| Trả lời câu hỏi kinh doanh | SQL (CTE, window function) | `sql/analysis.sql` |
| Dashboard có bộ lọc | HTML, JavaScript | `dashboard/index.html` |

## 3. Kết quả chính

**Hai nhóm đơn đóng vai trò khác nhau**

- **Order theo yêu cầu:** các sheet JP, CN, KR (297 dòng): hàng đặt riêng theo yêu cầu từng khách.
- **Gom đợt Hàn (decal, GunPrimer):** các sheet Delpi, G-Rework, GunPrimer (459 dòng): gom đơn theo đợt từ nhà bán Hàn Quốc.

| Nhóm đơn | Tỷ trọng doanh thu | Tỷ trọng lợi nhuận gộp | Biên lãi gộp |
|---|---|---|---|
| Order theo yêu cầu | 78,3% | 55,8% | 14,6% |
| Gom đợt Hàn (decal, GunPrimer) | 21,7% | 44,2% | 41,7%* |

\* Chưa trừ phí ship Hàn → Việt Nam (xem Hạn chế).

**Đơn càng lớn, biên lãi càng mỏng** (chỉ tính nhóm Order theo yêu cầu)

| Giá trị đơn | < 500k | 500k-<1tr | 1-<2tr | 2-<4tr | từ 4tr |
|---|---|---|---|---|---|
| Biên lãi gộp | 28,9% | 18,1% | 17,2% | 14,2% | 10,1% |

**Theo loại sản phẩm** (quy tắc phân loại do shop quy định, trong `src/categories.py`)

| Loại | Dòng | Tỷ trọng doanh thu | Tỷ trọng lãi gộp | Biên lãi gộp |
|---|---|---|---|---|
| Model kit | 154 | 46,4% | 29,5% | 13,0% |
| Decal | 422 | 18,8% | 40,7% | 44,5% |
| Dụng cụ lắp ráp (tools) | 104 | 16,0% | 15,5% | 19,9% |
| Figure ráp sẵn | 27 | 13,2% | 9,0% | 13,9% |
| Phụ kiện nâng cấp 3rd party | 17 | 1,6% | 1,8% | 22,0% |
| Khác | 13 | 1,2% | 1,1% | 17,8% |
| Quần áo | 3 | 0,9% | 0,7% | 14,4% |
| Sách | 8 | 0,7% | 0,8% | 23,2% |
| Đồ chơi Toku | 4 | 0,7% | 0,5% | 16,4% |
| Blindbox | 2 | 0,3% | 0,3% | 21,6% |
| Plushie/thú bông | 2 | 0,1% | 0,3% | 39,3% |

**Doanh thu phụ thuộc vào ít khách**
- Khách lớn nhất chiếm khoảng 16,7% doanh thu; top 10 chiếm 45,2%.
- 22 khách mua từ 5 ngày khác nhau trở lên tạo 52,8% doanh thu.
- 133 trên 205 khách mới mua trong 1 ngày.
- 29 khách mua cả hai mảng chi trung bình 10,1 triệu, so với 4,4 triệu (chỉ order) và 0,8 triệu (chỉ gom đợt Hàn). Đây là tương quan, chưa chứng minh bán chéo làm khách chi nhiều hơn.

**Giá bán**
- 11,8% dòng order (35/297) bán thấp hơn giá đề xuất (vốn × 1,1).
- 5 dòng bán lỗ, tổng lỗ khoảng 0,82 triệu.

**Theo thời gian**
- Đỉnh ở tháng 6 (108,4 triệu), giảm còn 28,3 triệu ở tháng 7.
- Mới có một năm dữ liệu nên chưa kết luận được về mùa vụ.

## 4. Đào sâu: giá vốn và nguyên nhân chậm lại ở nửa cuối năm

**Cách làm:** giá vốn trong bảng kê là công thức `đơn giá ngoại tệ × 1,03 (phí dịch vụ 3%) × tỷ giá + ship`. `src/clean.py` tách công thức thành giá hàng, phí dịch vụ, tỷ giá và ship cho 295 trên 297 dòng order (2 dòng gõ tay không có công thức). Tổng ba phần luôn bằng giá vốn gốc. So sánh nửa đầu (T1-6, 6 tháng) với nửa sau (T7-11, 5 tháng) theo trung bình mỗi tháng.

**Doanh thu trung bình mỗi tháng giảm 41%** (71,1 → 41,6 triệu), lãi gộp giảm từ 14,5 xuống 8,4 triệu.

| Nhóm khách | Số khách | T1-6 | T7-11 | Thay đổi |
|---|---|---|---|---|
| Chỉ mua ở T1-6 | 100 | 27,0 | 0 | −27,0 |
| Mua ở cả hai giai đoạn | 36 | 44,1 | 20,4 | −23,7 |
| Chỉ mua ở T7-11 (khách mới) | 65 | 0 | 21,2 | +21,2 |

(triệu VND mỗi tháng; khách chỉ mua một lần ở T1-6 chưa chắc đã rời bỏ.)

**1. Nguyên nhân chính là mất lượng đơn, không phải tỷ giá hay biên lãi**
- Nhóm Order theo yêu cầu: lãi mỗi tháng từ 8,48 xuống 4,03 triệu. Trong mức giảm 4,45 triệu, **3,76 triệu do doanh thu giảm** và 0,68 triệu do biên mỏng đi.
- Nhật Bản giảm mạnh nhất: số dòng mỗi tháng đi từ 12, 11, 13, 26, 19, 30 (T1-6) xuống 7, 7, 4, 2, 4 (T7-11). Doanh thu Nhật mỗi tháng từ 29,8 xuống 10,9 triệu, khách Nhật từ 43 xuống 18, chỉ 7 khách mua ở cả hai nửa. Trung Quốc giảm nhẹ hơn (24,6 → 17,6 triệu).
- Một khách lớn (C001, 110 triệu, 16,7% tổng doanh thu) mua mạnh ở T1-6, đỉnh 39,4 triệu ở tháng 6, rồi gần như dừng từ tháng 8. Bỏ khách này đi, doanh thu mỗi tháng vẫn giảm khoảng 28% (54,5 → 39,4 triệu), nên đây không phải toàn bộ câu chuyện.

**2. Khách mới ít hơn và ít mua lại hơn**
- Khách mới mỗi tháng: trung bình 22,7 ở T1-6, còn 13 ở T7-11.
- Tỷ lệ mua lại trong 90 ngày: khách lần đầu ở T1-3 là 49,3% (34/69), T4-6 là 22,4% (15/67), T7-9 là 25,8% (8/31).
- 18 khách từng mua đều (từ 3 ngày khác nhau) đã im lặng hơn 90 ngày, doanh thu lịch sử khoảng 109 triệu.
- 134 trên 205 khách bắt đầu từ nhóm gom đợt Hàn, nhưng chỉ 15,7% trong số đó sau này mua thêm order.

**3. Phí 3% và ship ăn vào lãi nhiều hơn vẻ ngoài**

| Thị trường | Hàng | Phí 3% | Ship | Phí / lãi | Ship / lãi |
|---|---|---|---|---|---|
| Trung Quốc | 91,0% | 2,6% | 6,4% | 16,9% | 42,1% |
| Nhật Bản | 89,6% | 2,7% | 7,7% | 14,2% | 40,6% |
| Hàn Quốc | 80,6% | 2,4% | 17,0% | 12,6% | 88,7% |
| **Tất cả** | 89,8% | 2,6% | 7,6% | 15,3% | **44,1%** |

(Hàn Quốc chỉ có 14 dòng.) Phí dịch vụ chỉ chiếm 2,6% giá vốn nhưng bằng 15,3% lãi gộp. Ship bằng 44,1% lãi gộp.

**4. Ship nặng hơn vì khách mua ít món mỗi lần**
- Số món trong một lần mua giảm: Nhật từ 1,31 xuống 1,04, Trung Quốc từ 1,45 xuống 1,09.
- Ship trên doanh thu của Nhật tăng từ 5,9% lên 8,9%, trong khi biên lãi giảm từ 16,3% xuống 14,3%.
- Biên nhóm order giảm từ 15,0% xuống 12,9%: khoảng 0,9 điểm do tỷ trọng đơn từ 4 triệu tăng (27,4% → 39,3%, biên chỉ 8,6 đến 10,0%) và khoảng 1,3 điểm do biên từng bậc giá mỏng đi.

**5. Tỷ giá ảnh hưởng nhỏ**
- Tỷ giá trong công thức: KRW 18,5 → 20,7 (+12%), CNY 3.920 → 3.990 đến 4.050 (+2%), JPY 174 → 169 (−3%). Nhật có tỷ giá giảm nhưng lại là thị trường giảm mạnh nhất.
- Decal Hàn: biên 46,6% khi KRW ≤ 19 và 43,7% khi KRW > 20. Giá báo đã được điều chỉnh một phần nên biên chỉ giảm khoảng 3 điểm.

**Dữ liệu chưa trả lời được:** vì sao khách Nhật và khách lớn dừng mua. Cần thêm số bài đăng, chi phí quảng cáo, thời gian vận hành và lý do khách bỏ đi. Các phân tích trên cho thấy **vấn đề nằm ở số lượng và việc giữ khách**, chưa chứng minh nguyên nhân.

## 5. Đề xuất (cần thử nghiệm)
1. **Đặt mức lãi tối thiểu theo bậc giá trị**, nhất là đơn từ 4 triệu và dòng PG: những đơn này đọng vốn nhiều mà lãi mỏng. Theo dõi song song tỷ lệ chốt đơn.
2. **Gợi ý decal kèm mỗi đơn model kit.** Decal có biên 44,5% (chưa trừ ship Hàn về) so với 13,0% của model kit. Đo tỷ lệ mua kèm trước và sau.
3. **Chăm sóc nhóm khách mua thường xuyên** và kéo khách mới mua lần 2, để giảm phụ thuộc vào một khách.
4. **Chăm sóc lại 18 khách đã im lặng hơn 90 ngày** và hỏi lý do khách Nhật giảm mua. Danh sách nằm trong truy vấn `silent_customers`.
5. **Kiểm soát ship:** báo ship theo kiện, đặt mức tối thiểu, và khuyến khích gom nhiều món cùng lần (ví dụ miễn một phần ship từ một mức giá trị). Ship chiếm 44% lãi nên 1 điểm ship cải thiện có tác động lớn.
6. **Dùng decal làm cửa vào:** hai phần ba khách mới bắt đầu từ decal nhưng chỉ 15,7% mua thêm order. Thử gợi ý kit đi cùng decal đã mua.
7. **Sửa cách ghi dữ liệu:** phí ship theo từng đơn, trạng thái thanh toán bắt buộc, mỗi giao dịch một dòng, tỷ giá là một cột riêng.

## 6. Hạn chế
- Lợi nhuận là **lợi nhuận gộp**, chưa trừ chi phí quảng cáo, công vận hành, hoàn huỷ.
- Phí ship Hàn → Việt Nam của các đợt gom Hàn chỉ được ghi ở 3 trên 50 đợt (95k, 36k, 162k), nên không được trừ. Biên thực tế của decal và GunPrimer thấp hơn số báo cáo.
- "Dòng đơn" là một dòng trong bảng kê, không phải một đơn thanh toán.
- Doanh thu tính theo ngày đặt, gồm cả đơn hàng chưa về.
- Ship được ghi một lần cho mỗi kiện hàng (nhiều món trong cùng kiện chỉ ghi ở một dòng), nên số liệu ship theo từng dòng không chính xác, chỉ tổng hợp mới đáng tin.
- So sánh T1-6 và T7-11 dựa trên trung bình tháng và mẫu nhỏ ở một số nhóm (Hàn Quốc chỉ 14 dòng). Đây là tương quan, chưa chứng minh nguyên nhân.
- Tỷ giá lấy theo công thức trong bảng kê.
- Loại sản phẩm được gán theo từ khoá trên tên hàng và sheet.
- Loại 15 dòng là đơn của chính chủ shop.
- Loại 4 dòng giá vốn bằng 0 và 2 dòng chỉ báo giá. Tháng 12 chưa trọn.

## 7. Kiểm tra dữ liệu
`python src/validate.py` đối chiếu bảng đầu ra với file Excel gốc. Kết quả lần chạy cuối:

| Sheet | Dòng nguồn | Dòng đầu ra | Doanh thu khớp | Dòng bị loại (lý do) |
|---|---|---|---|---|
| JP | 138 | 138 | Có | 0 |
| CN | 145 | 145 | Có | 0 |
| KR | 14 | 14 | Có | 0 |
| Delpi | 394 | 389 | Có | 5 (4 giá vốn bằng 0, 1 đơn chủ shop) |
| G-Rework | 30 | 30 | Có | 0 |
| GunPrimer | 56 | 40 | Có | 16 (14 đơn chủ shop, 2 chỉ báo giá) |

Các kiểm tra khác: lợi nhuận = doanh thu − giá vốn ở mọi dòng; không có dòng trùng, ô trống, doanh thu hay giá vốn ≤ 0; mọi dòng đều có loại sản phẩm; tổng hợp theo SQL khớp tổng của bảng.

## 8. Chạy lại
```bash
pip install -r requirements.txt
# đặt file gốc vào data/raw/raiser_order_2026.xlsx (không công khai)
python src/clean.py
python src/analyze.py
python src/build_dashboard.py
python src/pending.py      # liệt kê món mới chưa phân loại
python src/validate.py     # đối chiếu với file gốc
```
**Định danh khách hàng:** khoá chính là link Facebook, không phải tên, vì khách có thể đổi tên hiển thị. Dòng thiếu link hợp lệ được tạm định danh bằng tên và ghi vào log. Đơn của chủ shop và các link trùng người được khai báo trong một file quy tắc riêng tư. Mã `C001`, `C002`... đánh theo thứ tự mua đầu tiên.
