"""Straight 7 mm local probe. Re-use R06 trajectory against the released draft samples."""
from roof import *
import check_hooks as ck
from concurrent.futures import ProcessPoolExecutor
def check(tag):
    name=HERE/(tag+'-sample.step')
    placed=ck.load(name)[0].translate((.75,-16.,0.))
    fn=ck.base_motion
    # Translate the sample to the test function's X=10 pivot. After translation Y=-8 and Z=5.12.
    import types
    test=types.FunctionType(fn.__code__,dict(fn.__globals__,load=lambda _: [placed]),fn.__name__)
    result=test(8,2.,5.12)
    result['sample_step_sha256']=hashlib.sha256(name.read_bytes()).hexdigest()
    return result
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        results=dict(zip(('A','B'),pool.map(check,('A','B'))))
    (OUTDIR/'entry.json').write_text(json.dumps(results,indent=2))

