"""Issue new local build attestations for two previously qualified VCE executables."""
from hashlib import sha256
from .wire import K, hash_of, need, read, signed


def enroll(publisher,run):
    plans = read(K/"plans.json")
    catalog,paths = {},{}
    for tag in ("retire-1","retire-4"):
        cert = plans[tag]["certificate"]
        path = K/(tag+".pyz")
        code = sha256(path.read_bytes()).hexdigest()
        need(code==cert["image"] and cert["domain"]==[8,16] and cert["ancestor"] is None,"VCE qualification")
        build = dict(code=code,model=cert["model"],configuration=hash_of([cert["domain"],"checkpoint-zero",16,112]),
                     qualification=hash_of(cert))
        key = hash_of(build)
        body = dict(run=run,build=build)
        catalog[key] = dict(body=body,signature=signed(publisher,"build",body))
        paths[key] = path
    return catalog,paths
