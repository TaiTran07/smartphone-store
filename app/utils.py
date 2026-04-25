import re
from urllib.parse import quote_plus


def slugify(text):
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    text = re.sub(r"\s+", "-", text)
    return text


def currency_format(value):
    try:
        return f"{int(value):,}".replace(",", ".") + " đ"
    except Exception:
        return "0 đ"


def sale_percent(product):
    if product and product.base_price and product.sale_price and product.sale_price < product.base_price:
        return int(round((product.base_price - product.sale_price) * 100 / product.base_price))
    return 0


def order_status_text(status):
    return {
        "pending": "Chờ xác nhận",
        "confirmed": "Đã xác nhận",
        "shipping": "Đang giao",
        "completed": "Hoàn tất",
        "cancelled": "Đã huỷ",
    }.get(status, status)


def payment_method_text(method):
    return {
        "cod": "Thanh toán khi nhận hàng",
        "bank": "Chuyển khoản ngân hàng",
        "momo": "MoMo Demo",
        "zalopay": "ZaloPay Demo",
    }.get(method or "cod", method or "Thanh toán khi nhận hàng")


def payment_status_text(status):
    return {
        "cod": "Thanh toán khi nhận hàng",
        "unpaid": "Chưa thanh toán",
        "pending_review": "Chờ đối soát",
        "paid": "Đã thanh toán",
        "failed": "Thanh toán thất bại",
    }.get(status or "unpaid", status or "Chưa thanh toán")


def stock_badge_class(status):
    return {
        "in_stock": "bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/30",
        "low_stock": "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/30",
        "out_stock": "bg-rose-500/15 text-rose-300 ring-1 ring-rose-500/30",
    }.get(status, "bg-slate-500/15 text-slate-300 ring-1 ring-slate-500/30")


def build_maps_embed_url(raw_embed_url="", map_url="", address=""):
    raw_embed_url = (raw_embed_url or "").strip()
    map_url = (map_url or "").strip()
    address = (address or "").strip()

    iframe_match = re.search(r"src=['\"]([^'\"]+)['\"]", raw_embed_url)
    if iframe_match:
        raw_embed_url = iframe_match.group(1)

    if raw_embed_url and "embed" in raw_embed_url:
        return raw_embed_url

    query = address or map_url
    if not query:
        return ""

    return f"https://www.google.com/maps?q={quote_plus(query)}&output=embed"


def generate_order_code(order_id):
    return f"ORD{order_id:06d}"
