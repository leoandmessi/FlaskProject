# -*- coding: utf-8 -*-
import os
import shutil
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_from_directory, send_file
from app.utils import (
    safe_path, allowed_file, zip_folder, safe_filename,
    search_items, format_file_time
)
from config import UPLOAD_FOLDER

# -------------------------- 创建蓝图 --------------------------
# 获取当前文件路径，拼接模板文件夹绝对路径（避免模板找不到）
current_file_dir = os.path.dirname(os.path.abspath(__file__))
template_dir = os.path.join(os.path.dirname(os.path.dirname(current_file_dir)), 'templates')

# 创建文件管理蓝图，路由前缀：/file-manager
file_manager_bp = Blueprint(
    'file_manager',
    __name__,
    template_folder=template_dir,
    url_prefix='/file-manager'
)


# -------------------------- 核心路由 --------------------------
@file_manager_bp.route('/', methods=['GET', 'POST'])
@file_manager_bp.route('/<path:relative_path>', methods=['GET', 'POST'])
def index(relative_path=''):
    """
    首页：支持层级目录浏览、文件/文件夹上传、创建文件夹、模糊查询
    :param relative_path: 当前浏览的相对路径（支持中文）
    """
    # 1. 路径安全校验
    current_abs_path = safe_path(relative_path)
    if not current_abs_path:
        flash('非法路径访问！')
        return redirect(url_for('file_manager.index'))

    # 确保当前目录存在（首次访问/创建新目录时）
    os.makedirs(current_abs_path, exist_ok=True)

    # 2. 处理POST请求（创建文件夹/上传文件）
    if request.method == 'POST':
        # 处理创建文件夹（支持中文名称）
        if 'folder_name' in request.form and request.form['folder_name']:
            folder_name = safe_filename(request.form['folder_name'])
            new_folder_path = os.path.join(current_abs_path, folder_name)

            if not os.path.exists(new_folder_path):
                os.makedirs(new_folder_path)
                flash(f'文件夹「{folder_name}」创建成功！')
            else:
                flash(f'文件夹「{folder_name}」已存在！')

            return redirect(url_for('file_manager.index', relative_path=relative_path))

        # 处理文件/文件夹上传（支持中文名称）
        if 'file' in request.files:
            files = request.files.getlist('file')  # 支持多文件/文件夹上传
            upload_success = False

            for file in files:
                if file.filename == '':
                    continue

                # 获取文件相对路径（保留文件夹层级）
                file_relative_path = request.form.get(f'file_{file.filename}_relative_path', '')
                secure_relative = safe_filename(file_relative_path) if file_relative_path else ''

                # 构建目标路径
                if secure_relative:
                    # 上传的是文件夹内的文件，递归创建目录
                    target_dir = os.path.join(current_abs_path, secure_relative)
                    os.makedirs(target_dir, exist_ok=True)
                    target_path = os.path.join(target_dir, safe_filename(file.filename))
                else:
                    # 上传的是单个文件，校验扩展名
                    if allowed_file(file.filename):
                        target_path = os.path.join(current_abs_path, safe_filename(file.filename))
                    else:
                        flash(f'不支持的文件类型：{file.filename}！')
                        continue

                # 保存文件
                file.save(target_path)
                upload_success = True

            # 提示上传结果
            if upload_success:
                flash('文件/文件夹上传成功！')
            else:
                flash('未选择有效文件！')

            return redirect(url_for('file_manager.index', relative_path=relative_path))

    # 3. 处理GET请求（浏览目录/模糊查询）
    keyword = request.args.get('keyword', '').strip()
    if keyword:
        # 有查询关键词：展示匹配结果
        items = search_items(current_abs_path, keyword)
        flash(f'搜索结果：包含「{keyword}」的文件/文件夹共 {len(items)} 个')
    else:
        # 无查询：展示当前目录所有内容（含更新时间）
        items = []
        for item_name in os.listdir(current_abs_path):
            item_name_utf8 = item_name.encode('utf-8').decode('utf-8')
            item_abs_path = os.path.join(current_abs_path, item_name_utf8)
            item_relative_path = os.path.join(relative_path, item_name_utf8) if relative_path else item_name_utf8

            # 获取并格式化更新时间
            update_time = format_file_time(os.path.getmtime(item_abs_path))

            # 区分文件夹/文件
            if os.path.isdir(item_abs_path):
                items.append({
                    'type': 'folder',
                    'name': item_name_utf8,
                    'path': item_relative_path,
                    'size': '-',
                    'update_time': update_time
                })
            else:
                # 计算文件大小
                file_size = os.path.getsize(item_abs_path)
                if file_size >= 1024 * 1024:
                    file_size = f"{file_size / (1024 * 1024):.2f} MB"
                elif file_size >= 1024:
                    file_size = f"{file_size / 1024:.2f} KB"
                else:
                    file_size = f"{file_size} B"

                items.append({
                    'type': 'file',
                    'name': item_name_utf8,
                    'path': item_relative_path,
                    'size': file_size,
                    'update_time': update_time
                })

        # 排序：文件夹在前，按名称升序
        items.sort(key=lambda x: (x['type'] != 'folder', x['name'].lower()))

    # 4. 构建面包屑导航（支持中文路径）
    breadcrumbs = []
    if relative_path:
        path_parts = relative_path.split(os.sep)
        current_bread_path = ''
        for part in path_parts:
            part_utf8 = part.encode('utf-8').decode('utf-8')
            current_bread_path = os.path.join(current_bread_path, part_utf8) if current_bread_path else part_utf8
            breadcrumbs.append({
                'name': part_utf8,
                'path': current_bread_path
            })

    # 渲染模板
    return render_template(
        'file_manager/filebox.html',
        items=items,
        current_path=relative_path,
        breadcrumbs=breadcrumbs,
        has_parent=bool(relative_path),
        keyword=keyword  # 回显搜索关键词
    )


