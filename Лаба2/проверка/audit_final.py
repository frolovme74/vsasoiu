"""Read-only validation of the delivered four-part Logisim project."""
import os,sys,json,hashlib,traceback
from pathlib import Path
sys.argv.append('--final')
src=Path(__file__).with_name('simulate.py').read_text(encoding='utf-8')
exec(src.split("button('(80,1360)',True);button('(80,1360)',False)")[0])
BW=J('com.cburch.logisim.data.BitWidth')
CS=J('com.cburch.logisim.circuit.CircuitState')
Thread=J('java.lang.Thread')
Location=J('com.cburch.logisim.data.Location')
Singleton=J('com.cburch.logisim.instance.InstanceDataSingleton')
def known(v,width=1):return V.createKnown(BW.create(width),jpype.JLong(v))
def memory(c,loc):
    if loc=='(510,1850)' and not any(str(x.getLocation())==loc for x in c.getNonWires()):
        loc='(670,1840)'
    x=next(x for x in c.getNonWires() if str(x.getLocation())==loc)
    return next(x.getAttributeSet().getValue(a) for a in x.getAttributeSet().getAttributes() if str(a.getName())=='contents')
main=f.getCircuit('Part4_Program');mem=memory(main,'(510,1850)')
def program(words):
    for i in range(256):mem.set(jpype.JLong(i),jpype.JLong(words.get(i,0)))
class CPU:
    def __init__(self,circuit=main):
        self.c=circuit;self.s=CS.createRootState(project,circuit,Thread.currentThread());self.p=self.s.getPropagator();self.p.propagate()
        self.parts={str(x.getLocation()):x for x in circuit.getNonWires()};self.n=0
        if '(80,910)' not in self.parts:
            for old,new in {'(80,910)':'(170,1950)', '(280,1710)':'(440,1700)',
                            '(330,1650)':'(490,1640)', '(300,1870)':'(460,1860)',
                            '(290,1490)':'(450,1480)', '(310,1690)':'(470,1680)',
                            '(280,1670)':'(440,1660)'}.items():
                self.parts[old]=self.parts[new]
        self.auto(0);self.button('(80,910)',1);self.button('(80,910)',0)
    def settle(self):
        self.p.propagate();assert not self.p.isOscillating()
    def button(self,loc,on):
        x=self.parts[loc];self.s.setData(x,Singleton(V.TRUE if on else V.FALSE));self.s.markComponentAsDirty(x);self.settle()
    def auto(self,on):
        x=self.parts['(280,1710)'];x.getFactory().driveInputPin(self.s.getInstanceState(x),known(on));self.s.markComponentAsDirty(x);self.settle()
    def run(self,count):
        x=self.parts['(330,1650)']
        for _ in range(count):
            self.n+=1;J('com.cburch.logisim.std.wiring.Clock').tick(self.s,self.n,x);self.s.markComponentAsDirty(x);self.settle()
    def storage(self,loc):
        sub=self.s.getData(self.parts[loc]);x=next(x for x in sub.getCircuit().getNonWires() if str(x.getFactory().getName()) in ('Register','Counter'))
        return sub,x,sub.getData(x)
    def get(self,loc):
        v=self.storage(loc)[2].getValue();assert v.isFullyDefined(),(loc,str(v));return int(v.toLongValue())
    def put(self,loc,v,width=4):
        sub,x,d=self.storage(loc);d.setValue(known(v,width));sub.markComponentAsDirty(x);self.settle()
    def regs(self):return tuple(self.get(loc) for loc in ['(340,140)','(340,260)','(620,140)'])
    def initial(self,a,b,o):
        for loc,v in zip(['(340,140)','(340,260)','(620,140)'],[a,b,o]):self.put(loc,v)
    def pc(self):return self.get('(300,1870)')
    def u(self):return self.get('(290,1490)')
results=[]
def passed(name,count):results.append({'test':name,'cases':count,'status':'PASS'});print('PASS',name,count,flush=True)

