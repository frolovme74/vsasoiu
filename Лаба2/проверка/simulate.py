import os,sys,json
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
FINAL='--final' in sys.argv
FROM_LAB1='--lab1' in sys.argv or FINAL
FILENAME='ЛР2_вариант10_4части.circ' if FINAL else ('lab2_var10_from_lab1.circ' if FROM_LAB1 else 'lab2_var10.circ')
def fail(exc_type,exc,tb):
    import traceback
    traceback.print_exception(exc_type,exc,tb);sys.stdout.flush();sys.stderr.flush();os._exit(1)
sys.excepthook=fail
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
        if FINAL and new not in realparts:
            # The current Part4 sheet has the clock and program blocks moved.
            x,y=map(int,new.strip('()').split(','))
            new='(170,1950)' if new=='(80,910)' else f'({x+160},{y-10})'
        parts[old]=realparts[new]
def button(loc,on):
    x=parts[loc];state.setData(x,J('com.cburch.logisim.instance.InstanceDataSingleton')(V.TRUE if on else V.FALSE));state.markComponentAsDirty(x);prop.propagate()
def reg(loc):
    sub=state.getData(parts[loc]);x=next(x for x in sub.getCircuit().getNonWires() if str(x.getFactory().getName()) in ('Register','Counter'))
    d=sub.getData(x)
    if hasattr(d,'getValue'):return str(d.getValue().toHexString())
    return str(d)
button('(80,1360)',True);button('(80,1360)',False)
pin=parts['(280,1110)'];pin.getFactory().driveInputPin(state.getInstanceState(pin),V.TRUE);state.markComponentAsDirty(pin);prop.propagate()
print('Loaded',c.getName(),'oscillating',prop.isOscillating())
trace=[];last=None
for i in range(800):
    clk=parts['(330,1050)'];J('com.cburch.logisim.std.wiring.Clock').tick(state,i+1,clk);state.markComponentAsDirty(clk);prop.propagate()
    vals=[reg(loc) for loc in ['(300,1270)','(290,890)','(330,80)','(330,200)','(610,80)']]
    if vals!=last:
        trace.append([i]+vals);last=vals
    if prop.isOscillating():raise AssertionError('Oscillation')
(BASE/('проверка/trace_final.json' if FINAL else ('проверка/trace_from_lab1.json' if FROM_LAB1 else 'проверка/trace.json'))).write_text(json.dumps(trace,ensure_ascii=False,indent=1),encoding='utf-8')
outs=[r[-1] for i,r in enumerate(trace) if i==0 or r[-1]!=trace[i-1][-1]]
assert outs[:5]==['0','f','e','d','0'],outs
assert outs[5:]==['1' if i%2==0 else '0' for i in range(len(outs)-5)],outs
pcs=[r[1] for i,r in enumerate(trace) if i==0 or r[1]!=trace[i-1][1]]
assert pcs.count('00')==1 and pcs.count('02')>=4,pcs
assert all(all(ch in '0123456789abcdef' for ch in v) for row in trace for v in row[1:]),'Unknown/error register value'
print('AUTO PASS:',outs)

pin.getFactory().driveInputPin(state.getInstanceState(pin),V.FALSE);state.markComponentAsDirty(pin);prop.propagate()
button('(80,1360)',True);button('(80,1360)',False)
tickno=800
def tick(n):
    global tickno
    for _ in range(n):
        tickno+=1;J('com.cburch.logisim.std.wiring.Clock').tick(state,tickno,clk);state.markComponentAsDirty(clk);prop.propagate()
        assert not prop.isOscillating()

# A microstep must move exactly one microcycle and then leave the circuit idle.
button('(310,1090)',True);button('(310,1090)',False)
u=reg('(290,890)');tick(10)
assert reg('(290,890)')==u=='1',('microstep',u,reg('(290,890)'))
print('MICROSTEP PASS')

button('(80,1360)',True);button('(80,1360)',False)
steps=[]
for i in range(10):
    if FINAL:
        if tickno%2!=i%2:tick(1)
        button('(280,1070)',True);button('(280,1070)',False);tick(42)
    else:
        button('(280,1070)',True);tick(2);button('(280,1070)',False);tick(40)
    pc=reg('(300,1270)');u=reg('(290,890)');tick(12)
    assert (reg('(300,1270)'),reg('(290,890)'))==(pc,u),'command did not stop'
    steps.append((pc,u))
print('COMMAND STEPS:',steps)
assert [p for p,u in steps[:6]]==['01','02','03','04','05','06'],steps
assert all(p!='00' for p,u in steps),steps
assert sum(p=='02' for p,u in steps)>=2,steps
print('COMMAND STEP / JMP PASS')
for cc in f.getCircuits():
    conflicts=cc.getWidthIncompatibilityData()
    assert conflicts is None or len(conflicts)==0,('bus width conflict',cc.getName())
print('BUS WIDTHS PASS')
# Exercise the real assembled circuit for every pair of 4-bit operands.
# ROM changes below exist only in this simulation; the delivered file is unchanged.
rom=parts['(510,1250)']
if tickno%2:tick(1)
contents=next(rom.getAttributeSet().getValue(a) for a in rom.getAttributeSet().getAttributes() if str(a.getName())=='contents')
for a in range(16):
    for b in range(16):
        for index,word in enumerate([0x10|a,0x30|b,0x70,0x50|b,0x70,0]):
            contents.set(jpype.JLong(index),jpype.JLong(word))
        state.markComponentAsDirty(rom)
        pin.getFactory().driveInputPin(state.getInstanceState(pin),V.FALSE);state.markComponentAsDirty(pin);prop.propagate()
        button('(80,1360)',True);button('(80,1360)',False)
        pin.getFactory().driveInputPin(state.getInstanceState(pin),V.TRUE);state.markComponentAsDirty(pin);prop.propagate()
        tick(66)
        assert int(reg('(610,80)'),16)==(a+b)%16,('ADD',a,b,reg('(610,80)'))
        tick(64)
        assert int(reg('(610,80)'),16)==a,('SUB',a,b,reg('(610,80)'))
        tick(30)
print('ALL 256 LOAD/ADD/SUB OPERAND PAIRS PASS')
iw,ih=(1500,2120) if FROM_LAB1 else (1200,1480)
image=J('java.awt.image.BufferedImage')(iw,ih,J('java.awt.image.BufferedImage').TYPE_INT_RGB)
g=image.createGraphics();g.setColor(J('java.awt.Color').WHITE);g.fillRect(0,0,iw,ih)
ctx=J('com.cburch.logisim.comp.ComponentDrawContext')(None,c,state,g,g)
ctx.setShowState(False)
c.draw(ctx,J('java.util.Collections').emptySet())
J('javax.imageio.ImageIO').write(image,'png',J('java.io.File')(str(BASE/('ЛР2_часть4.png' if FINAL else ('Схема_вариант10_из_lab1.png' if FROM_LAB1 else 'Схема_вариант10.png')))))
g.dispose()
sys.stdout.flush()
os._exit(0)
