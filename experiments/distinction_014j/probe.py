"""A behavioral check for the published full-prefix decision at price 80."""
def inspect(quote):
    action, lines = quote(80)
    return action, lines, action != "H"
