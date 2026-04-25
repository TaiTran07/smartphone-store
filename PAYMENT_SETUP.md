# Hướng dẫn cấu hình thanh toán

## Đã thêm vào project
- Chọn phương thức thanh toán ở trang checkout
- COD
- Chuyển khoản ngân hàng
- MoMo (integration-ready)
- ZaloPay (integration-ready)
- Quản lý trạng thái thanh toán trong admin
- Bảng `payment_transactions`

## 1. Cấu hình ngân hàng
Bạn có thể vào Admin > Cấu hình homepage & thanh toán để nhập:
- Tên ngân hàng
- Số tài khoản
- Tên chủ tài khoản
- Chi nhánh
- Tiền tố nội dung chuyển khoản

## 2. Cấu hình MoMo trong `.env`
Điền các biến:
- `PUBLIC_BASE_URL`
- `MOMO_CREATE_URL`
- `MOMO_PARTNER_CODE`
- `MOMO_ACCESS_KEY`
- `MOMO_SECRET_KEY`

## 3. Cấu hình ZaloPay trong `.env`
Điền các biến:
- `PUBLIC_BASE_URL`
- `ZALOPAY_CREATE_URL`
- `ZALOPAY_APP_ID`
- `ZALOPAY_KEY1`
- `ZALOPAY_KEY2`

## 4. Lưu ý quan trọng
- Muốn MoMo/ZaloPay callback hoạt động thật, web phải chạy trên domain/public URL.
- Nếu chỉ chạy localhost hoặc file `.exe` local, callback online sẽ không hoạt động ổn định.
- Chuyển khoản ngân hàng vẫn dùng bình thường trong môi trường local/demo.
