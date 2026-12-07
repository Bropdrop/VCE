"""Independent finite certificate interpreter for the normalized-quality contract."""
from .wire import need, pack


def check(header, value, cert):
    # Two complete rankings per calibration query are unavoidable in this service.
    components = [header["bytes"], header["grades"]*32768, (header["queries"]+header["queries"])*2048]
    floor = sum(components)
    expected = dict(corpus=header["corpus"], packet=header["packet_sha256"], terms=components,
                    minimum=floor, value=value, headroom=value-floor,
                    enter=header["queries"]>0 and value-floor>0)
    need(pack(cert)==pack(expected),"invalid admission certificate")
