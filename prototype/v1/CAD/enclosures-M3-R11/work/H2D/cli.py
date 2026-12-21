import sys,os,ctypes as c,subprocess,time, pathlib,ctypes.wintypes as w
if sys.argv[1]!='child':
 si=subprocess.STARTUPINFO();si.dwFlags|=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
 sys.exit(subprocess.call([sys.executable,__file__,'child',*sys.argv[1:]],creationflags=subprocess.CREATE_NEW_CONSOLE,startupinfo=si))
k=c.WinDLL('kernel32',use_last_error=True)
class size(c.Structure):
 _fields_=[('x',c.c_short),('y',c.c_short)]
class info(c.Structure):
 _fields_=[('size',size),('cursor',size),('attr',w.WORD),('window',c.c_short*4),('max',size)]
k.GetStdHandle.restype=w.HANDLE
h=w.HANDLE(k.GetStdHandle(-11))
v=info()
if not k.GetConsoleScreenBufferInfo(h,c.byref(v)):raise c.WinError(c.get_last_error())
k.SetConsoleScreenBufferSize(h,size(235,3000))
p=subprocess.run([r'C:\Program Files\Bambu Studio\bambu-studio.exe',*sys.argv[2:]],timeout=80)
k.GetConsoleScreenBufferInfo(h,c.byref(v))
sz=v.size.x*v.size.y
buff=c.create_unicode_buffer(sz+1)
got=w.DWORD()
k.ReadConsoleOutputCharacterW(h,buff,sz,size(0,0),c.byref(got))
s=buff.value
pathlib.Path('console.txt').write_text('\n'.join(s[i:i+v.size.x].rstrip() for i in range(0,len(s),v.size.x)).strip(),encoding='utf8')
