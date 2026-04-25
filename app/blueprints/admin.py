from datetime import date, timedelta, datetime
from functools import wraps
import os
import uuid

from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from sqlalchemy import func
from werkzeug.utils import secure_filename

from ..extensions import db
from ..models import User, Brand, Product, ProductImage, ProductVariant, ProductSpec, NewsPost, Order, Banner, SiteSetting, ContactRequest

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

def admin_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            flash("Bạn không có quyền truy cập khu vực quản trị.", "error")
            return redirect(url_for("main.home"))
        return view_func(*args, **kwargs)
    return wrapped

def save_uploaded_file(file_storage, folder_path, url_prefix):
    if not file_storage or not file_storage.filename:
        return None

    filename = secure_filename(file_storage.filename)
    ext = os.path.splitext(filename)[1].lower()
    if ext not in [".jpg", ".jpeg", ".png", ".webp"]:
        return None

    os.makedirs(folder_path, exist_ok=True)
    new_name = f"{uuid.uuid4().hex}{ext}"
    save_path = os.path.join(folder_path, new_name)
    file_storage.save(save_path)

    return f"{url_prefix}/{new_name}"


def save_product_main_image(file_storage):
    return save_uploaded_file(
        file_storage,
        current_app.config["PRODUCT_UPLOAD_FOLDER"],
        "/static/uploads/products"
    )


def save_product_extra_images(files):
    uploaded_paths = []
    for file_storage in files:
        path = save_product_main_image(file_storage)
        if path:
            uploaded_paths.append(path)
    return uploaded_paths

def save_brand_logo(file_storage):
    return save_uploaded_file(
        file_storage,
        current_app.config["BRAND_UPLOAD_FOLDER"],
        "/static/uploads/brands"
    )


def save_news_cover(file_storage):
    return save_uploaded_file(
        file_storage,
        current_app.config["NEWS_UPLOAD_FOLDER"],
        "/static/uploads/news"
    )


def save_banner_image(file_storage):
    return save_uploaded_file(
        file_storage,
        current_app.config["BANNER_UPLOAD_FOLDER"],
        "/static/uploads/banners"
    )

def parse_variants(raw):
    variants = []
    for line in (raw or "").splitlines():
        parts = [x.strip() for x in line.split("|")]
        if len(parts) >= 3:
            color, storage, price = parts[:3]
            qty = int(parts[3]) if len(parts) >= 4 and parts[3].isdigit() else 10
            variants.append({"color": color, "storage": storage, "price": int(price), "qty": qty})
    return variants

def parse_specs(raw):
    specs = []
    for idx, line in enumerate((raw or "").splitlines()):
        if ":" in line:
            name, value = line.split(":", 1)
            specs.append({"name": name.strip(), "value": value.strip(), "sort_order": idx})
    return specs

@admin_bp.route("/")
@admin_required
def dashboard():
    total_products = Product.query.count()
    total_orders = Order.query.count()
    total_customers = User.query.filter_by(role="customer").count()
    total_revenue = db.session.query(func.coalesce(func.sum(Order.total_amount), 0)).filter(Order.status != "cancelled").scalar() or 0

    today = date.today()
    labels = []
    revenues = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        start = datetime.combine(day, datetime.min.time())
        end = datetime.combine(day, datetime.max.time())
        revenue = db.session.query(func.coalesce(func.sum(Order.total_amount), 0)).filter(Order.created_at >= start, Order.created_at <= end, Order.status != "cancelled").scalar() or 0
        labels.append(day.strftime("%d/%m"))
        revenues.append(int(revenue))

    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(8).all()
    return render_template("admin/dashboard.html", total_products=total_products, total_orders=total_orders,
                           total_customers=total_customers, total_revenue=total_revenue,
                           labels=labels, revenues=revenues, recent_orders=recent_orders)

@admin_bp.route("/brands")
@admin_required
def brands():
    items = Brand.query.order_by(Brand.created_at.desc()).all()
    return render_template("admin/brands.html", items=items)

