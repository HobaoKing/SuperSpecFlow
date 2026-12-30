import json


# 相册使用来源和来源内部编号定位一张照片。
def key(source, number):
    return f"{source}/{number}"


# 保存所有已导入的照片，返回本地文件内容。
def archive(photos):
    return json.dumps({key(source, n): name for source, n, name in photos})


# 从本地相册读取指定名称，找不到时返回空值。
def find(raw, source, number):
    return json.loads(raw).get(key(source, number))
