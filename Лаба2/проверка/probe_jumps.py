import os,sys,json
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
FROM_LAB1='--lab1' in sys.argv
FILENAME='lab2_var10_from_lab1.circ' if FROM_LAB1 else 'lab2_var10.circ'
sys.path.insert(0,str(Path(__file__).parent/'packages'))
import jpype
os.add_dll_directory(r'C:\Program Files\logisim-evolution\runtime\bin')
jpype.startJVM(r'C:\Program Files\logisim-evolution\runtime\bin\server\jvm.dll','-Djava.awt.headless=true',classpath=[r'C:\Program Files\logisim-evolution\app\logisim-evolution-5.0.0-all.jar'])
J=jpype.JClass
loader=J('com.cburch.logisim.file.Loader')(None)
f=loader.openLogisimFile(J('java.io.File')(str(BASE/FILENAME)))
c=f.getMainCircuit()
project=J('com.cburch.logisim.proj.Project')(f)
state=J('com.cburch.logisim.circuit.CircuitState').createRootState(project,c,J('java.lang.Thread').currentThread())
prop=state.getPropagator()
prop.propagate()
V=J('com.cburch.logisim.data.Value')
parts={str(x.getLocation()):x for x in c.getNonWires()}
if FROM_LAB1:
    realparts=parts.copy()
    for old,new in {'(80,1360)':'(80,910)','(280,1110)':'(280,1710)',
                    '(330,1050)':'(330,1650)','(300,1270)':'(300,1870)',
                    '(290,890)':'(290,1490)','(330,80)':'(340,140)',
                    '(330,200)':'(340,260)','(610,80)':'(620,140)',
                    '(310,1090)':'(310,1690)','(280,1070)':'(280,1670)',
                    '(510,1250)':'(510,1850)'}.items():
        parts[old]=realparts[new]
def button(loc,on):
    x=parts[loc];state.setData(x,J('com.cburch.logisim.instance.InstanceDataSingleton')(V.TRUE if on else V.FALSE));state.markComponentAsDirty(x);prop.propagate()
def reg(loc):
    sub=state.getData(parts[loc]);x=next(x for x in sub.getCircuit().getNonWires() if str(x.getFactory().getName()) in ('Register','Counter'))
    d=sub.getData(x)
    if hasattr(d,'getValue'):return str(d.getValue().toHexString())
    return str(d)

try:
    rom=parts['(510,1250)']
    mem=next(rom.getAttributeSet().getValue(a) for a in rom.getAttributeSet().getAttributes() if str(a.getName())=='contents')
    for i,v in enumerate([0x91,0,0x92,0,0x15,0x70,0]):mem.set(jpype.JLong(i),jpype.JLong(v))
    state.markComponentAsDirty(rom);prop.propagate()
    button('(80,1360)',True);button('(80,1360)',False)
    pin=parts['(280,1110)'];pin.getFactory().driveInputPin(state.getInstanceState(pin),V.TRUE);state.markComponentAsDirty(pin);prop.propagate()
    clk=parts['(330,1050)'];seen=[]
    for i in range(220):
        J('com.cburch.logisim.std.wiring.Clock').tick(state,i+1,clk);state.markComponentAsDirty(clk);prop.propagate()
        pc=reg('(300,1270)')
        if not seen or seen[-1]!=pc:seen.append(pc)
    print('Consecutive JMP + start-at-JMP:',seen,'OUT=',reg('(610,80)'))
    print('PASS' if reg('(610,80)')=='5' else 'FAIL: expected OUT=5')
except Exception as e:print(e)
finally:
    sys.stdout.flush();os._exit(0)
