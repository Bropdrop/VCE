def solve(h,p,j):
    trace = episode(h,p,j)
    rule,choices = specialize(h,p,j,trace)
    return certify(rule,p,choices)


def main():
    import sys
    lines = 0
    def count(frame,event,arg):
        nonlocal lines
        if event=="call" and frame.f_code.co_filename!=__file__:
            return None
        if event=="line":
            lines += 1
        return count
    h,p,j = map(int,sys.argv[1:])
    sys.settrace(count)
    try:
        result = solve(h,p,j)
    finally:
        sys.settrace(None)
    sys.stdout.buffer.write(result+lines.to_bytes(4,"big"))


if __name__=="__main__":
    main()
