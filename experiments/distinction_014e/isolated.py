"""External instrument. Invoke with python -I -S; only the image is added to sys.path."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def main():
    task, path, expected, *args = sys.argv[1:]
    image = Path(path).resolve()
    if not sys.flags.isolated or not sys.flags.no_site:
        raise ValueError("isolated Python required")
    if sha256(image.read_bytes()).hexdigest() != expected:
        raise ValueError("image digest mismatch")
    sys.path.insert(0, str(image))
    root = str(image) + "/"
    work = Counter()
    modules = set()
    deep_calls = 0
    job = -1

    def trace(frame, event, arg):
        nonlocal job, deep_calls
        file = frame.f_code.co_filename
        if event == "call":
            if not file.startswith(root):
                return None
            member = file[len(root):]
            modules.add(member)
            if member.endswith("/planning.py") and frame.f_code.co_name == "decide":
                deep_calls += 1
            if member.endswith("/engine.py") or member.endswith("/bridge.py"):
                if frame.f_code.co_name == "decide":
                    job = frame.f_locals["j"]
        elif event == "line":
            work[job] += 1
        return trace

    sys.settrace(trace)
    try:
        if task == "fleet":
            import runpy
            sys.argv = [str(image), *args]
            runpy.run_path(str(image), run_name="__main__")
        elif task == "qualify":
            from controller import controller
            output = []
            for h, p, j, pending in json.load(sys.stdin):
                agent = controller(h, p)
                agent.pending = bytes.fromhex(pending)
                output.append(agent.decide(j)["action"])
            print(json.dumps(output))
        else:
            raise ValueError("unknown task")
    finally:
        sys.settrace(None)
    print(json.dumps(dict(work=dict(work), executed=sorted(modules), deep_calls=deep_calls)), file=sys.stderr)


if __name__ == "__main__":
    main()
