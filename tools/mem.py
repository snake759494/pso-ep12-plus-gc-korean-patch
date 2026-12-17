"""Dolphin emulated RAM read/write. python mem.py r ADDR LEN | w ADDR HEXBYTES | find"""
import ctypes,sys,subprocess,os
from ctypes import wintypes as W
k=ctypes.WinDLL('kernel32',use_last_error=True)
class MBI(ctypes.Structure):
    _fields_=[('BaseAddress',ctypes.c_void_p),('AllocationBase',ctypes.c_void_p),('AllocationProtect',W.DWORD),('pad',W.DWORD),('RegionSize',ctypes.c_size_t),('State',W.DWORD),('Protect',W.DWORD),('Type',W.DWORD),('pad2',W.DWORD)]
CACHE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','work','membase.txt')
def pid():
    o=subprocess.run(['tasklist','/FI','IMAGENAME eq Dolphin-pso.exe','/FO','CSV','/NH'],capture_output=True,text=True).stdout
    return int(o.split('","')[1])
P=pid();h=k.OpenProcess(0x1F0FFF,False,P)
def rd(a,n):
    b=ctypes.create_string_buffer(n);r=ctypes.c_size_t()
    if not k.ReadProcessMemory(h,ctypes.c_void_p(a),b,n,ctypes.byref(r)): return None
    return b.raw[:r.value]
def find():
    a=0;m=MBI();res=[]
    while k.VirtualQueryEx(h,ctypes.c_void_p(a),ctypes.byref(m),ctypes.sizeof(m)):
        if m.State==0x1000 and m.RegionSize>=0x1800000 and m.Protect in(4,0x40):
            x=rd(m.BaseAddress,8)
            if x and x[:6]==b'GPOJ8P': res.append(m.BaseAddress)
        a=(m.BaseAddress or 0)+m.RegionSize
        if a>=1<<47: break
    return res
def base():
    if os.path.exists(CACHE):
        s=open(CACHE).read().split()
        if int(s[0])==P: return int(s[1])
    b=find()[0];open(CACHE,'w').write('%d %d'%(P,b));return b
def r(addr,n): return rd(base()+(addr&0x1ffffff),n)
def w(addr,data):
    n=ctypes.c_size_t();return k.WriteProcessMemory(h,ctypes.c_void_p(base()+(addr&0x1ffffff)),data,len(data),ctypes.byref(n))
if __name__=='__main__':
    c=sys.argv[1]
    if c=='find': print([hex(x) for x in find()])
    elif c=='r': print(r(int(sys.argv[2],16),int(sys.argv[3],16)).hex())
    elif c=='w': print(w(int(sys.argv[2],16),bytes.fromhex(sys.argv[3])))
