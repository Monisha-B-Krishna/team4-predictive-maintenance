"""Policy rules. Owner: Christina (extend with your threshold choices)."""
from src.models.policy import decide_action

CFG = {"policy": {"risk_thresholds": {"high": 0.6, "medium": 0.3}, "inspect_now_if_rul_below": 15}}


def test_safety_rule_beats_low_probability():
    assert decide_action(0.05, 10, CFG) == ("High", "Inspect now")


def test_bands():
    assert decide_action(0.7, 80, CFG)[0] == "High"
    assert decide_action(0.4, 80, CFG) == ("Medium", "Schedule in window")
    assert decide_action(0.1, 80, CFG) == ("Low", "Monitor")
