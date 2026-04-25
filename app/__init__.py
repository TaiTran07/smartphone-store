from flask import Flask
from sqlalchemy import text
from .config import Config
from .extensions import db, login_manager, migrate, limiter
from .models import *
from .blueprints.main import main_bp
from .blueprints.auth import auth_bp
from .blueprints.admin import admin_bp


def _ensure_runtime_schema(app):
    with app.app_context():
        db.create_all()

        inspector = db.inspect(db.engine)
        if "orders" in inspector.get_table_names():
            existing_columns = {column["name"] for column in inspector.get_columns("orders")}
            statements = []
            if "payment_method" not in existing_columns:
                statements.append("ALTER TABLE orders ADD COLUMN payment_method VARCHAR(30) DEFAULT 'cod'")
            if "payment_status" not in existing_columns:
                statements.append("ALTER TABLE orders ADD COLUMN payment_status VARCHAR(30) DEFAULT 'cod'")
            if "payment_reference" not in existing_columns:
                statements.append("ALTER TABLE orders ADD COLUMN payment_reference VARCHAR(80)")

            for statement in statements:
                db.session.execute(text(statement))
            if statements:
                db.session.commit()

        admin = User.query.filter_by(email="admin@smarttech.local").first()
        if admin and admin.full_name != "Admin":
            admin.full_name = "Admin"
            db.session.commit()


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    limiter.init_app(app)

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    from .utils import (
        currency_format,
        sale_percent,
        order_status_text,
        stock_badge_class,
        payment_method_text,
        payment_status_text,
    )

    app.jinja_env.filters["currency"] = currency_format
    app.jinja_env.filters["sale_percent"] = sale_percent
    app.jinja_env.filters["order_status_text"] = order_status_text
    app.jinja_env.filters["stock_badge_class"] = stock_badge_class
    app.jinja_env.filters["payment_method_text"] = payment_method_text
    app.jinja_env.filters["payment_status_text"] = payment_status_text

    @app.context_processor
    def inject_site_config():
        from .services import get_site_settings
        return {"site_settings": get_site_settings()}

    _ensure_runtime_schema(app)
    return app
