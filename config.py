# -*- coding: utf-8 -*-
import os
# 数据库配置
SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://dgyhzgdev:1hang+8lu+3QT@gz-cdb-ap5su0cv.sql.tencentcdb.com:28589/dgyhzg-dev'
SQLALCHEMY_TRACK_MODIFICATIONS = False  # 关闭不必要的警告
SECRET_KEY = '2026_dgzg_258qazhxi564fv'  # Flask必需的密钥

# 项目根目录
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Flask应用核心配置
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')  # 文件存储根路径
MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 最大上传大小：100MB

# 允许的文件扩展名（可按需扩展）
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx', 'xlsx', 'zip', 'rar', '7z', 'md', 'csv'}