@file_manager_bp.route('/download/<path:item_path>')
def download(item_path):
    """
    文件/文件夹下载：文件直接下载，文件夹打包为ZIP下载（支持中文名称）
    :param item_path: 文件/文件夹相对路径
    """
    abs_path = safe_path(item_path)
    if not abs_path or not os.path.exists(abs_path):
        flash('文件/文件夹不存在！')
        return redirect(url_for('file_manager.index'))

    # 下载文件夹（打包为ZIP）
    if os.path.isdir(abs_path):
        folder_name = os.path.basename(abs_path)
        zip_data = zip_folder(abs_path)
        return send_file(
            zip_data,
            as_attachment=True,
            download_name=f"{folder_name}.zip",
            mimetype='application/zip'
        )
    # 下载单个文件
    else:
        dir_name = os.path.dirname(abs_path)
        file_name = os.path.basename(abs_path)
        return send_from_directory(
            dir_name,
            file_name,
            as_attachment=True,
            download_name=file_name  # 确保下载文件名是中文
        )


@file_manager_bp.route('/delete/<path:item_path>')
def delete(item_path):
    """
    文件/文件夹删除：递归删除文件夹，直接删除文件（支持中文名称）
    :param item_path: 文件/文件夹相对路径
    """
    abs_path = safe_path(item_path)
    if not abs_path:
        flash('非法路径！')
        return redirect(url_for('file_manager.index'))

    try:
        item_name = os.path.basename(abs_path)
        if os.path.isdir(abs_path):
            # 递归删除文件夹及内容
            shutil.rmtree(abs_path)
            flash(f'文件夹「{item_name}」删除成功！')
        else:
            # 删除单个文件
            os.remove(abs_path)
            flash(f'文件「{item_name}」删除成功！')
    except Exception as e:
        flash(f'删除失败：{str(e)}')

    # 返回删除前的目录
    parent_path = os.path.dirname(item_path)
    return redirect(url_for('file_manager.index', relative_path=parent_path))


@file_manager_bp.route('/parent/<path:current_path>')
def parent_dir(current_path):
    """返回上级目录"""
    parent_path = os.path.dirname(current_path)
    return redirect(url_for('file_manager.index', relative_path=parent_path))