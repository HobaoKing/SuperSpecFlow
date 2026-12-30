from statistics import mean


# 返回每次状态变化的累计时刻，缺资料的申请会提前结束。
def export(index):
    if index % 5 == 0:
        yield 10, "rejected"
        return
    yield 60, "loaded"
    yield 75, "queued"
    yield 105, "downloadable"


# 汇总每条申请的首次响应，遇到终止状态或排队回执即停止计时。
def report():
    times = []
    for index in range(100):
        for elapsed, status in export(index):
            if status != "loaded":
                times.append(elapsed)
                break
    return mean(times)


if __name__ == "__main__":
    print(report())
