from datetime import datetime

from flask_login import UserMixin
from sqlalchemy import event, select
from sqlalchemy.orm import validates
from werkzeug.security import generate_password_hash, check_password_hash

from .extensions import db, login_manager
from .utils import slugify


def _make_unique_slug(connection, table, slug_column, base_slug, current_id=None):
    base_slug = (base_slug or "item").strip("-") or "item"
    candidate = base_slug
    index = 2

    while True:
        stmt = select(table.c.id).where(slug_column == candidate)
        if current_id is not None:
            stmt = stmt.where(table.c.id != current_id)
        found = connection.execute(stmt).first()
        if not found:
            return candidate
        candidate = f"{base_slug}-{index}"
        index += 1


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class User(UserMixin, TimestampMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(191), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(30))
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="customer", nullable=False)
    is_active_user = db.Column(db.Boolean, default=True)
    orders = db.relationship("Order", backref="user", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == "admin"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class Brand(TimestampMixin, db.Model):
    __tablename__ = "brands"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    slug = db.Column(db.String(150), unique=True, nullable=False)
    description = db.Column(db.Text)
    logo_url = db.Column(db.String(255))
    products = db.relationship("Product", backref="brand", lazy=True)

    @validates("name")
    def _set_slug(self, key, value):
        self.slug = slugify(value)
        return value


class Product(TimestampMixin, db.Model):
    __tablename__ = "products"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(191), nullable=False)
    slug = db.Column(db.String(220), unique=True, nullable=False)
    short_description = db.Column(db.String(255))
    description = db.Column(db.Text)
    main_image = db.Column(db.String(255))
    base_price = db.Column(db.Integer, nullable=False)
    sale_price = db.Column(db.Integer)
    screen = db.Column(db.String(120))
    chip = db.Column(db.String(120))
    ram = db.Column(db.String(50))
    storage = db.Column(db.String(50))
    front_camera = db.Column(db.String(100))
    rear_camera = db.Column(db.String(150))
    battery = db.Column(db.String(100))
    os = db.Column(db.String(100))
    connectivity = db.Column(db.String(100))
    stock_status = db.Column(db.String(20), default="in_stock")
    is_featured = db.Column(db.Boolean, default=False)
    is_flash_sale = db.Column(db.Boolean, default=False)
    is_best_seller = db.Column(db.Boolean, default=False)
    is_new_launch = db.Column(db.Boolean, default=False)
    supports_installment = db.Column(db.Boolean, default=True)
    brand_id = db.Column(db.Integer, db.ForeignKey("brands.id"), nullable=False)

    images = db.relationship("ProductImage", cascade="all, delete-orphan", backref="product", lazy=True)
    variants = db.relationship("ProductVariant", cascade="all, delete-orphan", backref="product", lazy=True)
    specs = db.relationship("ProductSpec", cascade="all, delete-orphan", backref="product", lazy=True)
    reviews = db.relationship("Review", cascade="all, delete-orphan", backref="product", lazy=True)

    @validates("name")
    def _set_slug(self, key, value):
        self.slug = slugify(value)
        return value

    @property
    def display_price(self):
        if self.sale_price:
            return self.sale_price
        variant_prices = [item.price for item in self.variants if item.price]
        return min(variant_prices) if variant_prices else self.base_price

    @property
    def original_price(self):
        if self.sale_price:
            return self.base_price
        variant_prices = [item.price for item in self.variants if item.price]
        return max(variant_prices) if variant_prices else self.base_price

    @property
    def discount_percent(self):
        if not self.sale_price or not self.base_price or self.base_price <= self.sale_price:
            return 0
        return round((self.base_price - self.sale_price) * 100 / self.base_price)

    @property
    def review_count(self):
        return len(self.reviews or [])

    @property
    def average_rating(self):
        if not self.reviews:
            return 5.0
        return round(sum(review.rating for review in self.reviews) / len(self.reviews), 1)

    @property
    def available_colors(self):
        colors = []
        for item in self.variants:
            if item.color and item.color not in colors:
                colors.append(item.color)
        return colors

    @property
    def available_storages(self):
        storages = []
        for item in self.variants:
            if item.storage and item.storage not in storages:
                storages.append(item.storage)
        return storages

    @property
    def quick_specs(self):
        specs = []
        if self.screen:
            specs.append(self.screen)
        if self.chip:
            specs.append(self.chip)
        if self.rear_camera:
            specs.append(self.rear_camera)
        return specs[:3]

    @property
    def total_stock(self):
        return sum(item.stock_qty or 0 for item in self.variants)


