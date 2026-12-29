import ctypes as ct,struct,msvcrt,os,sys,json,pathlib,hashlib
from ctypes import wintypes as w
nt=ct.WinDLL("ntdll")
query=nt.NtQueryEaFile
query.argtypes=[w.HANDLE,ct.c_void_p,ct.c_void_p,w.ULONG,ct.c_ubyte,ct.c_void_p,w.ULONG,ct.c_void_p,ct.c_ubyte]
write=nt.NtSetEaFile
write.argtypes=[w.HANDLE,ct.c_void_p,ct.c_void_p,w.ULONG]
def getattrs(h):
    ios=(ct.c_size_t*2)()
    buf=ct.create_string_buffer(65536)
    status=query(h,ct.byref(ios),buf,len(buf),0,None,0,None,1)&0xffffffff
    if status in (0xc0000052,0x80000012):return {}
    assert status==0,hex(status)
    off=0;res={}
    while off<ios[1]:
        step,flags,n,v=struct.unpack_from('<IBBH',buf.raw,off)
        offset=off+8
        name=buf.raw[offset:offset+n].lower()
        res[name]=buf.raw[offset+n+1:offset+n+1+v]
        if not step:break
        off+=step
    return res
root=pathlib.Path('D:/workspace/Anchor-2200-R12')
for rec in json.load(sys.stdin):
    p=root/rec['file_name']
    assert p.resolve().parent==root and rec['status']=='succeeded' and p.stat().st_size==rec['file_size_bytes']
    digest=hashlib.sha256(p.read_bytes()).digest()
    attributes={a['name'].encode():a['value'].encode() for a in rec['xattrs']}
    attributes[b'user.library-file-id']=rec['library_file_id'].encode()
    with open(p,'r+b') as stream:
        h=msvcrt.get_osfhandle(stream.fileno())
        old=getattrs(h)
        assert all(k not in old or old[k]==v for k,v in attributes.items())
        for key,value in attributes.items():
            if key in old:continue
            ios=(ct.c_size_t*2)()
            entry=struct.pack('<IBBH',0,0,len(key),len(value))+key+b'\0'+value
            status=write(h,ct.byref(ios),ct.create_string_buffer(entry),len(entry))&0xffffffff
            assert status==0,hex(status)
        new=getattrs(h)
        assert all(new.get(k)==v for k,v in attributes.items())
    assert hashlib.sha256(p.read_bytes()).digest()==digest
    print(p.name,'metadata verified, contents unchanged')
