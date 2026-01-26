from flask import Flask
from flask_migrate import Migrate

from app.extensions import db
from app.views.home_views import home_bp
from app.views.filebox_views import file_manager_bp
from app.views.assetplan_views import assetplan_bp
import os

from config import UPLOAD_FOLDER,SECRET_KEY,MAX_CONTENT_LENGTH


# 应用工厂函数
def create_app():
    # 初始化主Flask应用
    app = Flask(__name__)
    # 加载配置
    app.config.from_pyfile('../config.py')

    # 初始化数据库（将db与app绑定）
    db.init_app(app)
    migrate = Migrate(app, db)

    # 全局配置（解决中文显示核心）
    app.config['SECRET_KEY'] = SECRET_KEY
    app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
    app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
    app.config['JSON_AS_ASCII'] = False  # 禁止JSON转义中文（flash消息用）

    # 创建上传文件夹
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    # 注册蓝图：基础注册（设置路由前缀）
    app.register_blueprint(home_bp, url_prefix="/")
    app.register_blueprint(file_manager_bp, url_prefix="/filebox")
    app.register_blueprint(assetplan_bp, url_prefix="/assetplan")

    # 初始化数据库（首次运行需执行）
    with app.app_context():
        # db.drop_all()  # 删除所有表
        db.create_all()  # 创建所有数据表

    return app