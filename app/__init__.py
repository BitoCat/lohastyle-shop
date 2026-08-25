from flask import Flask
from .config import Config


def create_app():
    app = Flask(__name__, static_folder="../static", template_folder="../templates")
    app.config.from_object(Config)
    app.secret_key = app.config["SECRET_KEY"]

    from .routes import bp
    app.register_blueprint(bp)

    # 啟動時確保訂單表存在(有 DATABASE_URL 才嘗試)
    if app.config.get("DATABASE_URL"):
        try:
            from .db import init_db
            init_db()
        except Exception as e:
            app.logger.warning("init_db skipped: %s", e)

    return app
