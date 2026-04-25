import json
from pathlib import Path
from app import create_app
from app.extensions import db
from app.models import User, Brand, Product, ProductImage, ProductVariant, ProductSpec, Review, Banner, NewsPost, FAQ, SiteSetting

BASE_DIR = Path(__file__).resolve().parent
DATA = json.loads((BASE_DIR / "seed_data.json").read_text(encoding="utf-8"))

app = create_app()

def seed():
    with app.app_context():
        db.drop_all()
        db.create_all()

        admin = User(full_name="Admin", email="admin@smarttech.local", phone="0900000001", role="admin")
        admin.set_password("Admin@123")
        customer = User(full_name="Nguyễn Khách", email="customer1@example.com", phone="0900000002", role="customer")
        customer.set_password("Customer@123")
        db.session.add_all([admin, customer])
        db.session.commit()

        for row in DATA["brands"]:
            db.session.add(Brand(id=row["id"], name=row["name"], description=row["description"], logo_url=row["logo_url"]))
        db.session.commit()

        for row in DATA["products"]:
            db.session.add(Product(**row))
        db.session.commit()

        for row in DATA["images"]:
            db.session.add(ProductImage(**row))
        for row in DATA["variants"]:
            db.session.add(ProductVariant(**row))
        for row in DATA["specs"]:
            db.session.add(ProductSpec(**row))
        for row in DATA["reviews"]:
            db.session.add(Review(**row))
        for row in DATA["news"]:
            db.session.add(NewsPost(**row))
        for row in DATA["banners"]:
            db.session.add(Banner(**row))
        for row in DATA["faqs"]:
            db.session.add(FAQ(**row))
        for row in DATA["settings"]:
            db.session.add(SiteSetting(**row))
        db.session.commit()

        print("Seed completed")
        print("Admin login: admin@smarttech.local / Admin@123")
        print("Customer login: customer1@example.com / Customer@123")

if __name__ == "__main__":
    seed()
