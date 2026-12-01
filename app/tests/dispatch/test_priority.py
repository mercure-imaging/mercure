"""
test_priority.py
================
Dispatch order for routed tasks, based on the priority of the rules that triggered them.
"""
import os

import pytest
from common.types import Rule
from dispatch.dispatcher import dispatch
from tests.dispatch.test_dispatch_races import ready_outgoing_task


@pytest.mark.parametrize("rules, is_offpeak, expected", [
    (("urgent_rule",), False, ["task", "ref"]),
    (("normal_rule", "urgent_rule"), False, ["task", "ref"]),
    (("offpeak_rule", "normal_rule"), False, ["ref", "task"]),
    (("offpeak_rule",), False, ["ref"]),
    (("offpeak_rule",), True, ["ref", "task"]),
    (("deleted_rule",), False, ["ref", "task"]),
])
def test_dispatch_honors_highest_priority_of_triggered_rules(fs, mercure_config, mocked, rules, is_offpeak, expected):
    mercure_config({"rules": {name: Rule(rule="True", action="route", target="test_target", priority=name.split("_")[0])
                              for name in ("normal_rule", "urgent_rule", "offpeak_rule")}})
    os.utime(ready_outgoing_task("ref", rules=("normal_rule",)), (1, 1))
    ready_outgoing_task("task", rules=rules)
    mocked.patch("common.helper._is_offpeak", return_value=is_offpeak)
    execute = mocked.patch("dispatch.dispatcher.execute")

    dispatch()

    assert [call.args[0].name for call in execute.call_args_list] == expected
