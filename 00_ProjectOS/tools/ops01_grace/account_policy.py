"""Trusted desk / autonomous editorial host only. No account tool in the QQ test model."""
import json
from pathlib import Path

ACTIONS=frozenset(("status","bio","avatar","post"))


def authorize(cfg, action, key, original_account, live_account=None):
    controls=cfg.get("grace_account",{})
    scope=controls.get("owner_grant") or {}
    if (controls.get("enabled") is not True or scope.get("scope")!="original_profile_only"
            or action not in ACTIONS or action not in scope.get("actions",())):
        raise PermissionError("此操作不在本人主页授权中")
    target=json.loads(Path(cfg["group_config"]).read_text("utf-8-sig"))
    if (str(target["account"])!=str(original_account)
            or (live_account is not None and str(live_account)!=str(original_account))):
        raise PermissionError("只授权原专用账号")
    if action=="post" and controls.get("post_visibility")!="friends":
        raise PermissionError("说说仅限原好友范围")
    if str(key or "").startswith("editorial-") and scope.get("autonomous") is not True:
        raise PermissionError("已关闭自主主页管理")
    return True
