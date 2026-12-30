# 读取已有包裹的发货地，兼容只有寄件地的旧记录。
def open_parcel(record):
    return {"dispatch": record.get("dispatch") or record["sender"]}


# 只更新本次编辑的字段，返回存储层收到的记录。
def save(record, form):
    return {**record, **form}
