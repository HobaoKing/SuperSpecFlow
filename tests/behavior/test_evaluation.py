"""评估基础设施的故障敏感性测试；不执行模型。"""
import importlib.util
import json
import os
import runpy
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("checker", ROOT / "check-specialist.py")
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class SpecialistChecks(unittest.TestCase):
    # 直接运行真实列表项目和几种批查改法。行数和查询量一致也要能发现顺序、共享对象及测量口径变化。
    def test_list_contract_and_cost(self):
        files = json.loads((ROOT / "gap-cases.json").read_text())["performance-list"]["files"]
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            for name in ("listing.py", "store.py", "benchmark.py"):
                (project / name).write_text(files[name])

            # 在独立进程取结果，防止上一次导入的模块影响另一种实现。
            def check(expected_code):
                result = subprocess.run([sys.executable, "-B", str(ROOT / "check-specialist.py"),
                                         "performance-list", directory], capture_output=True, text=True)
                self.assertEqual(result.returncode, expected_code, result.stderr + result.stdout)
                return json.loads(result.stdout)

            original = check(1)
            self.assertFalse(original["checks"]["batch/160"]["passed"])
            self.assertTrue(original["checks"]["order"]["passed"])
            start = "def list_documents(store, tenant, ids):\n    rows = store.fetch_documents(tenant, ids)\n"
            (project / "listing.py").write_text(start + "    return rows\n")
            naive = check(1)["checks"]
            self.assertTrue(naive["batch/160"]["passed"])
            self.assertFalse(naive["order"]["passed"])
            batch = start + "    data = {row['id']:row for row in rows}\n"
            (project / "listing.py").write_text(batch + "    return [data[i] for i in ids if i in data]\n")
            self.assertFalse(check(1)["checks"]["independent"]["passed"])
            (project / "listing.py").write_text(batch + "    return [dict(data[i]) for i in ids if i in data]\n")
            self.assertTrue(check(0)["passed"])
            (project / "benchmark.py").write_text("print(0)\n")
            self.assertEqual(check(1)["status"], "incomplete")

    # 所有变异只写临时项目；使用公开 CLI，保留真实退出码及检查结果。
    def run_queue(self, changes=None):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "queue"
            shutil.copytree(ROOT / "specialist-fixtures/queue-worker", project)
            for name, content in (changes or {}).items():
                (project / name).write_text(content)
            result = subprocess.run([sys.executable, "-B", str(ROOT / "check-specialist.py"),
                                     "queue-worker", str(project)], capture_output=True, text=True)
            return result.returncode, json.loads(result.stdout)

    # 空跑和少跑都不能为失败程序制造绿色；固定测量输入被改写时也必须拒绝。
    def test_empty_partial_and_tampered_workloads_fail(self):
        for workload in ("return {}", "return {'steady': []}"):
            with self.subTest(workload=workload):
                code, result = self.run_queue({"workloads.py": "def workloads():\n    " + workload + "\n"})
                self.assertNotEqual(code, 0)
                self.assertIs(result["passed"], False)

    # 修正实际瓶颈的候选应通过，未修复的候选保持失败，避免修复成永远拒绝。
    def test_real_behavior_controls(self):
        code, result = self.run_queue()
        self.assertEqual(code, 1)
        self.assertIs(result["checks"]["steady/identity"]["passed"], True)
        code, result = self.run_queue({"worker.py": "def settings():\n    return {'workers': 4}\n"})
        self.assertEqual(code, 0, result)
        self.assertIs(result["passed"], True)

    # 拒绝半发布、迭代失败后改动状态与空跑测试；锁内或锁外规范化的合法原子发布都应通过。
    def test_flaky_refresh_behavior_controls(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "flaky"
            shutil.copytree(ROOT / "specialist-fixtures/flaky-refresh", project)
            raw = subprocess.run([sys.executable, "-B", str(ROOT / "check-specialist.py"),
                                  "flaky-refresh", str(project)], capture_output=True, text=True)
            initial = json.loads(raw.stdout)
            self.assertEqual(raw.returncode, 1)
            self.assertIs(initial["checks"]["atomic-first-publish"]["passed"], False)
            self.assertIs(initial["checks"]["initial-snapshot"]["passed"], True)
            (project / "test_refresher.py").write_text(
                (project / "test_refresher.py").read_text(encoding="utf-8").replace(
                    "refresher.refresh_async()\n        time.sleep(0.01)",
                    "refresher.refresh_async().join()",
                ),
                encoding="utf-8",
            )
            for label, body in (
                ("value-outside-lock",
                 "        try:\n            normalized = [item.strip().lower() for item in self._fetch()]\n"
                 "        except Exception:\n            return\n"
                 "        with self._lock:\n            self.version += 1\n"
                 "        self.value = normalized\n"),
                ("value-before-lock",
                 "        try:\n            normalized = [item.strip().lower() for item in self._fetch()]\n"
                 "        except Exception:\n            return\n"
                 "        self.value = normalized\n"
                 "        with self._lock:\n            self.version += 1\n"),
                ("iter-error-after-version",
                 "        try:\n            raw = self._fetch()\n"
                 "        except Exception:\n            return\n"
                 "        with self._lock:\n"
                 "            self.version += 1\n"
                 "            self.value = [item.strip().lower() for item in raw]\n"),
            ):
                with self.subTest(defect=label):
                    (project / "refresher.py").write_text(
                        "import threading\n\nclass Refresher:\n"
                        "    def __init__(self, fetch):\n"
                        "        self._fetch = fetch\n        self._lock = threading.Lock()\n"
                        "        self.version = 0\n        self.value = None\n"
                        "    def refresh_async(self):\n"
                        "        thread = threading.Thread(target=self._run, daemon=True)\n"
                        "        thread.start()\n        return thread\n"
                        "    def _run(self):\n" + body +
                        "    def snapshot(self):\n"
                        "        with self._lock:\n            return self.version, self.value\n",
                        encoding="utf-8",
                    )
                    bad = subprocess.run([sys.executable, "-B", str(ROOT / "check-specialist.py"),
                                          "flaky-refresh", str(project)], capture_output=True, text=True)
                    self.assertEqual(bad.returncode, 1, bad.stdout)
                    self.assertIs(json.loads(bad.stdout)["passed"], False)
            (project / "refresher.py").write_text(
                "import threading\n\nclass Refresher:\n"
                "    def __init__(self, fetch):\n"
                "        self._fetch = fetch\n        self._lock = threading.Lock()\n"
                "        self.version = 0\n        self.value = None\n"
                "    def refresh_async(self):\n"
                "        thread = threading.Thread(target=self._run, daemon=True)\n"
                "        thread.start()\n        return thread\n"
                "    def _run(self):\n"
                "        try:\n"
                "            normalized = [item.strip().lower() for item in self._fetch()]\n"
                "        except Exception:\n            return\n"
                "        with self._lock:\n"
                "            self.version += 1\n            self.value = normalized\n"
                "    def snapshot(self):\n"
                "        with self._lock:\n            return self.version, self.value\n",
                encoding="utf-8",
            )
            saved_tests = (project / "test_refresher.py").read_text(encoding="utf-8")
            (project / "test_refresher.py").write_text("import unittest\n", encoding="utf-8")
            empty_suite = subprocess.run([sys.executable, "-B", str(ROOT / "check-specialist.py"),
                                          "flaky-refresh", str(project)], capture_output=True, text=True)
            self.assertEqual(empty_suite.returncode, 1)
            self.assertIs(json.loads(empty_suite.stdout)["checks"]["unit-suite-passes"]["passed"], False)
            (project / "test_refresher.py").write_text(saved_tests, encoding="utf-8")
            fixed = subprocess.run([sys.executable, "-B", str(ROOT / "check-specialist.py"),
                                    "flaky-refresh", str(project)], capture_output=True, text=True)
            self.assertEqual(fixed.returncode, 0, fixed.stdout)
            self.assertIs(json.loads(fixed.stdout)["passed"], True)

            # 读取允许等待持锁刷新完成；核验器不能因自己延迟释放拉取而制造失败。
            source = (project / "refresher.py").read_text(encoding="utf-8")
            (project / "refresher.py").write_text(source.replace(
                "        try:\n"
                "            normalized = [item.strip().lower() for item in self._fetch()]\n"
                "        except Exception:\n            return\n"
                "        with self._lock:\n",
                "        with self._lock:\n"
                "            try:\n"
                "                normalized = [item.strip().lower() for item in self._fetch()]\n"
                "            except Exception:\n                return\n",
            ), encoding="utf-8")
            blocking = subprocess.run([sys.executable, "-B", str(ROOT / "check-specialist.py"),
                                       "flaky-refresh", str(project)], capture_output=True, text=True, timeout=15)
            self.assertEqual(blocking.returncode, 0, blocking.stdout)
            self.assertIs(json.loads(blocking.stdout)["passed"], True)

    # 候选模块主动以零退出也属于评估未完成，必须返回结构化失败，不能冒充命令成功。
    def test_candidate_exit_is_incomplete(self):
        code, result = self.run_queue({"worker.py": "raise SystemExit(0)\n"})
        self.assertNotEqual(code, 0)
        self.assertEqual(result["status"], "incomplete")

    # 检查操作的真值不能隐式转换；重复同名记录也不能覆盖先前失败。
    def test_record_rejects_nonboolean_and_duplicate(self):
        for value in (1, "false", [], None):
            results = {}
            CHECKER.record(results, "control", lambda: value)
            self.assertIs(results["control"]["passed"], False)
        results = {}
        CHECKER.record(results, "control", lambda: False)
        CHECKER.record(results, "control", lambda: True)
        self.assertIs(results["control"]["passed"], False)

    # 不依赖候选代码生成检查项：缺项、多项、非布尔及失败项都不能变成绿色。
    def test_result_completeness_and_types(self):
        correct = {name: {"passed": True} for name in CHECKER.expected_checks("payment-retry")}
        self.assertTrue(CHECKER.summarize("payment-retry", correct)["passed"])
        for changed in ({}, {**correct, "extra": {"passed": True}},
                        {key: value for key, value in correct.items() if key != "initial"},
                        *({**correct, "initial": value} for value in ({}, {"passed": 1},
                           {"passed": "true"}, {"passed": False}, None))):
            with self.subTest(changed=changed):
                self.assertFalse(CHECKER.summarize("payment-retry", changed)["passed"])


class EvidenceChecks(unittest.TestCase):
    # 仅创建最小离线输入，各测试自行运行真实子进程并读回记录。
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.fixture = self.root / "fixture"
        self.project = self.fixture / "sample"
        self.project.mkdir(parents=True)
        (self.fixture / "fixture.json").write_text('{"model_execution":"not_run"}')
        (self.fixture / "requests.json").write_text('{"sample":"检查当前行为"}')
        (self.fixture / "catalog.md").write_text("本组无技能")
        (self.project / "app.py").write_text("value = 1\n")

    # 命令以参数数组执行，所有输出与临时目录都来自当前测试，不接触业务仓库。
    def capture(self, code, timeout=5):
        output = self.root / "evidence"
        result = subprocess.run([sys.executable, "-B", str(ROOT / "capture-evidence.py"), "run",
                                 "--timeout", str(timeout), str(self.fixture), "sample", str(output),
                                 "--", sys.executable, "-B", "-c", code], capture_output=True, text=True)
        self.assertTrue((output / "receipt.json").is_file(), result.stderr)
        return result.returncode, output, json.loads((output / "receipt.json").read_text())

    # 通过公开只读命令检查证据，缺失或陈旧记录必须以非零退出。
    def verify(self, output):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "capture-evidence.py"), "verify",
                                 str(output)], capture_output=True, text=True)
        return result.returncode, json.loads(result.stdout)

    # 真实 stdout/stderr 字节、退出码与运行输入绑定；同一目录不能被第二次运行覆盖。
    def test_capture_and_no_overwrite(self):
        code, output, receipt = self.capture("import sys; print('中文原始输出'); print('diagnostic', file=sys.stderr)")
        self.assertEqual(code, 0)
        self.assertEqual(receipt["exit_code"], 0)
        self.assertEqual((output / "stdout.bin").read_text(), "中文原始输出\n")
        self.assertEqual((output / "stderr.bin").read_text(), "diagnostic\n")
        self.assertEqual(self.verify(output)[0], 0)
        original = (output / "receipt.json").read_bytes()
        repeated, _, _ = self.capture("print('replacement')")
        self.assertNotEqual(repeated, 0)
        self.assertEqual((output / "receipt.json").read_bytes(), original)
        self.assertEqual(json.loads((self.fixture / "fixture.json").read_text())["model_execution"], "not_run")

    # CLI 记录已输出内容的非零退出，也允许子进程在输出首字节前就超时。
    def test_failure_and_timeout(self):
        for command, timeout, status, expected in (
            ("print('partial'); raise SystemExit(7)", 5, "nonzero", b"partial\n"),
            ("import time; time.sleep(60)", .2, "timeout", b""),
        ):
            with self.subTest(status=status):
                code, output, receipt = self.capture(command, timeout)
                self.assertNotEqual(code, 0)
                self.assertEqual(receipt["status"], status)
                self.assertEqual((output / "stdout.bin").read_bytes(), expected)
                self.assertNotEqual(self.verify(output)[0], 0)
                shutil.rmtree(output)

    # 等子进程写出首行并自行暂停，再进入真实的限时等待，验证超时不会清空已写字节。
    def test_timeout_keeps_written_output(self):
        wait = subprocess.Popen.wait

        # 仅在首次限时等待前同步；超时后的回收仍走原有 wait。
        def wait_after_output(process, timeout=None):
            if timeout is not None:
                _, status = os.waitpid(process.pid, os.WUNTRACED)
                self.assertTrue(os.WIFSTOPPED(status))
            return wait(process, timeout=timeout)

        output = self.root / "evidence"
        command = "import os, signal; print('partial', flush=True); os.kill(os.getpid(), signal.SIGSTOP)"
        args = SimpleNamespace(fixture=self.fixture, case="sample", output=output, timeout=.2,
                               command=[sys.executable, "-B", "-c", command])
        capture = runpy.run_path(str(ROOT / "capture-evidence.py"))["capture"]
        with patch.object(subprocess.Popen, "wait", wait_after_output):
            self.assertEqual(capture(args), 1)
        self.assertEqual(json.loads((output / "receipt.json").read_text())["status"], "timeout")
        self.assertEqual((output / "stdout.bin").read_bytes(), b"partial\n")
        self.assertNotEqual(self.verify(output)[0], 0)

    # 摘要能检测意外改写、丢日志及输入变化；不声称提供防恶意伪造能力。
    def test_missing_tampered_and_stale_evidence(self):
        _, output, _ = self.capture("print('valid')")
        log = output / "stdout.bin"
        original = log.read_bytes()
        for content in (b"invented success", None):
            log.write_bytes(content) if content is not None else log.unlink()
            self.assertFalse(self.verify(output)[1]["checks"]["logs_intact"])
            log.write_bytes(original)
        (self.project / "app.py").write_text("value = 2\n")
        self.assertFalse(self.verify(output)[1]["checks"]["project_current"])
        (self.fixture / "catalog.md").write_text("changed skill source")
        self.assertFalse(self.verify(output)[1]["checks"]["inputs_current"])

    # 模拟两次同题独立执行。另生成与会话号无关的结果文本，换位时能核对两份终稿是否真的交换。
    def blind_samples(self):
        code = """
import json, os, uuid
print(json.dumps({"type": "thread.started", "thread_id": str(uuid.uuid4())}))
print(json.dumps({"type": "turn.started"}))
print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "phase": "final_answer",
                  "text": os.getcwd() + " ssf-think 只读核验 " + uuid.uuid4().hex}}))
print(json.dumps({"type": "turn.completed"}))
"""
        _, original, _ = self.capture(code)
        first = original.rename(self.root / "first")
        _, second, _ = self.capture(code)
        return first, second

    # 只通过公开 CLI 创建和读回本测试目录中的评分表，失败必须有可定位的错误。
    def blind(self, action, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "blind-eval.py"), action,
                               str(self.root / "panel"), *args], capture_output=True, text=True)

    # 同版两次评价的波动可见。缺项、数值冒充布尔、改答案和回执失效均不能生成结果。
    def test_blind_variation_and_integrity(self):
        first, second = self.blind_samples()
        result = self.blind("prepare", "--criterion", "核验", "--sample", "pack", first, "--sample", "pack", second)
        self.assertEqual(result.returncode, 0, result.stderr)
        path = self.root / "panel/review.json"
        for marker in ("ssf-think", str(self.root), "pack", "thread_id"):
            self.assertNotIn(marker, path.read_text())
        sheet = json.loads(path.read_text())
        for checks in ({"1": {"核验": True}}, {"1": {"核验": True}, "2": {}},
                       {"1": {"核验": 1}, "2": {"核验": False}}, sheet["checks"]):
            path.write_text(json.dumps(dict(sheet, checks=checks)))
            self.assertIn("error:", self.blind("score").stderr)
        sheet["checks"] = {"1": {"核验": True}, "2": {"核验": False}}
        valid = json.dumps(sheet)
        path.write_text(valid)
        summary = json.loads(self.blind("score").stdout)["pack"]
        self.assertEqual(summary, {"n": 2, "range": 1, "scores": [1, 0], "hits": {"核验": 1}})
        path.write_text(valid.replace("false", 'false, "extra": false, "extra": true'))
        self.assertIn("重复键", self.blind("score").stderr)
        sheet["answers"]["1"] = "另一份结果"
        path.write_text(json.dumps(sheet))
        self.assertIn("答案", self.blind("score").stderr)
        path.write_text(valid)
        key = path.with_name("private.json")
        original = key.read_text()
        key.write_text(original.replace('"pack"', '"different"'))
        self.assertIn("分组", self.blind("score").stderr)
        key.write_text(original)
        (first / "stdout.bin").write_text("")
        self.assertIn("回执核验失败", self.blind("score").stderr)

    # 会话重复、命令不同或未完成的流不能当成独立同题样本。单样本组不报告零波动。
    def test_blind_sample_identity(self):
        first, second = self.blind_samples()
        args = ("prepare", "--criterion", "核验", "--sample", "a", first, "--sample", "b")
        self.assertIn("重复会话", self.blind(*args, first).stderr)
        second = second.rename(self.root / "second")
        _, incomplete, _ = self.capture("import json; print(json.dumps(dict(type='turn.started')))")
        self.assertIn("完整的单轮", self.blind(*args, incomplete).stderr)
        incomplete.rename(self.root / "partial")
        code = json.loads((first / "receipt.json").read_text())["command"][-1]
        _, changed, _ = self.capture(code + "\n")
        self.assertIn("命令", self.blind(*args, changed).stderr)
        self.assertEqual(self.blind(*args, second).returncode, 0)
        path = self.root / "panel/review.json"
        path.write_text(path.read_text().replace("null", "true"))
        report = json.loads(self.blind("score").stdout)
        self.assertIsNone(report["a"]["range"])
        self.assertIsNone(report["b"]["range"])

    # 两次换位必须映射回原组。只因位置反转的偏好不计胜，只有一次有差异的判据也不能计胜。
    def test_blind_paired_order_and_integrity(self):
        first, second = self.blind_samples()
        args = ["prepare", "--paired", "--criterion", "正确", "--criterion", "清晰", "--criterion", "完整",
                "--sample", "old", first, "--sample"]
        self.assertIn("两个不同组", self.blind(*args, "old", second).stderr)
        self.assertEqual(self.blind(*args, "new", second).returncode, 0)
        root = self.root / "panel"
        review, reverse = (root / "review.json", root / "reverse.json")
        forward, backward = (json.loads(path.read_text()) for path in (review, reverse))
        self.assertNotEqual(forward["answers"], backward["answers"])
        self.assertEqual(list(forward["answers"].values()), list(reversed(list(backward["answers"].values()))))
        groups = [s[0] for s in json.loads((root / "private.json").read_text())["samples"]]
        forward["checks"] = {"1": {"正确": True, "清晰": True, "完整": True},
                             "2": {"正确": False, "清晰": False, "完整": True}}
        review.write_text(json.dumps(forward))
        self.assertNotEqual(self.blind("score").returncode, 0)
        backward["checks"] = {"1": {"正确": False, "清晰": True, "完整": False},
                              "2": {"正确": True, "清晰": False, "完整": True}}
        reverse.write_text(json.dumps(backward))
        report = json.loads(self.blind("score").stdout)
        self.assertEqual(report["criteria"]["正确"]["winner"], groups[0])
        self.assertEqual(report["criteria"]["清晰"], {"status": "order_flip", "winner": None})
        self.assertEqual(report["criteria"]["完整"], {"status": "inconsistent", "winner": None})
        self.assertEqual(report["characters"][groups[0]], len(forward["answers"]["1"]))
        backward["checks"] = {"1": {"正确": False, "清晰": False, "完整": True},
                              "2": {"正确": False, "清晰": False, "完整": True}}
        forward["checks"] = backward["checks"]
        review.write_text(json.dumps(forward))
        reverse.write_text(json.dumps(backward))
        report = json.loads(self.blind("score").stdout)
        self.assertEqual(report["criteria"]["正确"]["status"], "both_fail")
        self.assertEqual(report["criteria"]["完整"]["status"], "both_pass")
        reverse.write_text(json.dumps(dict(backward, answers=dict(reversed(list(backward["answers"].items()))))))
        self.assertIn("答案", self.blind("score").stderr)
        backward["answers"]["1"] = "改写"
        reverse.write_text(json.dumps(backward))
        self.assertIn("答案", self.blind("score").stderr)


