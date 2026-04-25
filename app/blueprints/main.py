from collections import defaultdict
from types import SimpleNamespace

from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from flask_login import current_user
from sqlalchemy import or_, func

from ..extensions import db
from ..models import (
    Brand,
    Product,
    ProductVariant,
    Review,
    Banner,
    NewsPost,
    Order,
    OrderItem,
    FAQ,
    ContactRequest,
)
from ..forms import ContactForm, CheckoutForm, ProductReviewForm
from ..services import get_site_settings
from ..utils import generate_order_code

main_bp = Blueprint("main", __name__)


def _get_cart():
    return session.setdefault("cart", {})


def _cart_items():
    cart = _get_cart()
    items = []
    total = 0
    for key, item in cart.items():
        line_total = item["unit_price"] * item["quantity"]
        total += line_total
        item["line_total"] = line_total
        items.append(item)
    return items, total


def _build_payment_reference(order, prefix="PM"):
    return order.payment_reference or f"{prefix}{order.id:06d}"


def _build_payment_transaction(order):
    return SimpleNamespace(
        transaction_code=_build_payment_reference(order),
        note=(
            "Đây là luồng thanh toán demo để kiểm thử giao diện và quy trình đơn hàng. "
            "Không phát sinh giao dịch thật."
            if order.payment_method in {"momo", "zalopay"}
            else "Chuyển khoản đúng nội dung để admin dễ đối soát đơn hàng."
        ),
    )


def _variant_payload(product):
    payload = []
    for item in product.variants:
        payload.append(
            {
                "id": item.id,
                "color": item.color,
                "storage": item.storage,
                "price": item.price,
                "stock_qty": item.stock_qty,
                "sku": item.sku,
                "image": product.main_image,
            }
        )
    return payload


@main_bp.route("/")
def home():
    banners = Banner.query.filter_by(is_active=True).order_by(Banner.sort_order.asc()).all()
    featured = Product.query.filter_by(is_featured=True).limit(8).all()
    flash_sale = Product.query.filter_by(is_flash_sale=True).limit(8).all()
    best_sellers = Product.query.filter_by(is_best_seller=True).limit(8).all()
    new_launch = Product.query.filter_by(is_new_launch=True).limit(8).all()
    brands = Brand.query.order_by(Brand.name.asc()).all()
    news_posts = NewsPost.query.order_by(NewsPost.created_at.desc()).limit(4).all()
    faqs = FAQ.query.filter_by(is_active=True).order_by(FAQ.sort_order.asc()).limit(5).all()
    return render_template(
        "public/home.html",
        banners=banners,
        featured=featured,
        flash_sale=flash_sale,
        best_sellers=best_sellers,
        new_launch=new_launch,
        brands=brands,
        news_posts=news_posts,
        faqs=faqs,
    )


