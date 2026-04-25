from .models import SiteSetting
from .utils import build_maps_embed_url

DEFAULT_SETTINGS = {
    "site_name": "SmartTech Store",
    "hero_title": "Sắm smartphone premium, giá tốt mỗi ngày",
    "hero_subtitle": "Chính hãng, trả góp, flash sale và giao nhanh toàn quốc.",
    "cta_primary": "Mua ngay",
    "cta_secondary": "Liên hệ tư vấn",
    "hotline": "1900 1234",
    "zalo_url": "https://zalo.me/0123456789",
    "messenger_url": "https://m.me/yourpage",
    "section_featured_title": "Sản phẩm nổi bật",
    "section_news_title": "Tin tức công nghệ",
    "shop_address": "Lý Thường Kiệt, Đồng Hới, Quảng Bình",
    "shop_map_url": "",
    "shop_map_embed_url": "",
    "bank_name": "MB Bank",
    "bank_branch": "Chi nhánh Đồng Hới",
    "bank_account_number": "0900000001",
    "bank_account_name": "DONG HOI MOBILE",
    "bank_transfer_prefix": "DHM",
}


def get_site_settings():
    settings = {item.key: item.value for item in SiteSetting.query.all()}
    merged = DEFAULT_SETTINGS.copy()
    merged.update(settings)
    merged["shop_map_embed_final_url"] = build_maps_embed_url(
        merged.get("shop_map_embed_url", ""),
        merged.get("shop_map_url", ""),
        merged.get("shop_address", ""),
    )
    return merged
