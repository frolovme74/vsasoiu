import ctypes,os,sys
from pathlib import Path
runtime=Path(r'C:\Program Files\logisim-evolution\runtime\bin')
os.add_dll_directory(str(runtime)); os.add_dll_directory(str(runtime/'server'))
jli=ctypes.CDLL(str(runtime/'jli.dll'))
f=jli.JLI_Launch
f.argtypes=[ctypes.c_int,ctypes.POINTER(ctypes.c_char_p),ctypes.c_int,ctypes.POINTER(ctypes.c_char_p),ctypes.c_int,ctypes.POINTER(ctypes.c_char_p),ctypes.c_char_p,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_ubyte,ctypes.c_ubyte,ctypes.c_ubyte,ctypes.c_int]
f.restype=ctypes.c_int
args=['java','-Djava.awt.headless=true','-jar',r'C:\Program Files\logisim-evolution\app\logisim-evolution-5.0.0-all.jar']+sys.argv[1:]
b=[s.encode('utf-8') for s in args]; a=(ctypes.c_char_p*len(b))(*b)
sys.exit(f(len(b),a,0,None,0,None,b'21',b'21',b'java',b'java',0,0,0,0))
