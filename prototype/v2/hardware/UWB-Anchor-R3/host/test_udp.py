"""Run on loopback only against a fresh file and an OS-assigned UDP port."""
from pathlib import Path
import socket,struct,time,sys,tempfile,threading
from brackets import bracket
from collector import stream,capture

def verify(path):
    with open(path,'rb') as f:
        payloads=[]
        while prefix:=f.read(2):
            payloads.append(f.read(int.from_bytes(prefix,'big')))
    assert len(payloads)==808
    with tempfile.TemporaryDirectory() as work:
        out=Path(work)/'capture.bin'
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as probe:
            probe.bind(('127.0.0.1',0));port=probe.getsockname()[1]
        results={}
        def serve():
            results.update(capture('127.0.0.1',port,out,4))
        worker=threading.Thread(target=serve)
        worker.start()
        for _ in range(200):
            if out.exists():break
            time.sleep(.005)
        assert out.exists()
        start=time.monotonic()
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as tx:
            tx.sendto(b'bad',('127.0.0.1',port))
            for i,buf in enumerate(payloads):
                target=start+2.5*i/len(payloads)
                if target>time.monotonic():time.sleep(max(0,target-time.monotonic()))
                assert tx.sendto(buf,('127.0.0.1',port))==len(buf)
        elapsed=time.monotonic()-start
        worker.join()
        assert results==dict(datagrams=808,records=20208,malformed=1,forward_gaps=0,late_or_duplicate=0),results
        assert out.read_bytes()==Path(path).read_bytes()
        with out.open('rb') as f:
            assert sum(1 for _ in bracket(stream(f),90001))==20000
        print(f'PASS host loopback, 808 valid datagrams, 20208 records, {elapsed:.3f} s send window, byte-identical capture, 1 invalid datagram rejected')
        print('Synthetic C-to-Python path only. Does not test the radio, ESP32 or physical Ethernet.')
if __name__=='__main__':verify(sys.argv[1])

