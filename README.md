# Bài thực hành 6 - Kết nối quy trình và kiểm thử dịch vụ

| Thành phần | Cổng | Dùng lại từ |
|---|---|---|
| auth_service (JWT) | 8000 | Bài 1, 2 |
| product_service | 8001 | Bài 3 |
| order_service | 8002 | Bài 4 |
| report_service | 8003 | Bài 5 |
| client | 5500 | Bài 6 |

Swagger của mỗi service: http://localhost:<cổng>/docs

## Cài đặt
Cần Python 3.10 trở lên.

    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt

Trên macOS/Linux dùng `source venv/bin/activate`.

Trong từng thư mục service:

    python manage.py migrate

Trong auth_service và product_service chạy thêm:

    python manage.py seed

## Chạy
Mỗi dòng một terminal (đã kích hoạt venv):

    cd auth_service    && python manage.py runserver 8000
    cd product_service && python manage.py runserver 8001
    cd order_service   && python manage.py runserver 8002
    cd report_service  && python manage.py runserver 8003
    cd client          && python -m http.server 5500

Tài khoản mẫu: admin / 123456

## Quy trình mua hàng
0. POST :8000/ đăng nhập, nhận token. Các bước sau gửi kèm token.
1. GET :8001/products: chọn sản phẩm.
2. POST :8002/orders: tạo đơn (customer_name, customer_email).
3. POST :8002/order_items: thêm sản phẩm, server lấy đơn giá tại thời điểm đặt.
4. PUT :8001/products/{id}: cập nhật số lượng tồn.
5. PUT :8002/orders/{id}: paid > shipping > completed (giả lập thanh toán, vận chuyển).
6. POST :8003/reports/orders và /reports/products: gửi order_id và danh sách {product_id, total_sold, revenue, cost}.
7. GET :8003/reports/orders, /reports/orders/{order_id}, /reports/products, /reports/products/{product_id}.

## Kiểm thử
- Postman: import `postman/lab6.postman_collection.json` rồi Run collection (00-17).
- Swagger: đăng nhập tại cổng 8000 (password = MTIzNDU2), bấm Authorize và dán token.

## Nghiệp vụ
- revenue = đơn giá x số lượng; cost = giá gốc x số lượng; lợi nhuận = revenue - cost.
- Báo cáo chỉ lập cho đơn completed; dữ liệu gửi lên phải khớp với đơn hàng; gửi lại không cộng trùng.
- Đặt hàng lỗi giữa chừng thì client hoàn kho và hủy đơn; hủy đơn cũng hoàn kho.

## Giới hạn
- Base64 không phải mã hóa bảo mật; triển khai thật phải dùng HTTPS.
- Tồn kho ghi đè theo số mới, hai người mua cùng lúc có thể ghi đè nhau.
