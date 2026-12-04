"""共享器材预约 B 模块的 Flask 注册入口。"""

from .db import close_db
from .http import bp


def init_app(app):
    app.register_blueprint(bp)
    app.teardown_appcontext(close_db)
