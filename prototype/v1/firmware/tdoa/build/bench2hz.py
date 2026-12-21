import time, json
from power_bench import cmd,run,Path
from probe import run as probe
def check_tag(r):
    run('start',r)
    time.sleep(5)
    run('inspect',r)
    samples=[json.loads(s) for s in Path("ble-2hz.jsonl").read_text().splitlines()]
    rows=[s for s in samples if s["type"]=="motion" and s["tag"]==r-4 and s["motion"]=="moving"]
    print("moving samples",r,[(s["epoch"],s["peak_g"],s["flags"]) for s in rows],flush=True)
    assert len(rows)>=8 and all(b["epoch"]==a["epoch"]+1 for a,b in zip(rows[-8:],rows[-7:]))
    probe(r,'flash')
check_tag(5)
cmd(6,'pause-ref',['r','g'])
run('reference',5)
check_tag(6)
run('restore',5)
