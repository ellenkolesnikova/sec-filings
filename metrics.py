"""Financial metrics calculated from SEC filings data."""


def net_margin(net_income, revenue):
    """Return net income as a fraction of revenue."""
    return round(net_income / revenue, 4)