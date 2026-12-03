"""forw 让同类去辛辛那里押宝时一律拒绝，其他拍卖行指令照常转发"""
import asyncio
import types

from astrbot_plugin_bot_friend.main import BotFriendPlugin
from astrbot_plugin_bot_friend.tests.test_forw_delay import _Ev


def _plugin(**extra):
    cfg = {
        "forw_delay_min": 0, "forw_delay_max": 0, "xin_block_with_llm": False,
        "bot_friend_1": {"qq": "200", "names": "老辛", "wake_prefix": "_", "prompt": ""},
        "bot_friend_2": {"qq": "201", "names": "小饼", "wake_prefix": "-", "prompt": ""},
    }
    cfg.update(extra)
    from astrbot_plugin_bot_friend.tests.test_plugin_flow import _Context
    return BotFriendPlugin(_Context(), cfg)


def _texts(plugin, msg):
    async def go():
        return [r async for r in plugin.on_message(_Ev(msg, sender_id="300"))]
    out = asyncio.run(go())
    return ["".join(getattr(c, "text", "") for c in r.chain) for r in out]


def test_xin_commands_are_refused():
    p = _plugin()
    reasons = set(p.config.get("xin_block_reasons") or []) or None
    for msg in ["/forw老辛 slot 100", "/forw老辛 _bi 500", "/forw小饼 bi 500", "/forw老辛 slot1000"]:
        out = _texts(p, msg)
        assert len(out) == 1 and not out[0].startswith("_") and not out[0].startswith("-"), (msg, out)


def test_normal_forw_still_works():
    p = _plugin()
    assert _texts(p, "/forw老辛 你今天真好看") == ["_你今天真好看"]
    assert _texts(p, "/forw老辛 auction是什么意思") == ["_auction是什么意思"]
    assert _texts(p, "/forw老辛 biubiu") == ["_biubiu"]
    assert _texts(_plugin(xin_bid_refuse_pct=0), "/forw老辛 auc001 9999") == ["_auc001 9999"]
    assert _texts(p, "/forw老辛 hb 1000 5 我是小猪") == ["_hb 1000 5 我是小猪"]
    assert _texts(p, "/forw老辛 qiu 给点生活费") == ["_qiu 给点生活费"]


def test_switch_off():
    p = _plugin(xin_block_enabled=False)
    assert _texts(p, "/forw老辛 slot 100") == ["_slot 100"]


def test_outgoing_guard():
    p = _plugin()
    result = types.SimpleNamespace(chain=[types.SimpleNamespace(text="_slot 500")])
    ev = types.SimpleNamespace(get_result=lambda: result)
    assert p._block_outgoing_xin(ev) is True
    assert not result.chain[-1].text.startswith("_")


def test_bid_refuse_pct():
    always = _plugin(xin_bid_refuse_pct=100)
    out = _texts(always, "/forw老辛 auc001 9999")
    assert len(out) == 1 and not out[0].startswith("_")
    never = _plugin(xin_bid_refuse_pct=0)
    assert _texts(never, "/forw老辛 auc001 9999") == ["_auc001 9999"]
    assert _texts(never, "/forw老辛 auc 001 9999") == ["_auc 001 9999"]
    # 不是出价的拍卖行指令不受概率影响
    assert _texts(always, "/forw老辛 auc 我的旧鼠标") == ["_auc 我的旧鼠标"]
    assert _texts(always, "/forw老辛 slot 100")[0] != "_slot 100"
