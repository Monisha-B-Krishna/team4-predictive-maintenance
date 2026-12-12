"""Turn a risk score into an action. Owner: Monisha. Thresholds: Christina recommends."""


def decide_action(risk_prob: float, pred_rul: float, cfg: dict) -> tuple[str, str]:
    """Return (risk_band, action). The safety rule always wins over the probability."""
    pol = cfg["policy"]
    if pred_rul < pol["inspect_now_if_rul_below"]:
        return "High", "Inspect now"
    if risk_prob >= pol["risk_thresholds"]["high"]:
        return "High", "Inspect now"
    if risk_prob >= pol["risk_thresholds"]["medium"]:
        return "Medium", "Schedule in window"
    return "Low", "Monitor"