@main_bp.route("/products")
def products():
    q = request.args.get("q", "").strip()
    brand_slugs = [item.strip() for item in request.args.getlist("brand") if item.strip()]
    price_range = request.args.get("price", "").strip()
    ram = request.args.get("ram", "").strip()
    storage = request.args.get("storage", "").strip()
    color = request.args.get("color", "").strip()
    sort = request.args.get("sort", "featured").strip()

    query = Product.query

    if q:
        query = query.filter(or_(Product.name.ilike(f"%{q}%"), Product.short_description.ilike(f"%{q}%")))
    if brand_slugs:
        query = query.join(Brand).filter(Brand.slug.in_(brand_slugs))
    if price_range:
        price_map = {
            "under-10": (0, 10000000),
            "10-20": (10000000, 20000000),
            "20-30": (20000000, 30000000),
            "30-plus": (30000000, 999999999),
        }
        try:
            if price_range in price_map:
                low, high = price_map[price_range]
            else:
                low, high = price_range.split("-")
                low = int(low)
                high = int(high)
            query = query.filter(func.coalesce(Product.sale_price, Product.base_price).between(low, high))
        except Exception:
            pass
    if ram:
        query = query.filter(Product.ram == ram)
    if storage:
        query = query.filter(or_(Product.storage == storage, Product.variants.any(ProductVariant.storage == storage)))
    if color:
        query = query.filter(Product.variants.any(ProductVariant.color == color))

    price_expr = func.coalesce(Product.sale_price, Product.base_price)
    if sort == "price_asc":
        query = query.order_by(price_expr.asc(), Product.created_at.desc())
    elif sort == "price_desc":
        query = query.order_by(price_expr.desc(), Product.created_at.desc())
    elif sort == "name_asc":
        query = query.order_by(Product.name.asc())
    elif sort == "newest":
        query = query.order_by(Product.created_at.desc())
    else:
        query = query.order_by(Product.is_featured.desc(), Product.is_best_seller.desc(), Product.created_at.desc())

    products = query.distinct().all()
    brands = Brand.query.order_by(Brand.name.asc()).all()
    colors = sorted({v.color for v in ProductVariant.query.all() if v.color})
    rams = sorted({p.ram for p in Product.query.all() if p.ram})
    storages = sorted({item for p in Product.query.all() for item in ([p.storage] if p.storage else [])} | {v.storage for v in ProductVariant.query.all() if v.storage})
    price_ranges = [
        {"value": "under-10", "label": "Dưới 10 triệu"},
        {"value": "10-20", "label": "Từ 10 - 20 triệu"},
        {"value": "20-30", "label": "Từ 20 - 30 triệu"},
        {"value": "30-plus", "label": "Trên 30 triệu"},
    ]
    sort_options = [
        ("featured", "Nổi bật"),
        ("newest", "Mới nhất"),
        ("price_asc", "Giá thấp đến cao"),
        ("price_desc", "Giá cao đến thấp"),
        ("name_asc", "Tên A-Z"),
    ]
    selected_brand_names = [item.name for item in brands if item.slug in brand_slugs]
    return render_template(
        "public/products.html",
        products=products,
        brands=brands,
        colors=colors,
        rams=rams,
        storages=storages,
        price_ranges=price_ranges,
        sort_options=sort_options,
        selected_sort=sort or "featured",
        selected_brands=brand_slugs,
        selected_brand_names=selected_brand_names,
    )


@main_bp.route("/product/<slug>", methods=["GET", "POST"])
def product_detail(slug):
    product = Product.query.filter_by(slug=slug).first_or_404()
    related = Product.query.filter(Product.brand_id == product.brand_id, Product.id != product.id).limit(4).all()
    grouped_variants = defaultdict(list)
    for variant in product.variants:
        grouped_variants[variant.color].append(variant)
    review_form = ProductReviewForm()
    if review_form.validate_on_submit():
        rating = min(max(review_form.rating.data or 5, 1), 5)
        review = Review(
            product_id=product.id,
            customer_name=review_form.customer_name.data.strip(),
            rating=rating,
            content=review_form.content.data.strip(),
        )
        db.session.add(review)
        db.session.commit()
        flash("Cảm ơn bạn đã gửi đánh giá.", "success")
        return redirect(url_for("main.product_detail", slug=slug))

    gallery = [product.main_image] + [img.image_url for img in sorted(product.images, key=lambda x: x.sort_order or 0)]
    gallery = [item for index, item in enumerate(gallery) if item and item not in gallery[:index]]
    variant_payload = _variant_payload(product)
    return render_template(
        "public/product_detail.html",
        product=product,
        related=related,
        grouped_variants=grouped_variants,
        review_form=review_form,
        gallery=gallery,
        variant_payload=variant_payload,
    )


@main_bp.route("/cart")
def cart():
    items, total = _cart_items()
    return render_template("public/cart.html", items=items, total=total)


