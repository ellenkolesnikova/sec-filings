"""Financial metrics calculated from SEC filings data."""


def net_margin(net_income, revenue):
    """Return net income as a fraction of revenue."""
    if (revenue == 0):
        return None
    return net_income / revenue