# SmartTech Store - Flask + MySQL + Nginx

Website thương mại điện tử bán điện thoại thông minh, xây bằng Flask, SQLAlchemy, MySQL, giao diện Tailwind CSS, deploy bằng Gunicorn + Nginx trên Ubuntu.

## Chức năng chính
- Trang chủ hiện đại, hero slider, flash sale, sản phẩm nổi bật, bán chạy, mới ra mắt
- Danh mục sản phẩm, tìm kiếm và bộ lọc theo hãng / giá / RAM / bộ nhớ / màu sắc
- Chi tiết sản phẩm: ảnh chính + ảnh phụ, chọn biến thể, đánh giá, sản phẩm liên quan
- Giỏ hàng, checkout, theo dõi đơn hàng
- Tin tức công nghệ, FAQ, liên hệ
- Admin `/admin`: dashboard KPI + biểu đồ, CRUD sản phẩm / hãng / tin tức / đơn hàng / khách hàng / banner / homepage settings

## Bảo mật và production-readiness
- Hash password với `werkzeug.security`
- Session login/logout với Flask-Login
- CSRF form qua Flask-WTF
- ORM SQLAlchemy, tránh SQL injection kiểu nối chuỗi
- Flask-Limiter rate limiting cho auth
- `.env` tách secret và DB config
- Gunicorn + Nginx + Let's Encrypt

## Cài nhanh local
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# sửa DATABASE_URL sang MySQL của bạn
python scripts/seed.py
flask --app run.py run
```

## Đăng nhập demo
- Admin: `admin@smarttech.local` / `Admin@123`
- Customer: `customer1@example.com` / `Customer@123`

## Cấu trúc quan trọng
- `app/models.py`: schema dữ liệu
- `app/blueprints/main.py`: route frontend
- `app/blueprints/auth.py`: auth
- `app/blueprints/admin.py`: admin
- `scripts/seed.py`: tạo DB + dữ liệu mẫu
- `sql/schema.sql`: schema MySQL
- `sql/seed.sql`: seed SQL mẫu
- `deploy/`: Gunicorn, Nginx, systemd, deploy guide

## URL test nhanh
- `/`
- `/products`
- `/product/<slug>`
- `/register`
- `/login`
- `/cart`
- `/checkout`
- `/track-order`
- `/contact`
- `/news`
- `/faq`
- `/admin`
