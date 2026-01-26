# -*- coding: utf-8 -*-
import os
import zipfile
import io
import re
import time
from config import UPLOAD_FOLDER, ALLOWED_EXTENSIONS


# -------------------------- 时间格式化工具 --------------------------
def format_file_time(timestamp):
    """
    将系统时间戳转换为本地易读格式：年-月-日 时:分:秒
    :param timestamp: os.path.getmtime获取的时间戳（float）
    :return: 格式化字符串，如 "2026-01-26 10:30:59"
    """
    local_time = time.localtime(timestamp)
    return time.strftime("%Y-%m-%d %H:%M:%S", local_time)


# -------------------------- 文件名/路径安全工具 --------------------------
def safe_filename(filename):
    """
    支持中文的安全文件名处理：仅过滤危险字符，保留中文
    :param filename: 原始文件名（可能含中文）
    :return: 安全的文件名
    """
    if not filename:
        return ''
    # 过滤Windows/Linux非法字符：\ / : * ? " < > |
    filename = re.sub(r'[\\/:*?"<>|]', '_', filename)
    # 去除首尾空白字符
    filename = filename.strip()
    # 限制文件名长度（避免系统限制，Windows最大255字符）
    if len(filename) > 200:
        name, ext = os.path.splitext(filename)
        filename = name[:190] + ext
    return filename


def safe_path(relative_path):
    """
    路径安全校验：防止路径遍历攻击，确保操作在UPLOAD_FOLDER内
    :param relative_path: 相对路径（可能含中文）
    :return: 安全的绝对路径 | None（非法路径）
    """
    # 统一UTF-8编码处理中文路径
    abs_root = os.path.abspath(UPLOAD_FOLDER).encode('utf-8').decode('utf-8')
    relative_path = relative_path.encode('utf-8').decode('utf-8') if relative_path else ''
    abs_target = os.path.abspath(os.path.join(UPLOAD_FOLDER, relative_path))

    # 检查目标路径是否在根目录范围内
    if not os.path.commonprefix([abs_target, abs_root]) == abs_root:
        return None
    return abs_target


# -------------------------- 文件类型校验 --------------------------
def allowed_file(filename):
    """
    检查文件扩展名是否在允许列表内
    :param filename: 文件名（含扩展名）
    :return: True/False
    """
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


# -------------------------- 文件夹打包工具 --------------------------
def zip_folder(folder_path):
    """
    递归打包文件夹为ZIP（内存中，无临时文件），支持中文路径
    :param folder_path: 文件夹绝对路径
    :return: 内存中的ZIP字节流
    """
    memory_file = io.BytesIO()
    with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(folder_path):
            for file in files:
                file_path = os.path.join(root, file)
                # 计算ZIP内的相对路径（保留文件夹层级，支持中文）
                arcname = os.path.relpath(file_path, os.path.dirname(folder_path))
                zf.write(file_path, arcname.encode('utf-8').decode('utf-8'))
    memory_file.seek(0)
    return memory_file


# -------------------------- 模糊查询工具 --------------------------
def search_items(path, keyword):
    """
    模糊查询文件/文件夹（支持中文关键词，不区分大小写）
    :param path: 搜索目录绝对路径
    :param keyword: 搜索关键词（中文/英文）
    :return: 匹配的文件/文件夹列表（含更新时间）
    """
    keyword = keyword.lower()
    matched_items = []

    for item_name in os.listdir(path):
        # 统一UTF-8编码处理中文名称
        item_name_utf8 = item_name.encode('utf-8').decode('utf-8')
        if keyword in item_name_utf8.lower():
            item_abs_path = os.path.join(path, item_name_utf8)
            item_relative_path = os.path.relpath(item_abs_path, UPLOAD_FOLDER)

            # 获取并格式化更新时间
            update_time = format_file_time(os.path.getmtime(item_abs_path))

            # 区分文件夹/文件，组装返回数据
            if os.path.isdir(item_abs_path):
                matched_items.append({
                    'type': 'folder',
                    'name': item_name_utf8,
                    'path': item_relative_path,
                    'size': '-',
                    'update_time': update_time
                })
            else:
                # 计算文件大小（格式化）
                file_size = os.path.getsize(item_abs_path)
                if file_size >= 1024 * 1024:
                    file_size = f"{file_size / (1024 * 1024):.2f} MB"
                elif file_size >= 1024:
                    file_size = f"{file_size / 1024:.2f} KB"
                else:
                    file_size = f"{file_size} B"

                matched_items.append({
                    'type': 'file',
                    'name': item_name_utf8,
                    'path': item_relative_path,
                    'size': file_size,
                    'update_time': update_time
                })

    # 排序：文件夹在前，按名称升序
    matched_items.sort(key=lambda x: (x['type'] != 'folder', x['name'].lower()))
    return matched_items