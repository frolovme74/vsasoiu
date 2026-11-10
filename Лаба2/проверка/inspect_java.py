import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'packages'))
import jpype
os.add_dll_directory(r'C:\Program Files\logisim-evolution\runtime\bin')
jpype.startJVM(r'C:\Program Files\logisim-evolution\runtime\bin\server\jvm.dll','-Djava.awt.headless=true',classpath=[r'C:\Program Files\logisim-evolution\app\logisim-evolution-5.0.0-all.jar'])
J=jpype.JClass
for n in sys.argv[1:]:
 c=J(n);print('\nCLASS',n)
 for x in c.class_.getDeclaredConstructors():print(x)
 for x in c.class_.getDeclaredMethods():print(x)
