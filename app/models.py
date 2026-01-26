from app.extensions import db

class assetplan_info(db.Model):
    __tablename__ = 'assetplan_info'  # 数据表名（可选，默认是类名小写）

    # 字段定义
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 主键自增
    assetplanname = db.Column(db.String(200), nullable=False)
    assetplancode = db.Column(db.String(50), nullable=False)
    manager = db.Column(db.String(200))
    creditmanager = db.Column(db.String(50))


class prod_info(db.Model):
    __tablename__ = 'prod_info'  # 数据表名（可选，默认是类名小写）

    # 字段定义
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 主键自增
    prodname = db.Column(db.String(200), nullable=False)  # 用户名，非空
    manager = db.Column(db.String(50))


class ssd_gene(db.Model):
    __tablename__ = 'ssd_gene'  # 数据表名（可选，默认是类名小写）

    # 字段定义
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 主键自增
    prodname = db.Column(db.String(200), nullable=False)  # 用户名，非空
    assetplanname = db.Column(db.String(200), nullable=False)
    assetplancode = db.Column(db.String(200), nullable=False)
    amt = db.Column(db.DECIMAL(18, 2))
    share = db.Column(db.DECIMAL(18, 2))
    genedate = db.Column(db.String(20), nullable=False)
    dateno = db.Column(db.Integer, nullable=False)




