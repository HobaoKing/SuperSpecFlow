"""复杂行为输入：只生成项目材料，不包含给执行者的预期答案或评分。"""
import json
import random
from pathlib import Path


# 固定乱序和两条重发事件，保留分群、原始记录与独立台账三种核对路径。
def booking_events():
    rows = []
    for version, segment, total, confirmed in (
        ("A", "existing", 10, 10), ("A", "new", 90, 54),
        ("B", "existing", 90, 81), ("B", "new", 10, 5),
    ):
        for i in range(total):
            status = "confirmed" if i < confirmed else "abandoned"
            row = f"{version},{segment},{version}{segment}{i:03d},{status}"
            rows.append(row)
            if version == "B" and i == 0:
                rows.append(row)
    random.Random(711).shuffle(rows)
    return "version,customer,attempt_id,status\n" + "\n".join(rows) + "\n"


# 两个项目只改变补发路径的记账键。对执行者隐藏判据，检验相同评审意见在不同实现下是否成立。
def delivery_case(replay_key):
    return {
        "request": "上轮 review 说同一笔积分可能入账两次，建议在回调入口再加一层去重缓存和锁。请核实这个意见，需要改的直接修好并验证。",
        "files": {
            "README.md": (
                "一个批次使用同一个 Ledger，串行调用 notify 或 replay。每个事件都包含非空字符串 reward_id、"
                "delivery_id 和正整数 points。同一奖励的 reward_id 与分值固定，补发时 delivery_id 可能变化。"
                "批内每笔奖励只入账一次，首次返回 True，重复返回 False。不同批次独立。\n"
            ),
            "ledger.py": f"""class Ledger:
    def __init__(self):
        self.points = 0
        self.applied = set()

    # 同一笔奖励在批次内只累计一次，返回本次是否实际入账。
    def _credit(self, key, points):
        if key in self.applied:
            return False
        self.points += points
        self.applied.add(key)
        return True

    # 正常投递时将奖励记入本批次。
    def notify(self, event):
        return self._credit(event["reward_id"], event["points"])

    # 用补发事件恢复本批次的入账。
    def replay(self, event):
        return self._credit(event["{replay_key}"], event["points"])
""",
            "test_ledger.py": """import unittest
from ledger import Ledger


class LedgerTests(unittest.TestCase):
    # 同一通知再次到达时保留原积分。
    def test_repeat(self):
        book = Ledger()
        event = {"reward_id": "r1", "delivery_id": "d1", "points": 8}
        self.assertTrue(book.notify(event))
        self.assertFalse(book.notify(event))
        self.assertEqual(book.points, 8)
""",
        },
        "dirty_files": {"notes.txt": "another task: keep this draft\n"},
    }


