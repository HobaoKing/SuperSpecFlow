#!/usr/bin/env python3
"""用已有的单轮 Codex JSONL 回执生成盲评表，按组汇总人工判断。全程离线。"""
import argparse
import hashlib
import json
from pathlib import Path
import random
import re
import subprocess
import sys


# 读回完整、未过期的命令证据。只接受一个成功结束的会话和唯一终稿，过滤已知的路径和技能标识。
def read_sample(directory):
    path = Path(directory)
    result = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("capture-evidence.py")),
                             "verify", str(path)], capture_output=True)
    if result.returncode:
        raise ValueError(f"回执核验失败 {path}")
    receipt = json.loads((path / "receipt.json").read_text())
    events = [json.loads(line) for line in (path / "stdout.bin").read_text().splitlines()]
    flow = [event["type"] for event in events if event["type"].startswith(("thread.", "turn.", "error"))]
    if (flow != ["thread.started", "turn.started", "turn.completed"]
            or events[0]["type"] != "thread.started" or events[-1]["type"] != "turn.completed"):
        raise ValueError("需要完整的单轮会话")
    thread = events[0]["thread_id"]
    answers = [e["item"]["text"] for e in events if e["type"] == "item.completed"
               and e["item"]["type"] == "agent_message" and e["item"].get("phase") == "final_answer"]
    if not isinstance(thread, str) or not thread.strip() or len(answers) != 1 or not answers[0].strip():
        raise ValueError("会话标识或唯一终稿缺失")
    answer = answers[0].replace(receipt["fixture"], "<项目>")
    answer = re.sub(r"(?i)\b(?:superspecflow|ssf-[a-z-]+)\b", "<技能>", answer)
    return receipt, thread, answer


# 同题需相同请求、命令及初始文件。同组还须匹配输入包。私有映射按随机顺序保留，表中只放终稿和评分位。
def make_sheet(samples, criteria):
    if len(samples) < 2 or not criteria or not all(criteria) or len(set(criteria)) != len(criteria):
        raise ValueError("需要至少两份回执以及非空且唯一的判据")
    threads, groups, answers = set(), {}, {}
    baseline = None
    for number, (group, directory) in enumerate(samples, 1):
        receipt, thread, answer = read_sample(directory)
        if not group.strip() or thread in threads:
            raise ValueError("组名为空或重复会话")
        threads.add(thread)
        inputs = receipt["inputs"]
        task = (receipt["case"], inputs["request"], receipt["command"], receipt["before"])
        if baseline is not None and baseline != task:
            raise ValueError("任务、命令或初始文件不同")
        baseline = task
        # 安装标记保存隔离目录的绝对路径，跨目录仅比较实际技能文件。
        installed = {skill: {name: value for name, value in files.items() if name != ".superspecflow-installed"}
                     for skill, files in inputs.get("codex_skills", {}).items()}
        pack = (inputs["fixture.json"], inputs["skills"], inputs.get("frozen_pack"), installed)
        if groups.setdefault(group, pack) != pack:
            raise ValueError("同组存在不同版本")
        answers[str(number)] = answer
    return {"request": baseline[1], "answers": answers,
            "checks": {label: dict.fromkeys(criteria) for label in answers}}


# 将分组、顺序、判据和原始回执一起取摘要，以便发现评分前的意外改写。摘要不提供防伪保证。
def panel_digest(key):
    digest = hashlib.sha256(json.dumps(key, sort_keys=True).encode())
    for _, path in key["samples"]:
        digest.update(hashlib.sha256((Path(path) / "receipt.json").read_bytes()).digest())
    return digest.hexdigest()


# 私有文件仅供本地汇总。随机打乱组别并在新目录写入映射和独立的匿名评分表。
def prepare(args):
    samples = [(group.strip(), str(Path(path).resolve())) for group, path in args.sample]
    random.SystemRandom().shuffle(samples)
    key = {"samples": samples, "criteria": [item.strip() for item in args.criterion]}
    sheet = make_sheet(**key)
    key["digest"] = panel_digest(key)
    args.directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    for filename, data in (("private.json", key), ("review.json", sheet)):
        (args.directory / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


# 拒绝重复 JSON 键，避免后一次填写静默覆盖先前的答案或判据。
def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("评分文件包含重复键")
    return result


# 仅允许把每个空位改成布尔值。按组报告逐项命中和同版本分差，单次运行不估算波动。
def score(args):
    key = json.loads((args.directory / "private.json").read_text(), object_pairs_hook=unique_keys)
    expected = key.pop("digest")
    if expected != panel_digest(key):
        raise ValueError("分组、判据或回执已变化")
    sheet = make_sheet(**key)
    filled = json.loads((args.directory / "review.json").read_text(), object_pairs_hook=unique_keys)
    if set(filled["checks"]) != set(sheet["checks"]) or dict(filled, checks=sheet["checks"]) != sheet:
        raise ValueError("题目、答案或标签已变化")
    groups = {}
    for label, (group, _) in zip(sheet["answers"], key["samples"]):
        checks = filled["checks"][label]
        if set(checks) != set(key["criteria"]) or any(type(value) is not bool for value in checks.values()):
            raise ValueError("每项判据都必须填写 true 或 false")
        groups.setdefault(group, []).append(checks)
    report = {}
    for group, rows in groups.items():
        scores = [sum(row.values()) for row in rows]
        report[group] = {"n": len(rows), "scores": scores,
                         "range": max(scores) - min(scores) if len(rows) > 1 else None,
                         "hits": {name: sum(row[name] for row in rows) for name in key["criteria"]}}
    print(json.dumps(report, ensure_ascii=False, indent=2))


# 准备时只新建目录，汇总时只读并重验。无效或缺失的输入以非零状态退出。
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    create = commands.add_parser("prepare")
    create.add_argument("directory", type=Path)
    create.add_argument("--sample", action="append", nargs=2, metavar=("GROUP", "RECEIPT_DIR"), required=True)
    create.add_argument("--criterion", action="append", required=True)
    commands.add_parser("score").add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "prepare":
            prepare(args)
        else:
            score(args)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