@admin_bp.route("/brands/create", methods=["GET", "POST"])
@admin_required
def brand_create():
    if request.method == "POST":
        logo_url = request.form.get("logo_url", "").strip()

        uploaded_logo = save_brand_logo(request.files.get("logo_file"))
        if uploaded_logo:
            logo_url = uploaded_logo

        item = Brand(
            name=request.form.get("name", "").strip(),
            description=request.form.get("description", "").strip(),
            logo_url=logo_url,
        )
        db.session.add(item)
        db.session.commit()
        flash("Đã thêm hãng.", "success")
        return redirect(url_for("admin.brands"))
    return render_template("admin/brand_form.html", item=None)

@admin_bp.route("/brands/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def brand_edit(item_id):
    item = Brand.query.get_or_404(item_id)
    if request.method == "POST":
        item.name = request.form.get("name", "").strip()
        item.description = request.form.get("description", "").strip()

        uploaded_logo = save_brand_logo(request.files.get("logo_file"))
        if uploaded_logo:
            item.logo_url = uploaded_logo
        else:
            item.logo_url = request.form.get("logo_url", "").strip()

        db.session.commit()
        flash("Đã cập nhật hãng.", "success")
        return redirect(url_for("admin.brands"))
    return render_template("admin/brand_form.html", item=item)

@admin_bp.route("/brands/<int:item_id>/delete")
@admin_required
def brand_delete(item_id):
    item = Brand.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash("Đã xoá hãng.", "success")
    return redirect(url_for("admin.brands"))

@admin_bp.route("/products")
@admin_required
def products():
    items = Product.query.order_by(Product.created_at.desc()).all()
    return render_template("admin/products.html", items=items)

@admin_bp.route("/products/create", methods=["GET", "POST"])
@admin_required
def product_create():
    brands = Brand.query.order_by(Brand.name.asc()).all()
    if request.method == "POST":
        main_image = request.form.get("main_image", "").strip()

        uploaded_main = save_product_main_image(request.files.get("main_image_file"))
        if uploaded_main:
            main_image = uploaded_main

        item = Product(
            name=request.form.get("name", "").strip(),
            short_description=request.form.get("short_description", "").strip(),
            description=request.form.get("description", "").strip(),
            main_image=main_image,
            base_price=int(request.form.get("base_price") or 0),
            sale_price=int(request.form.get("sale_price") or 0) or None,
            screen=request.form.get("screen", "").strip(),
            chip=request.form.get("chip", "").strip(),
            ram=request.form.get("ram", "").strip(),
            storage=request.form.get("storage", "").strip(),
            front_camera=request.form.get("front_camera", "").strip(),
            rear_camera=request.form.get("rear_camera", "").strip(),
            battery=request.form.get("battery", "").strip(),
            os=request.form.get("os", "").strip(),
            connectivity=request.form.get("connectivity", "").strip(),
            stock_status=request.form.get("stock_status", "in_stock"),
            is_featured=bool(request.form.get("is_featured")),
            is_flash_sale=bool(request.form.get("is_flash_sale")),
            is_best_seller=bool(request.form.get("is_best_seller")),
            is_new_launch=bool(request.form.get("is_new_launch")),
            supports_installment=bool(request.form.get("supports_installment")),
            brand_id=int(request.form.get("brand_id")),
        )
        db.session.add(item)
        db.session.flush()

        extra_images = [x.strip() for x in request.form.get("extra_images", "").splitlines() if x.strip()]
        uploaded_extra_images = save_product_extra_images(request.files.getlist("extra_image_files"))
        all_extra_images = extra_images + uploaded_extra_images

        for idx, url in enumerate(all_extra_images):
            db.session.add(ProductImage(product_id=item.id, image_url=url, sort_order=idx))

        for idx, spec in enumerate(parse_specs(request.form.get("spec_lines", ""))):
            db.session.add(ProductSpec(product_id=item.id, name=spec["name"], value=spec["value"], sort_order=idx))

        for idx, variant in enumerate(parse_variants(request.form.get("variant_lines", ""))):
            db.session.add(ProductVariant(
                product_id=item.id,
                color=variant["color"],
                storage=variant["storage"],
                price=variant["price"],
                stock_qty=variant["qty"],
                sku=f"SKU-{item.id}-{idx+1}-{variant['color'][:3].upper()}"
            ))

        db.session.commit()
        flash("Đã thêm sản phẩm.", "success")
        return redirect(url_for("admin.products"))

    return render_template("admin/product_form.html", item=None, brands=brands)

@admin_bp.route("/products/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def product_edit(item_id):
    item = Product.query.get_or_404(item_id)
    brands = Brand.query.order_by(Brand.name.asc()).all()

    if request.method == "POST":
        item.name = request.form.get("name", "").strip()
        item.short_description = request.form.get("short_description", "").strip()
        item.description = request.form.get("description", "").strip()

        uploaded_main = save_product_main_image(request.files.get("main_image_file"))
        if uploaded_main:
            item.main_image = uploaded_main
        else:
            item.main_image = request.form.get("main_image", "").strip()

        item.base_price = int(request.form.get("base_price") or 0)
        item.sale_price = int(request.form.get("sale_price") or 0) or None
        item.screen = request.form.get("screen", "").strip()
        item.chip = request.form.get("chip", "").strip()
        item.ram = request.form.get("ram", "").strip()
        item.storage = request.form.get("storage", "").strip()
        item.front_camera = request.form.get("front_camera", "").strip()
        item.rear_camera = request.form.get("rear_camera", "").strip()
        item.battery = request.form.get("battery", "").strip()
        item.os = request.form.get("os", "").strip()
        item.connectivity = request.form.get("connectivity", "").strip()
        item.stock_status = request.form.get("stock_status", "in_stock")
        item.is_featured = bool(request.form.get("is_featured"))
        item.is_flash_sale = bool(request.form.get("is_flash_sale"))
        item.is_best_seller = bool(request.form.get("is_best_seller"))
        item.is_new_launch = bool(request.form.get("is_new_launch"))
        item.supports_installment = bool(request.form.get("supports_installment"))
        item.brand_id = int(request.form.get("brand_id"))

        ProductImage.query.filter_by(product_id=item.id).delete()
        ProductSpec.query.filter_by(product_id=item.id).delete()
        db.session.flush()

        extra_images = [x.strip() for x in request.form.get("extra_images", "").splitlines() if x.strip()]
        uploaded_extra_images = save_product_extra_images(request.files.getlist("extra_image_files"))
        all_extra_images = extra_images + uploaded_extra_images

        for idx, url in enumerate(all_extra_images):
            db.session.add(ProductImage(product_id=item.id, image_url=url, sort_order=idx))

        for idx, spec in enumerate(parse_specs(request.form.get("spec_lines", ""))):
            db.session.add(ProductSpec(product_id=item.id, name=spec["name"], value=spec["value"], sort_order=idx))


        db.session.commit()
        flash("Đã cập nhật sản phẩm.", "success")
        return redirect(url_for("admin.products"))

    return render_template("admin/product_form.html", item=item, brands=brands)

@admin_bp.route("/products/<int:item_id>/delete")
@admin_required
def product_delete(item_id):
    item = Product.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash("Đã xoá sản phẩm.", "success")
    return redirect(url_for("admin.products"))

@admin_bp.route("/news")
@admin_required
def news():
    items = NewsPost.query.order_by(NewsPost.created_at.desc()).all()
    return render_template("admin/news.html", items=items)

@admin_bp.route("/news/create", methods=["GET", "POST"])
@admin_required
def news_create():
    if request.method == "POST":
        item = NewsPost(
            title=request.form.get("title", "").strip(),
            excerpt=request.form.get("excerpt", "").strip(),
            content=request.form.get("content", "").strip(),
            cover_image=request.form.get("cover_image", "").strip(),
            is_featured=bool(request.form.get("is_featured")),
        )
        db.session.add(item)
        db.session.commit()
        flash("Đã thêm bài viết.", "success")
        return redirect(url_for("admin.news"))
    return render_template("admin/news_form.html", item=None)

@admin_bp.route("/news/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def news_edit(item_id):
    item = NewsPost.query.get_or_404(item_id)
    if request.method == "POST":
        item.title = request.form.get("title", "").strip()
        item.excerpt = request.form.get("excerpt", "").strip()
        item.content = request.form.get("content", "").strip()

        uploaded_cover = save_news_cover(request.files.get("cover_image_file"))
        if uploaded_cover:
            item.cover_image = uploaded_cover
        else:
            item.cover_image = request.form.get("cover_image", "").strip()

        item.is_featured = bool(request.form.get("is_featured"))
        db.session.commit()
        flash("Đã cập nhật bài viết.", "success")
        return redirect(url_for("admin.news"))
    return render_template("admin/news_form.html", item=item)

@admin_bp.route("/news/<int:item_id>/delete")
@admin_required
def news_delete(item_id):
    item = NewsPost.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash("Đã xoá bài viết.", "success")
    return redirect(url_for("admin.news"))

@admin_bp.route("/orders")
@admin_required
def orders():
    items = Order.query.order_by(Order.created_at.desc()).all()
    return render_template("admin/orders.html", items=items)

@admin_bp.route("/orders/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def order_edit(item_id):
    item = Order.query.get_or_404(item_id)
    if request.method == "POST":
        item.status = request.form.get("status", "pending")
        item.payment_status = request.form.get("payment_status", item.payment_status or "unpaid")
        db.session.commit()
        flash("Đã cập nhật trạng thái đơn hàng.", "success")
        return redirect(url_for("admin.orders"))
    return render_template("admin/order_form.html", item=item)

@admin_bp.route("/customers")
@admin_required
def customers():
    items = User.query.filter_by(role="customer").order_by(User.created_at.desc()).all()
    return render_template("admin/customers.html", items=items)

@admin_bp.route("/banners")
@admin_required
def banners():
    items = Banner.query.order_by(Banner.sort_order.asc()).all()
    return render_template("admin/banners.html", items=items)

@admin_bp.route("/banners/create", methods=["GET", "POST"])
@admin_required
def banner_create():
    if request.method == "POST":
        image_url = request.form.get("image_url", "").strip()

        uploaded_image = save_banner_image(request.files.get("image_file"))
        if uploaded_image:
            image_url = uploaded_image

        item = Banner(
            title=request.form.get("title", "").strip(),
            subtitle=request.form.get("subtitle", "").strip(),
            image_url=image_url,
            button_text=request.form.get("button_text", "").strip(),
            button_link=request.form.get("button_link", "").strip(),
            is_active=bool(request.form.get("is_active")),
            sort_order=int(request.form.get("sort_order") or 0),
        )
        db.session.add(item)
        db.session.commit()
        flash("Đã thêm banner.", "success")
        return redirect(url_for("admin.banners"))
    return render_template("admin/banner_form.html", item=None)

@admin_bp.route("/banners/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def banner_edit(item_id):
    item = Banner.query.get_or_404(item_id)
    if request.method == "POST":
        item.title = request.form.get("title", "").strip()
        item.subtitle = request.form.get("subtitle", "").strip()

        uploaded_image = save_banner_image(request.files.get("image_file"))
        if uploaded_image:
            item.image_url = uploaded_image
        else:
            item.image_url = request.form.get("image_url", "").strip()

        item.button_text = request.form.get("button_text", "").strip()
        item.button_link = request.form.get("button_link", "").strip()
        item.is_active = bool(request.form.get("is_active"))
        item.sort_order = int(request.form.get("sort_order") or 0)

        db.session.commit()
        flash("Đã cập nhật banner.", "success")
        return redirect(url_for("admin.banners"))
    return render_template("admin/banner_form.html", item=item)

@admin_bp.route("/banners/<int:item_id>/delete")
@admin_required
def banner_delete(item_id):
    item = Banner.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash("Đã xoá banner.", "success")
    return redirect(url_for("admin.banners"))

@admin_bp.route("/settings", methods=["GET", "POST"])
@admin_required
def settings():
    if request.method == "POST":
        for key in [
            "site_name",
            "hero_title",
            "hero_subtitle",
            "section_featured_title",
            "section_news_title",
            "hotline",
            "zalo_url",
            "messenger_url",
            "shop_address",
            "shop_map_url",
            "shop_map_embed_url",
            "bank_name",
            "bank_branch",
            "bank_account_number",
            "bank_account_name",
            "bank_transfer_prefix",
        ]:
            value = request.form.get(key, "").strip()
            item = SiteSetting.query.filter_by(key=key).first()
            if item:
                item.value = value
            else:
                db.session.add(SiteSetting(key=key, value=value))

        db.session.commit()
        flash("Đã cập nhật cấu hình giao diện.", "success")
        return redirect(url_for("admin.settings"))

    items = {item.key: item.value for item in SiteSetting.query.all()}
    return render_template("admin/settings.html", items=items)

@admin_bp.route("/contacts")
@admin_required
def contacts():
    items = ContactRequest.query.order_by(ContactRequest.created_at.desc()).all()
    return render_template("admin/contacts.html", items=items)