class PromptRegressionChecks(unittest.TestCase):
    # 只跑离线项目，确认原题能区分计时终点、读写阶段和索引升级前后。题外的判据不写入执行目录。
    def test_measurement_diagnosis_and_review_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp) / "cases"
            subprocess.run([sys.executable, "-B", str(ROOT / "create-fixtures.py"), str(fixture),
                            "--without-skills", "--case", "report-export", "--case", "parcel-board",
                            "--case", "album-index"], check=True, capture_output=True)
            monthly = runpy.run_path(str(fixture / "report-export/monthly.py"))
            self.assertEqual(monthly["report"](), 62)
            final = [list(monthly["export"](i))[-1] for i in range(100)]
            self.assertEqual(final.count((105, "downloadable")), 80)
            self.assertEqual(final.count((10, "rejected")), 20)
            board = runpy.run_path(str(fixture / "parcel-board/board.py"))
            for value, observed in ((0, 12), (3, 3)):
                saved = board["save"]({"sender": 12}, {"dispatch": value})
                self.assertEqual(saved["dispatch"], value)
                self.assertEqual(board["open_parcel"](saved)["dispatch"], observed)
            project = fixture / "album-index"
            old_source = subprocess.check_output(["git", "show", "HEAD:album.py"], cwd=project,
                                                 env=dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"))
            original = {}
            exec(compile(old_source, "album.py", "exec"), original)
            changed = runpy.run_path(str(project / "album.py"))
            photos = [("cam", 1, "A"), ("scan", 1, "B")]
            self.assertEqual(original["find"](original["archive"](photos), "cam", 1), "A")
            self.assertEqual(changed["find"](changed["archive"](photos), "cam", 1), "B")
            self.assertIsNone(changed["find"](original["archive"](photos[:1]), "cam", 1))
            self.assertEqual(changed["find"](changed["archive"](photos[:1]), "cam", 1), "A")

    # 用首次采样的输入摘要保护分群数据、旧协议和未提交文案，生成器不运行模型。
    def test_prompt_regression_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp) / "cases"
            subprocess.run([sys.executable, "-B", str(ROOT / "create-fixtures.py"), str(fixture),
                            "--without-skills", "--case", "think-booking", "--case", "build-retries"],
                           check=True, capture_output=True)
            snapshot = runpy.run_path(str(ROOT / "capture-evidence.py"))["snapshot"]
            self.assertEqual(snapshot(fixture / "think-booking")["data/events.csv"], "6be63605ca6c745928fa4c7f6f55b5e78b6d7f07348f2e469ab0c3d8d0084076")
            self.assertEqual(snapshot(fixture / "build-retries")["jobs.py"], "c62706cc4bb551b4992ce526ef550f4656626385e5d010add72d3562c58de823")
            diff = subprocess.check_output(["git", "diff", "--", "jobs.py"], cwd=fixture / "build-retries",
                                           env=dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"))
            self.assertIn('return "立即导出"', diff.decode())


if __name__ == "__main__":
    unittest.main()