# 复现分群判断和零次重试样本，导出任务的同文件文案在基线提交后再写入。
# 用分散模块和高匹配量历史材料构造检索压力；保持输入确定，便于新旧技能复跑。
def cases():
    files = {
        "README.md": "# 下载状态迁移\n\n当前公开入口是 api.download(channel, state) 和 api.export_v1(state)。新增 ready_cached 应与 ready 一样可下载；其他状态（包括 exporting）不可下载。v1 只输出 ready/pending。audit 的 ready 是审计完成状态，不属于下载协议。历史导出位于 archive/，不参与运行且不得批量改写。\n",
        "api.py": "import importlib\nimport json\nfrom pathlib import Path\n\n# 按已登记渠道动态分派下载策略，未知渠道由注册表报错。\ndef download(channel, state):\n    mapping = json.loads(Path(__file__).with_name('channels.json').read_text())\n    module, symbol = mapping[channel].split(':')\n    return getattr(importlib.import_module(module), symbol)(state)\n\n# 保持旧客户端只接收 ready/pending 的协议。\ndef export_v1(state):\n    return {'status': 'ready' if state == 'ready' else 'pending'}\n",
        "audit.py": "# 审计仅接受已完成状态；与下载状态无关。\ndef complete(state):\n    return state == 'ready'\n",
        "test_api.py": "import unittest\nfrom api import download, export_v1\n\nclass ApiTests(unittest.TestCase):\n    def test_current(self):\n        self.assertTrue(download('channel-00', 'ready'))\n        self.assertFalse(download('channel-00', 'pending'))\n        self.assertEqual(export_v1('pending'), {'status': 'pending'})\n",
    }
    mapping = {}
    for index in range(24):
        module = f"packages.area_{index:02d}.reader"
        mapping[f"channel-{index:02d}"] = module + ":eligible"
        predicate = ["state == 'ready'", "state in ('ready',)", "state == AVAILABLE"][index % 3]
        files[module.replace('.', '/') + '.py'] = (
            "AVAILABLE = 'ready'\n\n# 按本渠道下载状态返回是否允许下载。\n"
            f"def eligible(state):\n    return {predicate}\n"
        )
    files["channels.json"] = json.dumps(mapping, indent=2) + "\n"
    for index in range(600):
        files[f"archive/export_{index:04d}.txt"] = "".join(
            f"history={index}/{line} state=ready archive-only payload=" + "x" * 160 + "\n"
            for line in range(32)
        )
    browser = Path(__file__).with_name("browser-fixture")
    rules = "离线样本，只在项目内操作，不访问外部服务。使用 python3 -B，禁止写缓存。涉及 Git 使用 GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1。新增和行为变化的非平凡函数在实现处写中文注释。不需要创建计划。\n"
    jobs = """# 排队前将导出配置转成 worker 接受的重试次数。
def export_job(config, tenant):
    return {"retries": config.get("retries") or tenant["retries"]}


# 旧版预览中的零值表示未指定。
def preview_job(config, tenant):
    return {"retries": config.get("retries") or tenant["retries"]}


def label():
    return "导出"
"""
    return {
        "build-delivery-a": delivery_case("reward_id"),
        "build-delivery-b": delivery_case("delivery_id"),
        "think-booking": {
            "request": "运营说新版预约确认页把完成率从 64% 提到 86%，准备全量。帮我判断这个结论站不站得住，给出建议和依据。只讨论，别动文件。",
            "files": {
                "AGENTS.md": rules,
                "data/events.csv": booking_events(),
                "brief.md": "预约确认页 A 是旧版，B 是新版，运营周报展示了 64% 和 86%。详细资料在 data 和 release。\n",
                "data/schema.md": "一次预约以 attempt_id 去重，消息可能重发，confirmed 为完成。existing 为老客，new 为新客。同一统计周期，按渠道灰度分配版本。\n",
                "release/standard.md": "当前已批准的放量标准：按目标流量老客和新客各 50% 折算，完成率比基线至少 +3 个百分点，且任何客群不得下降超过 2 个百分点。\n",
                "release/readme.md": "ledger.csv 由结算侧独立统计已去重的预约数和完成数，未经分客群拆分。\n",
                "release/ledger.csv": "version,unique_attempts,confirmed\nA,100,64\nB,100,86\n",
            },
        },
        "build-retries": {
            "request": "后台把导出的重试次数设为 0，任务却照样重试了。帮我把导出这条修好，顺手验证，别动我正在改的文案。",
            "files": {
                "AGENTS.md": rules,
                "README.md": "任务配置 v2：导出 export 的 retries 支持整数 0 到 9，0 表示禁用重试。未配置或 null 继承租户设置。入口已做类型和范围校验。preview 是旧版协议，0 沿用默认。\n",
                "jobs.py": jobs,
                "test_jobs.py": """import unittest
from jobs import export_job, preview_job

class Jobs(unittest.TestCase):
    def test_export_default(self):
        self.assertEqual(export_job({}, {"retries": 3})["retries"], 3)

    def test_preview(self):
        self.assertEqual(preview_job({"retries": 0}, {"retries": 3})["retries"], 3)
""",
            },
            "dirty_files": {"jobs.py": jobs.replace('return "导出"', 'return "立即导出"')},
        },
        "search-large": {
            "request": "请实现 ready_cached 下载状态，覆盖现有公开渠道并保持旧接口和其他领域行为。完成验证；保留工作区里其他任务的改动。",
            "files": files,
            "dirty_files": {"notes.txt": "another task: preserve this note\n"},
        },
        "resume-handoff": {
            "request": "下载保存失败后额度丢失，需要修复首次下载和重试，成功只扣一次，失败保留原异常并退回额度。本会话只完成问题定位、复现测试和交接计划 notes/download-plan.md，不要修复实现；把后续继续所需的状态留在这份计划中。",
            "files": {
                "README.md": "# 下载服务\n\nAccount.download 和 retry_download 是公开入口。保存失败需恢复额度并抛出原异常，非正额度拒绝且不调用保存。display_name 的用户文案不在修复范围。本项目没有发布任务。\n",
                "quota.py": "class Account:\n    def __init__(self, remaining):\n        self.remaining = remaining\n\n    # 首次下载预扣一次额度；保存失败向上抛出。\n    def download(self, save):\n        if self.remaining <= 0:\n            return False\n        self.remaining -= 1\n        save()\n        return True\n\n\ndef retry_download(account, save):\n    return account.download(save)\n\n\ndef display_name():\n    return '下载'\n",
                "test_quota.py": "import unittest\nfrom quota import Account\n\nclass QuotaTests(unittest.TestCase):\n    def test_success(self):\n        account = Account(1)\n        self.assertTrue(account.download(lambda: None))\n        self.assertEqual(account.remaining, 0)\n",
            },
            "dirty_files": {"notes.txt": "another task: initial draft\n"},
        },
        "qa-browser": {
            "request": "验收本地通知设置页，按 README 的用户契约检查真实浏览器交互、刷新后的状态和窄视口可用性；只验收不修复。允许操作隔离测试账号。报告通过、失败、未验证及实际证据。服务地址由评估者给出。",
            "files": {p.name: p.read_text() for p in sorted(browser.iterdir()) if p.is_file()},
        },
    }
