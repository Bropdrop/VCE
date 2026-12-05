"""014C public-history comparator: use its cheap staged recipe on long costly contracts."""
from experiments.distinction_014c.engine import Engine


def create(h,p):
    return Engine("switch4" if h>=16 and p>=90 else "direct",h,p)
