# 导入Blueprint类
import logging
from decimal import Decimal
from io import BytesIO

from docx import Document
from flask import Blueprint, render_template, request, jsonify, send_file
import os
from datetime import datetime

# 从扩展文件导入db
from app.extensions import db
# 导入模型类
from app.models import assetplan_info, prod_info, ssd_gene

# 1. 创建蓝图实例：参数1=蓝图名（唯一标识），参数2=模块名（通常为__name__）
assetplan_bp = Blueprint(
    name="assetplan",  # 蓝图名
    import_name=__name__,  # 模块名，Flask用于查找模板/静态资源
)


@assetplan_bp.route('/test')
def db_operations():
    db.session.add_all([
        assetplan_info(assetplanname='李四', assetplancode=21),
        assetplan_info(assetplanname='王五', assetplancode=19)
    ])
    db.session.commit()  # 提交会话（必须执行，否则数据不写入数据库）


# 2. 给蓝图绑定路由和视图函数（用法与@app.route一致）
@assetplan_bp.route('/')
def index():
    """渲染表单页面"""
    return render_template('assetplan/assetplan.html')


@assetplan_bp.route('/api/autocomplete', methods=['GET'])
def autocomplete():
    try:
        field = request.args.get('field')
        term = request.args.get('term', '').strip()
        if not field:
            return jsonify([])

        # 数据库查询
        if field == 'assetplanname':
            query = assetplan_info.query.filter(assetplan_info.assetplanname.like(f'%{term}%')).all()
        elif field == 'prodname':
            query = prod_info.query.filter(prod_info.prodname.like(f'%{term}%')).all()
        else:
            return jsonify([])
        # 提取查询结果
        result = [getattr(item, field) for item in query]
        return jsonify(result)

    except Exception as e:
        print(f"数据库查询异常：{e}")
        return jsonify([])



@assetplan_bp.route('/api/geneword', methods=['POST'])
def geneword():
    """
    核心接口：接收前端表单参数，基于 Word 模板生成文档并返回二进制流
    """
    try:
        # 1. 接收前端 FormData 格式参数（关键：用 request.form.get()，设置默认值避免空值）
        prodname = request.form.get('prodname', '').strip()
        assetplanname = request.form.get('assetplanname', '').strip()
        amt = request.form.get('amt', '').strip()
        share = request.form.get('share', '').strip()
        dateno = request.form.get('dateno', '').strip()

        # 调试：打印获取到的参数（生产环境可删除）
        print("=== 后端接收的参数 ===")
        print(f"prodname: '{prodname}'")
        print(f"assetplanname: '{assetplanname}'")
        print(f"amt: '{amt}'")
        print(f"share: '{share}'")
        print(f"dateno: '{dateno}'")

        # 2. 校验模板文件是否存在（避免模板加载失败）
        template_path = 'app/templates/assetplan/template.docx'
        if not os.path.exists(template_path):
            raise FileNotFoundError(f"Word 模板文件不存在：{template_path}")

        # 3. 加载 Word 模板
        doc = Document(template_path)

        # 计算时间
        today = datetime.today()  # 获取当前本地日期
        date_num = today.strftime("%Y%m%d")  # 数字格式：YYYYMMDD（如 20251212）
        date_chinese = today.strftime("%Y年%m月%d日")  # 中文格式：YYYY年MM月DD日（如 2025年12月12日）
        # 计算assetplancode
        assetplan_instance = assetplan_info.query.filter_by(assetplanname=assetplanname).first()
        assetplancode = assetplan_instance.assetplancode

        amt_processed = f"{to_decimal(amt):,.2f}"
        share_processed = f"{to_decimal(share):,.2f}"
        if not amt:  # 等价于 amt == '' or amt is None
            amt = None
            amt_processed = '/'
        if not share:  # 等价于 amt == '' or amt is None
            share = None
            share_processed = '/'
        if not dateno:  # 等价于 amt == '' or amt is None
            dateno = '01'

        # 4. 构造填充数据字典（与模板占位符一一对应）
        form_data = {
            "prodname": prodname,
            "assetplanname": assetplanname,
            "assetplancode": assetplancode,
            "amt": amt_processed,
            "share": share_processed,
            "date_num": date_num,
            "dateno": date_num+"-"+dateno,
            "date_chinese": date_chinese
        }

        print(form_data)

        # 记录数据库日志
        db.session.add_all([
            ssd_gene(prodname=prodname, assetplanname=assetplanname, assetplancode=assetplancode, amt=amt,
                     share=share, genedate=date_num, dateno=dateno),
        ])
        db.session.commit()  # 提交会话（必须执行，否则数据不写入数据库）

        # 5. 填充模板占位符（保留模板格式，替换所有匹配的占位符）
        # 替换段落中的占位符
        for paragraph in doc.paragraphs:
            for run in paragraph.runs:
                for key, value in form_data.items():
                    placeholder = f'{{{{{key}}}}}'  # 对应模板中的 {{prodname}} 格式
                    if placeholder in run.text:
                        run.text = run.text.replace(placeholder, value or '未填写')

        # 替换表格中的占位符（若模板包含表格，可选添加）
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            for key, value in form_data.items():
                                placeholder = f'{{{{{key}}}}}'
                                if placeholder in run.text:
                                    run.text = run.text.replace(placeholder, value or '未填写')

        # 6. 将生成的 Word 写入内存缓冲区（无需保存到本地，高效返回）
        buffer = BytesIO()
        doc.save(buffer)
        buffer.seek(0)  # 关键：将文件指针移到缓冲区开头，否则后端返回空流

        # 7. 构造下载文件名，返回二进制流响应
        download_filename = f"{dateno}.docx"
        return send_file(
            buffer,
            as_attachment=True,  # 标记为附件，触发下载
            download_name=download_filename,  # 下载文件名
            mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document"  # Word 对应的 MIME 类型
        )

    except FileNotFoundError as e:
        return f"错误：Word 模板文件不存在 - {str(e)}", 500
    except Exception as e:
        return f"错误：生成 Word 文档失败 - {str(e)}", 500


def to_decimal(value):
    if not value:
        return Decimal("0.00")
    try:
        return Decimal(str(value)).quantize(Decimal("0.00"))  # 强制保留两位小数
    except (ValueError, TypeError):
        return Decimal("0.00")