@main_bp.route("/cart/add", methods=["POST"])
def add_to_cart():
    variant_id = request.form.get("variant_id", type=int)
    quantity = max(request.form.get("quantity", 1, type=int), 1)
    buy_now = request.form.get("buy_now") == "1"
    variant = ProductVariant.query.get_or_404(variant_id)
    product = variant.product
    key = str(variant.id)
    cart = _get_cart()
    if key in cart:
        cart[key]["quantity"] += quantity
    else:
        cart[key] = {
            "variant_id": variant.id,
            "product_id": product.id,
            "product_name": product.name,
            "product_slug": product.slug,
            "image": product.main_image,
            "variant_text": f"{variant.color} / {variant.storage}",
            "unit_price": variant.price,
            "quantity": quantity,
        }
    session.modified = True
    flash("Đã thêm sản phẩm vào giỏ.", "success")
    if buy_now:
        return redirect(url_for("main.checkout"))
    return redirect(url_for("main.cart"))


@main_bp.route("/cart/update", methods=["POST"])
def update_cart():
    variant_id = request.form.get("variant_id")
    quantity = request.form.get("quantity", type=int)
    cart = _get_cart()
    if variant_id in cart:
        if quantity and quantity > 0:
            cart[variant_id]["quantity"] = quantity
        else:
            cart.pop(variant_id, None)
    session.modified = True
    flash("Giỏ hàng đã được cập nhật.", "success")
    return redirect(url_for("main.cart"))


@main_bp.route("/cart/remove/<variant_id>")
def remove_cart_item(variant_id):
    cart = _get_cart()
    cart.pop(str(variant_id), None)
    session.modified = True
    flash("Đã xoá sản phẩm khỏi giỏ.", "success")
    return redirect(url_for("main.cart"))


@main_bp.route("/checkout", methods=["GET", "POST"])
def checkout():
    items, subtotal = _cart_items()
    if not items:
        flash("Giỏ hàng đang trống.", "error")
        return redirect(url_for("main.products"))

    form = CheckoutForm()
    if current_user.is_authenticated and request.method == "GET":
        form.customer_name.data = current_user.full_name
        form.email.data = current_user.email
        form.phone.data = current_user.phone

    if form.validate_on_submit():
        payment_method = (form.payment_method.data or "cod").strip()
        payment_status = "cod" if payment_method == "cod" else "unpaid"

        order = Order(
            user_id=current_user.id if current_user.is_authenticated else None,
            customer_name=form.customer_name.data.strip(),
            email=form.email.data.strip().lower(),
            phone=form.phone.data.strip(),
            address=form.address.data.strip(),
            note=form.note.data.strip() if form.note.data else "",
            subtotal=subtotal,
            shipping_fee=0,
            total_amount=subtotal,
            status="pending",
            payment_method=payment_method,
            payment_status=payment_status,
        )
        db.session.add(order)
        db.session.flush()
        order.order_code = generate_order_code(order.id)
        order.payment_reference = _build_payment_reference(order, "PAY")

        for item in items:
            order_item = OrderItem(
                order_id=order.id,
                product_id=item["product_id"],
                variant_id=item["variant_id"],
                product_name=item["product_name"],
                variant_text=item["variant_text"],
                unit_price=item["unit_price"],
                quantity=item["quantity"],
                line_total=item["line_total"],
            )
            db.session.add(order_item)

        db.session.commit()
        session["cart"] = {}
        flash(f"Đặt hàng thành công. Mã đơn của bạn là {order.order_code}", "success")

        if payment_method == "cod":
            return redirect(url_for("main.track_order", order_code=order.order_code))
        return redirect(url_for("main.payment_order", order_code=order.order_code))

    return render_template("public/checkout.html", items=items, subtotal=subtotal, form=form)


@main_bp.route("/payment/<order_code>")
def payment_order(order_code):
    order = Order.query.filter_by(order_code=order_code).first_or_404()
    transaction = _build_payment_transaction(order)
    return render_template("public/payment_order.html", order=order, transaction=transaction)


