from . import test_ask_ai_flows
try:
    import odoo  # noqa: F401
except ImportError:
    pass
else:
    from . import test_ask_ai_security
    from . import test_asset_security
    from . import test_asset_stock_flow
    from . import test_ticket_flow