@event.listens_for(Product, "before_insert")
def _product_before_insert(mapper, connection, target):
    base_slug = slugify(target.name or target.slug or "san-pham")
    target.slug = _make_unique_slug(
        connection,
        Product.__table__,
        Product.__table__.c.slug,
        base_slug,
    )


@event.listens_for(Product, "before_update")
def _product_before_update(mapper, connection, target):
    base_slug = slugify(target.name or target.slug or "san-pham")
    target.slug = _make_unique_slug(
        connection,
        Product.__table__,
        Product.__table__.c.slug,
        base_slug,
        current_id=target.id,
    )


class ProductImage(TimestampMixin, db.Model):
    __tablename__ = "product_images"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    image_url = db.Column(db.String(255), nullable=False)
    sort_order = db.Column(db.Integer, default=0)


class ProductVariant(TimestampMixin, db.Model):
    __tablename__ = "product_variants"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    color = db.Column(db.String(60), nullable=False)
    storage = db.Column(db.String(60), nullable=False)
    price = db.Column(db.Integer, nullable=False)
    stock_qty = db.Column(db.Integer, default=10)
    sku = db.Column(db.String(80), unique=True, nullable=False)


class ProductSpec(TimestampMixin, db.Model):
    __tablename__ = "product_specs"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    value = db.Column(db.String(255), nullable=False)
    sort_order = db.Column(db.Integer, default=0)


class Review(TimestampMixin, db.Model):
    __tablename__ = "reviews"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    customer_name = db.Column(db.String(120), nullable=False)
    rating = db.Column(db.Integer, default=5)
    content = db.Column(db.Text, nullable=False)


class Banner(TimestampMixin, db.Model):
    __tablename__ = "banners"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(191), nullable=False)
    subtitle = db.Column(db.String(255))
    image_url = db.Column(db.String(255), nullable=False)
    button_text = db.Column(db.String(80))
    button_link = db.Column(db.String(255))
    is_active = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=0)


class NewsPost(TimestampMixin, db.Model):
    __tablename__ = "news_posts"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(191), nullable=False)
    slug = db.Column(db.String(220), unique=True, nullable=False)
    excerpt = db.Column(db.String(255))
    content = db.Column(db.Text, nullable=False)
    cover_image = db.Column(db.String(255))
    is_featured = db.Column(db.Boolean, default=False)

    @validates("title")
    def _set_slug(self, key, value):
        self.slug = slugify(value)
        return value


class Order(TimestampMixin, db.Model):
    __tablename__ = "orders"
    id = db.Column(db.Integer, primary_key=True)
    order_code = db.Column(db.String(30), unique=True, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    customer_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(191), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    note = db.Column(db.Text)
    subtotal = db.Column(db.Integer, nullable=False, default=0)
    shipping_fee = db.Column(db.Integer, default=0)
    total_amount = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(20), default="pending")
    payment_method = db.Column(db.String(30), default="cod")
    payment_status = db.Column(db.String(30), default="cod")
    payment_reference = db.Column(db.String(80))
    items = db.relationship("OrderItem", cascade="all, delete-orphan", backref="order", lazy=True)


class OrderItem(TimestampMixin, db.Model):
    __tablename__ = "order_items"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    variant_id = db.Column(db.Integer, db.ForeignKey("product_variants.id"), nullable=False)
    product_name = db.Column(db.String(191), nullable=False)
    variant_text = db.Column(db.String(120), nullable=False)
    unit_price = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    line_total = db.Column(db.Integer, nullable=False)
    product = db.relationship("Product")
    variant = db.relationship("ProductVariant")


class ContactRequest(TimestampMixin, db.Model):
    __tablename__ = "contact_requests"
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    email = db.Column(db.String(191))
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="new")


class FAQ(TimestampMixin, db.Model):
    __tablename__ = "faqs"
    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.String(255), nullable=False)
    answer = db.Column(db.Text, nullable=False)
    sort_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)


class SiteSetting(TimestampMixin, db.Model):
    __tablename__ = "site_settings"
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text, nullable=False)
