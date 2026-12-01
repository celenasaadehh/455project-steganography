"""Run Member 5's tests and report every result as it happens (used by the Testing tab).

The website starts this file in a separate process, so the tests can never touch the
running website or its database. Each line printed on standard output is one JSON event:

    {"type": "plan", "tests": [{"file": ..., "cls": ..., "test": ...}, ...]}
    {"type": "test", "file": ..., "cls": ..., "test": ..., "status": "pass", "ms": 12.3, "detail": ""}
    {"type": "done", "total": 8, "pass": 8, "fail": 0, ..., "seconds": 0.1}   (here for one test file)

Status is one of: pass, fail, error, skip, expected failure, unexpected success.
If a test file cannot be loaded, or a class or file set-up fails, every test it holds is
reported with that error, so nothing is left waiting.

Run from the "Member 5" folder:
    python live_runner.py                      # every test file
    python live_runner.py test_birthday_attack # one test file
The files run in alphabetical order, or in the order given by the STEGO_TEST_ORDER environment
variable (comma-separated file names, set by the website so the Testing tab's levels run in turn).
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TESTS = HERE / "tests"

OUT = sys.stdout          # replaced in main(), see there

LOADER_PROBLEMS = {"_FailedTest": "could_not_load_this_file", "ModuleSkipped": "this_file_was_skipped"}


def emit(**event) -> None:
    OUT.write(json.dumps(event) + "\n")
    OUT.flush()


def describe(test) -> dict:
    """File, class and test name of a test such as 'test_image_algorithm.RoundTripTests.test_empty_message'."""
    if type(test).__module__ == "unittest.loader":            # a test file that could not be loaded or was skipped
        return {"file": test._testMethodName, "cls": "", "test": LOADER_PROBLEMS.get(type(test).__name__, "load")}
    parts = test.id().split(".")
    if len(parts) >= 3:
        return {"file": parts[-3], "cls": parts[-2], "test": parts[-1]}
    return {"file": "set-up", "cls": "", "test": str(test)}


def setup_target(test) -> tuple[str, str, str]:
    """For a set-up error ('setUpClass (test_x.Class)', 'setUpModule (test_x)'): what failed, file, class."""
    text = str(test)
    found = re.match(r"(\w+) \((?:tests\.)?(test_\w+)(?:\.(\w+))?\)", text)
    if not found:
        return text.split(" ")[0], "set-up", ""
    return found.group(1), found.group(2), found.group(3) or ""


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def in_order(suite: unittest.TestSuite, order: list[str]) -> unittest.TestSuite:
    """The same tests, with the test files in the given order (files not named keep their place at the end)."""
    def rank(item) -> int:
        first = next(flatten([item]), None)
        file = describe(first)["file"] if first is not None else ""
        return order.index(file) if file in order else len(order)
    return unittest.TestSuite(sorted(suite, key=rank))


class LiveResult(unittest.TestResult):
    def __init__(self, plan: list[dict]):
        super().__init__()
        self.plan = plan
        self.counts = {"pass": 0, "fail": 0, "error": 0, "skip": 0, "expected failure": 0, "unexpected success": 0}
        self.started = {}
        self.reported = set()

    def startTest(self, test):
        super().startTest(test)
        self.started[test.id()] = time.perf_counter()

    def send_named(self, name: dict, status: str, detail: str = "", ms: float = 0) -> None:
        key = (name["file"], name["cls"], name["test"])
        if key in self.reported:          # a test with several failing sub-tests is reported once
            return
        self.reported.add(key)
        self.counts[status] += 1
        emit(type="test", status=status, detail=detail[-2000:], ms=ms, **name)

    def send(self, test, status: str, detail: str = "") -> None:
        if isinstance(test, unittest.suite._ErrorHolder):     # setUpClass, setUpModule or tearDownClass failed
            self.setup_problem(test, status, detail)
            return
        start = self.started.get(test.id())
        self.send_named(describe(test), status, detail, round((time.perf_counter() - start) * 1000, 1) if start else 0)

    def setup_problem(self, test, status: str, detail: str) -> None:
        what, file, cls = setup_target(test)
        detail = f"{what} failed, so these tests could not run:\n{detail}"
        waiting = [name for name in self.plan if name["file"] == file and (not cls or name["cls"] == cls)
                   and (name["file"], name["cls"], name["test"]) not in self.reported]
        for name in waiting:
            self.send_named(name, status, detail)
        if not waiting:                   # e.g. tearDownClass after every test of the class had run
            self.send_named({"file": file, "cls": cls, "test": what}, status, detail)

    def addSuccess(self, test):
        super().addSuccess(test)
        self.send(test, "pass")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.send(test, "fail", self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err)
        self.send(test, "error", self._exc_info_to_string(err, test))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.send(test, "skip", reason)

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self.send(test, "expected failure", self._exc_info_to_string(err, test))

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self.send(test, "unexpected success")

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            failed = issubclass(err[0], test.failureException)
            self.send(test, "fail" if failed else "error", f"{subtest}\n{self._exc_info_to_string(err, test)}")


def main(argv: list[str]) -> int:
    global OUT
    # The events get their own copy of standard output. Everything else that writes to standard
    # output (the tests, programs they start, C libraries) goes to standard error instead, so it
    # can never be mixed into the events.
    OUT = os.fdopen(os.dup(1), "w", buffering=1, encoding="utf-8")
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    pattern = f"{argv[0]}.py" if argv else "test*.py"
    suite = unittest.defaultTestLoader.discover(str(TESTS), pattern=pattern, top_level_dir=str(TESTS))
    order = [name for name in os.environ.get("STEGO_TEST_ORDER", "").split(",") if name]
    if order:
        suite = in_order(suite, order)
    plan = [describe(test) for test in flatten(suite)]
    emit(type="plan", tests=plan)
    result = LiveResult(plan)
    start = time.perf_counter()
    suite.run(result)
    emit(type="done", total=len(plan), seconds=round(time.perf_counter() - start, 1), **result.counts)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
