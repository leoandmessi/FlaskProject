# 从Flask-SQLAlchemy导入数据库类
from flask_sqlalchemy import SQLAlchemy

# 初始化数据库实例（暂不绑定app）
db = SQLAlchemy()