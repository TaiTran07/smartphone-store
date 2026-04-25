# Hướng dẫn deploy production trên Ubuntu

## 1) Cài package hệ thống
```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip nginx mysql-server certbot python3-certbot-nginx
```

## 2) Tạo database và user MySQL
```bash
sudo mysql
```

```sql
CREATE DATABASE smartphone_store CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'smartphone_user'@'127.0.0.1' IDENTIFIED BY 'strongpassword';
GRANT ALL PRIVILEGES ON smartphone_store.* TO 'smartphone_user'@'127.0.0.1';
FLUSH PRIVILEGES;
EXIT;
```

## 3) Deploy source code
```bash
sudo mkdir -p /var/www/smartphone_store
sudo chown -R $USER:$USER /var/www/smartphone_store
cd /var/www/smartphone_store
# copy source code vào đây
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
nano .env
```

Cập nhật `.env`:
```env
FLASK_APP=run.py
FLASK_ENV=production
SECRET_KEY=replace-with-strong-secret
DATABASE_URL=mysql+pymysql://smartphone_user:strongpassword@127.0.0.1:3306/smartphone_store?charset=utf8mb4
SITE_NAME=SmartTech Store
DOMAIN=domain.com
HOTLINE=1900 1234
ZALO_URL=https://zalo.me/0123456789
MESSENGER_URL=https://m.me/yourpage
```

## 4) Tạo schema + seed dữ liệu
Cách 1, dùng SQL:
```bash
mysql -u smartphone_user -p smartphone_store < sql/schema.sql
mysql -u smartphone_user -p smartphone_store < sql/seed.sql
```

Cách 2, khuyến nghị cho demo đầy đủ (có admin đã hash mật khẩu):
```bash
source venv/bin/activate
python scripts/seed.py
```

Thông tin đăng nhập demo:
- Admin: `admin@smarttech.local` / `Admin@123`
- Customer: `customer1@example.com` / `Customer@123`

## 5) Chạy test local bằng Gunicorn
```bash
source venv/bin/activate
gunicorn -c deploy/gunicorn.conf.py run:app
```
Mở:
- http://server-ip:8000

## 6) Cấu hình systemd
```bash
sudo cp deploy/systemd-smartphone-store.service /etc/systemd/system/smartphone-store.service
sudo systemctl daemon-reload
sudo systemctl enable smartphone-store
sudo systemctl start smartphone-store
sudo systemctl status smartphone-store
```

## 7) Cấu hình Nginx
```bash
sudo cp deploy/nginx-smartphone-store.conf /etc/nginx/sites-available/smartphone-store
sudo ln -s /etc/nginx/sites-available/smartphone-store /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## 8) Cấp SSL/HTTPS bằng Let's Encrypt
Đảm bảo domain đã trỏ A record về IP server trước.
```bash
sudo certbot --nginx -d domain.com -d www.domain.com
```

## 9) Lệnh restart / reload sau deploy
```bash
sudo systemctl restart smartphone-store
sudo systemctl reload nginx
sudo journalctl -u smartphone-store -f
```

## 10) Lệnh kiểm tra sau deploy
```bash
curl -I http://domain.com
curl -I https://domain.com
sudo nginx -t
sudo systemctl status smartphone-store
sudo systemctl status nginx
```
