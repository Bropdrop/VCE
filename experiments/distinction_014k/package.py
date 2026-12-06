"""Deterministic, standalone Python zip applications for the four deployment policies."""
from io import BytesIO
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HEADER = '''def act(h, price, seen):
    if type(h) is not int or h not in DOMAIN:
        raise ValueError("horizon")
    if any(type(p) is not int or not 16 <= p <= 112 for p in (price, seen)):
        raise ValueError("price")
'''
OLD = '''def old(h, p):
    from controller import controller
    return {"buy":"B","harvest":"H","wait":"W"}[controller(h,p).decide(0)["action"]]
'''
MAIN = b"from program import act\nimport json,sys\nprint(act(*json.load(sys.stdin)))\n"


def render(arm, domain, rows, retain):
    # Tuple constants and common output code give identical complete images to either constructor.
    lines = [f"DOMAIN = {tuple(domain)!r}", OLD if retain else "", HEADER.rstrip()]
    unique = []
    for rule in rows.values():
        if rule not in unique:
            unique.append(rule)
    for rule in unique:
        group = tuple(h for h,r in rows.items() if r == rule)
        lines.append(f"    if h in {group!r}:")
        if len(rule)==1:
            lines.append(f"        result = {rule[0][1]!r}")
        elif len(rule)==2:
            (cut,low), (_,high) = rule
            lines.append(f"        result = {low!r} if price <= {cut} else {high!r}")
        else:
            raise ValueError("band cap")
        if arm in ("withhold","correct"):
            lines.append("        candidate = old(h, seen)")
            lines.append('        if candidate != result: return ""' if arm=="withhold"
                         else "        if candidate == result: return candidate")
        lines.append("        return result")
    if len(rows)!=len(domain):
        lines.append("    return old(h, price)")
    return ("\n".join(lines)+"\n").encode()


def build(arm, domain, rows, ancestor):
    target = BytesIO()
    with ZipFile(target,"w") as out:
        def add(name,data):
            out.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED,compresslevel=9)
        if ancestor is not None:
            with ZipFile(BytesIO(ancestor)) as old:
                for member in old.namelist():
                    add("legacy_main.py" if member=="__main__.py" else member,old.read(member))
        add("program.py",render(arm,domain,rows,ancestor is not None))
        add("__main__.py",MAIN)
    return target.getvalue()
