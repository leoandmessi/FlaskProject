from flask import Blueprint, render_template

# 创建首页蓝图，无URL前缀（首页直接访问/）
home_bp = Blueprint(
    'home',          # 蓝图名称
    __name__,
    template_folder='templates'  # 模板目录
)

# 首页路由
@home_bp.route('/')
def index():
    # 传递跳转链接数据（也可直接在模板写死，这里演示动态传递）
    return render_template('home/index.html')

@home_bp.route('/about')
def about():
    return render_template('home/about.html')