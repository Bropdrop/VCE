"""Commission independent arm rollouts. Registry entries are written only after qualification."""
from collections import Counter
from experiments.distinction_014h.study import measured
from experiments.distinction_014i.build import revise
from experiments.distinction_014i.reference import answer
from .contract import ARMS, HERE, I, J, LEASES, NATIVE, check, digest, read, save, wire
from .construct import propose, threshold
from .package import build
from .qualify import certify


def tools_for(arm):
    files = [HERE/f"{n}.py" for n in ("construct","package","prepare","qualify","contract","host","service","worker")]
    files += [I/"authority.py", I/"contract.py", I/"reference.py", HERE.with_name("distinction_014h")/"study.py"]
    if arm!="direct":
        files.append(J/"exact.py")
    return files


def prepare(folder):
    plans = {}
    history = read(I/"evidence/registry.json")
    for arm in ARMS:
        files = tools_for(arm)
        for sequence in ([0],[1,2,3,4]):
            cuts, inventory = {}, {}
            previous = 0
            for number in sequence:
                version, domain = LEASES[number]
                tag = f"{arm}-{number}"
                path = folder/(tag+".pyz")
                fees = Counter()
                counters = {}
                if number==sequence[0]:
                    fees["installed_tools"] = 2*sum(p.stat().st_size for p in files)
                answer.cache_clear()
                if arm!="direct" and version not in cuts:
                    cuts[version], work = measured(files,threshold,version)
                    counters["threshold"] = work
                    fees["verifier_acquisition"] = 97*256+sum(work.values())+1
                answer.cache_clear()
                (rules,proof), work = measured(files,propose,arm,version,domain,cuts.get(version))
                counters["propose"] = work
                fees["analysis"] = 97*256*len(domain)+sum(work.values())
                keep = arm in ("withhold","correct") or len(rules)!=len(domain)
                ancestor = None
                if keep:
                    if version not in inventory:
                        original = NATIVE.read_bytes()
                        inventory[version] = original if version=="A" else revise(original,"deep")
                        meta = history[version+"-deep"]
                        check(digest(inventory[version])==meta["certificate"]["image"],"unqualified ancestor")
                        fees["ancestor_qualification"] = sum(meta["bill"].values())
                    ancestor = inventory[version]
                blob, work = measured(files,build,arm,domain,rules,ancestor)
                path.write_bytes(blob)
                counters["build"] = work
                fees["assembly"] = sum(work.values())+(len(ancestor) if keep else 0)+len(blob)
                (cert,meter), work = measured(files,certify,path,arm,version,domain,proof,ancestor)
                counters["certify"] = work
                fees["qualification"] = sum(work.values())+sum(meter.values())+len(blob)
                fees["install_storage_removal"] = 2*len(blob)+previous
                fees["proof_registry"] = 2*len(wire(cert))+len(wire({version+"-"+cert["tier"]:{"certificate":cert}}))
                previous = len(blob)
                plans[tag] = dict(certificate=cert,size=len(blob),prepare=dict(fees),source_lines=counters,qualification=meter)
    save(folder/"plans.json",plans)
    return plans
