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


# 交换两份终稿的展示位置，沿用匿名位置编号和同一组判据，第二次评阅不带第一次的评分。
def reversed_pair(sheet):
    answers = sheet["answers"]
    return dict(sheet, answers={"1": answers["2"], "2": answers["1"]})


# 默认仍只生成一份评分表。换位对照须为两组各一份，私有映射和模式一起纳入摘要。
def prepare(args):
    samples = [(group.strip(), str(Path(path).resolve())) for group, path in args.sample]
    if args.paired and (len(samples) != 2 or samples[0][0] == samples[1][0]):
        raise ValueError("换位评阅需要两个不同组各一份终稿")
    random.SystemRandom().shuffle(samples)
    key = {"samples": samples, "criteria": [item.strip() for item in args.criterion]}
    sheet = make_sheet(**key)
    files = {"private.json": key, "review.json": sheet}
    if args.paired:
        key["paired"] = True
        files["reverse.json"] = reversed_pair(sheet)
    key["digest"] = panel_digest(key)
    args.directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    for filename, data in files.items():
        (args.directory / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


# 拒绝重复 JSON 键，避免后一次填写静默覆盖先前的答案或判据。
def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("评分文件包含重复键")
    return result


# 只允许把评分空位填成布尔值。换位对照还须保留原定展示顺序，以免两遍实际看到同一排列。
def read_checks(path, sheet, paired):
    filled = json.loads(path.read_text(), object_pairs_hook=unique_keys)
    if (set(filled["checks"]) != set(sheet["checks"]) or dict(filled, checks=sheet["checks"]) != sheet
            or paired and list(filled["answers"]) != list(sheet["answers"])):
        raise ValueError("题目、答案或标签已变化")
    for label, checks in filled["checks"].items():
        if set(checks) != set(sheet["checks"][label]) or any(type(value) is not bool for value in checks.values()):
            raise ValueError("每项判据都必须填写 true 或 false")
    return filled["checks"]


# 按终稿身份对齐两遍判断。只有两遍都判同一组独得该项才记胜，反转或单次差异只提示复核。
def paired_report(sheet, samples, forward, reverse):
    groups = [group for group, _ in samples]
    characters = {group: len(answer) for group, answer in zip(groups, sheet["answers"].values())}
    criteria = {}
    for name in sheet["checks"]["1"]:
        first = (forward["1"][name], forward["2"][name])
        second = (reverse["2"][name], reverse["1"][name])
        winner = None
        if first == second:
            if first[0] == first[1]:
                status = "both_pass" if first[0] else "both_fail"
            else:
                status = "consistent"
                winner = groups[first.index(True)]
        elif first == second[::-1]:
            status = "order_flip"
        else:
            status = "inconsistent"
        criteria[name] = {"status": status, "winner": winner}
    return {"criteria": criteria, "characters": characters}


# 重验原始回执后按私有映射选评分方式。常规按组统计同版分差，换位的第二遍不计作新样本。
def score(args):
    key = json.loads((args.directory / "private.json").read_text(), object_pairs_hook=unique_keys)
    expected = key.pop("digest")
    if expected != panel_digest(key):
        raise ValueError("分组、判据或回执已变化")
    paired = key.pop("paired", False)
    sheet = make_sheet(**key)
    forward = read_checks(args.directory / "review.json", sheet, paired)
    if paired:
        reverse = read_checks(args.directory / "reverse.json", reversed_pair(sheet), True)
        print(json.dumps(paired_report(sheet, key["samples"], forward, reverse), ensure_ascii=False, indent=2))
        return
    groups = {}
    for label, (group, _) in zip(sheet["answers"], key["samples"]):
        groups.setdefault(group, []).append(forward[label])
    report = {}
    for group, rows in groups.items():
        scores = [sum(row.values()) for row in rows]
        report[group] = {"n": len(rows), "scores": scores,
                         "range": max(scores) - min(scores) if len(rows) > 1 else None,
                         "hits": {name: sum(row[name] for row in rows) for name in key["criteria"]}}
    print(json.dumps(report, ensure_ascii=False, indent=2))


# 准备时可选择生成两份换位表。汇总只读，按已记录的模式拒绝缺失或无效的评分。
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    create = commands.add_parser("prepare")
    create.add_argument("directory", type=Path)
    create.add_argument("--sample", action="append", nargs=2, metavar=("GROUP", "RECEIPT_DIR"), required=True)
    create.add_argument("--criterion", action="append", required=True)
    create.add_argument("--paired", action="store_true", help="两组各一份终稿，另生成交换展示顺序的 reverse.json")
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