try:
    # Read-back validation, independent of the builder.
    root=__import__('xml.etree.ElementTree',fromlist=['parse']).parse(BASE/FILENAME).getroot()
    names=[x.get('name') for x in root.findall('circuit')]
    assert names[:4]==['Part1_Architecture','Part2_Hardware','Part3_ControlWord','Part4_Program']
    assert not set(names)&{'part_1','part_3','part_4','lab2_from_lab1'}
    assert all(x.get('desc','').startswith('#') for x in root.findall('lib'))
    for file,loc,width in [('lab2_var10_prog_rom','(510,1850)',8),('lab2_var10_micro_rom','(470,820)',16)]:
        expected=[0]*256
        for line in (BASE/file).read_text().splitlines()[1:]:
            if ':' in line:
                a,w=line.split(':');start=int(a,16)
                for k,v in enumerate(w.split()):expected[start+k]=int(v,16)
        m=memory(main,loc)
        assert [int(m.get(jpype.JLong(i))) for i in range(256)]==expected,file
        if width==8:original_program=expected
        else:
            assert all((v & 0x0bf8)==0 for v in expected),'reserved/operand bits'
    assert sum(1 for x in root.find("circuit[@name='Part4_Program']").findall("comp[@name='NOT Gate']") if x.get('loc').endswith(',700)'))==4
    for y in [760,820]:assert sum(1 for x in root.find("circuit[@name='Part4_Program']").findall("comp[@name='NOT Gate']") if x.get('loc').endswith(f',{y})'))==5
    passed('file structure / embedded firmware / inverter counts',1)

    # Exhaustive decoder verification for all words, both CLK levels.
    dec=f.getCircuit('Part3_ControlWord');ds=CS.createRootState(project,dec,Thread.currentThread());dp=ds.getPropagator();dp.propagate()
    ps={str(x.getLocation()):x for x in dec.getNonWires()}
    def drive(loc,val,width):
        x=ps[loc];x.getFactory().driveInputPin(ds.getInstanceState(x),known(val,width));ds.markComponentAsDirty(x)
    def at(x,y):
        v=ds.getValue(Location.create(x,y,True));assert v.isFullyDefined(),(x,y,str(v));return int(v.toLongValue())
    for clk in [0,1]:
        drive('(700,610)',clk,1)
        for w in range(65536):
            drive('(650,880)',w,16);dp.propagate();assert not dp.isOscillating()
            actual=(at(1380,800),at(1380,740),at(1380,680),at(990,990),at(990,1050),at(1030,1150))
            expected=(clk*((~w>>2)&1),clk*((~w>>1)&1),clk*(w&1),(w>>10)&1,(w>>12)&7,clk*((w>>15)&1))
            assert actual==expected,(hex(w),clk,actual,expected)
    passed('all control words at both clock levels',131072)

    hw=CPU(f.getCircuit('Part2_Hardware'));hw.initial(3,5,7);hw.auto(1)
    for cmd in range(256):
        hw.run(32);assert hw.pc()==(cmd+1)%256;assert hw.u()==0;assert hw.regs()==(3,5,7)
    passed('Part2 full PC wrap / fixed 16-cycle NOP / passive registers',256)

    for op in [0,2,4,8,10,11,12,13,14,15]:
        for data in range(16):
            program({0:(op<<4)|data});h=CPU();h.initial(3,5,7);h.auto(1);h.run(32)
            assert h.regs()==(3,5,7) and h.pc()==1 and h.u()==0,(op,data,h.regs())
    passed('NOP and all unassigned opcodes',160)

    for a in range(16):
        for b in range(16):
            program({0:0x10|b});h=CPU();h.initial(a,15,7);h.auto(1);h.run(3)
            assert h.regs()==(b,b,7),('LOAD',a,b,h.regs())
            for op,expected in [(3,(a+b)&15),(5,(a-b)&15)]:
                program({0:(op<<4)|b});h=CPU();h.initial(a,15,7);h.auto(1);h.run(3)
                assert h.regs()==(expected,b,7),(op,a,b,h.regs())
    passed('independent LOAD / ADD / SUB with all initial operands',768)

    for a in range(16):
        program({0:0x70});h=CPU();h.initial(a,9,(a+1)&15);h.auto(1);h.run(1)
        assert h.regs()==(a,9,a)
    passed('OUT preserves A and B',16)

    for a in range(16):
        for b in range(16):
            program({0:0x60});h=CPU();h.initial(a,b,(a+b)&15);h.auto(1)
            for n,expected in [(5,15),(8,14),(8,13),(8,0)]:h.run(n);assert h.regs()[2]==expected,(a,b,expected,h.regs())
            assert h.regs()[:2]==(0,0)
    passed('POST with all initial A/B states',256)

    for source in [0,1,0x20,0x7f,0xff]:
        for operand in range(16):
            target=operand*2;program({source:0x90|operand});h=CPU();h.initial(3,5,7)
            h.put('(300,1870)',source,8);h.auto(1);h.run(1)
            assert h.pc()==target and h.u()==0 and h.regs()==(3,5,7),(source,operand,h.pc(),h.u(),h.regs())
    passed('all JMP targets from five source addresses',80)

    program({0:0x91,2:0x92,4:0x15,5:0x70});h=CPU();h.auto(1);h.run(72)
    assert h.regs()[2]==5,(h.pc(),h.regs())
    passed('start at JMP / consecutive JMP instructions',1)

    for a in range(16):
        for data in range(16):
            program({0:0x91,2:0x10|data});h=CPU();h.initial(a,15,7);h.auto(1);h.run(3)
            assert h.regs()==(data,data,7),('JMP->LOAD',a,data,h.regs())
    passed('JMP followed by LOAD with arbitrary accumulator',256)

    program({0:0x91,2:0x92,4:0x15,5:0x70});h=CPU();steppcs=[]
    for _ in range(4):
        h.button('(280,1670)',1);h.run(2);h.button('(280,1670)',0);h.run(40)
        before=(h.pc(),h.u(),h.regs());h.run(12);assert before==(h.pc(),h.u(),h.regs());steppcs.append(h.pc())
    assert steppcs==[2,4,5,6],steppcs
    passed('separate command steps for consecutive JMPs',4)

    program({0xff:0});h=CPU();h.initial(3,5,7);h.put('(300,1870)',255,8);h.auto(1);h.run(32)
    assert h.pc()==0 and h.u()==0 and h.regs()==(3,5,7)
    passed('PC FF -> 00 wrap',1)

    program(dict(enumerate(original_program)))
    for phase in range(64):
        h=CPU();h.auto(1);h.run(phase);h.button('(80,910)',1)
        assert h.pc()==0 and h.u()==0
        h.run(4);assert h.pc()==0 and h.u()==0
        h.button('(80,910)',0);h.run(100)
        assert h.pc() in [2,3,4] and h.regs()[2] in [0,1],(phase,h.pc(),h.regs())
    passed('reset at 64 phases / held reset / restart',64)

    h=CPU();outs=[]
    for i in range(600):
        h.button('(310,1690)',1);h.button('(310,1690)',0)
        v=h.regs()[2]
        if not outs or outs[-1]!=v:outs.append(v)
        before=(h.pc(),h.u(),h.regs());h.run(2);assert before==(h.pc(),h.u(),h.regs()),'manual microstep did not stop'
    assert outs[:5]==[0,15,14,13,0] and outs[5:]==[1 if i%2==0 else 0 for i in range(len(outs)-5)],outs
    passed('600 manual microsteps / stop after every step',600)

    # Render every part in the final file using its own saved state.
    for name in names:
        cc=f.getCircuit(name);ss=CS.createRootState(project,cc,Thread.currentThread());ss.getPropagator().propagate()
        conflicts=cc.getWidthIncompatibilityData();assert conflicts is None or len(conflicts)==0,name
        w,hh=(1500,2120) if name in ['Part2_Hardware','Part4_Program'] else ((1500,1250) if name=='Part3_ControlWord' else ((1500,1000) if name=='Part1_Architecture' else (1000,700)))
        im=J('java.awt.image.BufferedImage')(w,hh,J('java.awt.image.BufferedImage').TYPE_INT_RGB);g=im.createGraphics();g.setColor(J('java.awt.Color').WHITE);g.fillRect(0,0,w,hh)
        ctx=J('com.cburch.logisim.comp.ComponentDrawContext')(None,cc,ss,g,g);ctx.setShowState(False);cc.draw(ctx,J('java.util.Collections').emptySet())
        J('javax.imageio.ImageIO').write(im,'png',J('java.io.File')(str(BASE/(name+'.png'))));g.dispose()
    passed('all sheets load / bus widths / rendering',len(names))
    report={'file':FILENAME,'sha256':hashlib.sha256((BASE/FILENAME).read_bytes()).hexdigest(),'tests':results,'total_cases':sum(x['cases'] for x in results),'status':'PASS'}
    (BASE/'проверка/аудит_итог.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('ALL PASS',report['total_cases'],flush=True)
except Exception:
    traceback.print_exc();sys.stdout.flush();sys.stderr.flush();os._exit(1)
finally:
    sys.stdout.flush()
os._exit(0)