@main_bp.route("/payment/<order_code>/bank")
def payment_bank(order_code):
    order = Order.query.filter_by(order_code=order_code).first_or_404()
    settings = get_site_settings()
    bank_info = {
        "bank_name": settings.get("bank_name"),
        "bank_branch": settings.get("bank_branch"),
        "bank_account_number": settings.get("bank_account_number"),
        "bank_account_name": settings.get("bank_account_name"),
        "amount": order.total_amount,
        "transfer_note": f"{settings.get('bank_transfer_prefix', 'DHM')}-{order.order_code}",
    }
    qr_text = (
        f"Ngan hang: {bank_info['bank_name']}\n"
        f"So tai khoan: {bank_info['bank_account_number']}\n"
        f"Chu tai khoan: {bank_info['bank_account_name']}\n"
        f"So tien: {order.total_amount}\n"
        f"Noi dung: {bank_info['transfer_note']}"
    )
    transaction = _build_payment_transaction(order)
    return render_template(
        "public/payment_bank.html",
        order=order,
        bank_info=bank_info,
        qr_text=qr_text,
        transaction=transaction,
    )


@main_bp.route("/payment/<order_code>/momo")
def payment_momo_initiate(order_code):
    order = Order.query.filter_by(order_code=order_code).first_or_404()
    qr_text = f"MOMO|{order.order_code}|{order.total_amount}|Thanh toan demo {order.order_code}"
    return render_template("public/payment_momo_demo.html", order=order, qr_text=qr_text)


@main_bp.route("/payment/<order_code>/momo/confirm", methods=["POST"])
def payment_momo_demo_confirm(order_code):
    order = Order.query.filter_by(order_code=order_code).first_or_404()
    order.payment_status = "paid"
    if order.status == "pending":
        order.status = "confirmed"
    db.session.commit()
    flash("Đã ghi nhận thanh toán MoMo demo cho đơn hàng.", "success")
    return redirect(url_for("main.payment_order", order_code=order.order_code))


@main_bp.route("/payment/<order_code>/zalopay")
def payment_zalopay_initiate(order_code):
    order = Order.query.filter_by(order_code=order_code).first_or_404()
    qr_text = f"ZALOPAY|{order.order_code}|{order.total_amount}|Thanh toan demo {order.order_code}"
    return render_template("public/payment_zalopay_demo.html", order=order, qr_text=qr_text)


@main_bp.route("/payment/<order_code>/zalopay/confirm", methods=["POST"])
def payment_zalopay_demo_confirm(order_code):
    order = Order.query.filter_by(order_code=order_code).first_or_404()
    order.payment_status = "paid"
    if order.status == "pending":
        order.status = "confirmed"
    db.session.commit()
    flash("Đã ghi nhận thanh toán ZaloPay demo cho đơn hàng.", "success")
    return redirect(url_for("main.payment_order", order_code=order.order_code))


@main_bp.route("/track-order", methods=["GET"])
def track_order():
    order_code = request.args.get("order_code", "").strip()
    order = None
    if order_code:
        order = Order.query.filter_by(order_code=order_code).first()
        if not order:
            flash("Không tìm thấy đơn hàng.", "error")
    return render_template("public/track_order.html", order=order)


@main_bp.route("/contact", methods=["GET", "POST"])
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        item = ContactRequest(
            full_name=form.full_name.data.strip(),
            phone=form.phone.data.strip(),
            email=form.email.data.strip() if form.email.data else "",
            message=form.message.data.strip(),
        )
        db.session.add(item)
        db.session.commit()
        flash("Đã gửi yêu cầu tư vấn. Chúng tôi sẽ liên hệ sớm.", "success")
        return redirect(url_for("main.contact"))
    return render_template("public/contact.html", form=form)


@main_bp.route("/news")
def news():
    posts = NewsPost.query.order_by(NewsPost.created_at.desc()).all()
    return render_template("public/news.html", posts=posts)


@main_bp.route("/news/<slug>")
def news_detail(slug):
    post = NewsPost.query.filter_by(slug=slug).first_or_404()
    related = NewsPost.query.filter(NewsPost.id != post.id).order_by(NewsPost.created_at.desc()).limit(3).all()
    return render_template("public/news_detail.html", post=post, related=related)


@main_bp.route("/faq")
def faq():
    faqs = FAQ.query.filter_by(is_active=True).order_by(FAQ.sort_order.asc()).all()
    return render_template("public/faq.html", faqs=faqs)
