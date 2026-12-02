from tradingagents.dataflows import router
from tradingagents.dataflows.config import run_config, vendor_usage


def test_the_router_records_only_the_vendor_that_answered(monkeypatch):
    monkeypatch.setitem(
        router.VENDOR_METHODS["get_stock_data"],
        "test-vendor",
        lambda *args, **kwargs: "ok",
    )

    with run_config({"tool_vendors": {"get_stock_data": "test-vendor"}}):
        assert router.route_to_vendor(
            "get_stock_data", "TEST", "2026-01-01", "2026-01-02"
        ) == "ok"
        assert vendor_usage()["get_stock_data"] == ["test-vendor"]

    assert vendor_usage() == {}
