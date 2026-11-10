"""Extend the user's actual LR1, preserving its circuits and datapath layout."""
from pathlib import Path
import xml.etree.ElementTree as E
from copy import deepcopy
BASE=Path(__file__).resolve().parents[1]
t=E.parse(BASE.parent/'Лаба1/lab1.circ');r=t.getroot()
original=r.find("circuit[@name='part_4']")
c=deepcopy(original);r.append(c);c.set('name','lab2_from_lab1')
c.find("a[@name='circuit']").set('val','lab2_from_lab1')
c.find("a[@name='simulationFrequency']").set('val','4.0')
r.find('main').set('name','lab2_from_lab1')
donor=E.parse(BASE/'lab2_var10.circ').getroot()
dc=donor.find("circuit[@name='lab2_var10']")
for name in ['ST_4_lib2','part2_clock_ctrl']:
    r.append(deepcopy(donor.find(f"circuit[@name='{name}']")))

def p(s):return tuple(map(int,s.strip('()').split(',')))
def pos(x,y):return f'({x},{y})'
def attr(x,n,v):
    a=x.find(f"a[@name='{n}']")
    if a is None:a=E.SubElement(x,'a',name=n)
    a.set('val',str(v))
def comp(n,loc,lib='0',**kw):
    x=E.SubElement(c,'comp',name=n,loc=loc,lib=lib)
    for k,v in kw.items():attr(x,k,v)
    return x
def wire(a,b):E.SubElement(c,'wire',{'from':a,'to':b})
def tunnel(loc,label,facing='east',width=1):return comp('Tunnel',loc,label=label,facing=facing,width=width)

# Remove only the old linear sequencer, auto-reset and write-delay wiring.
remove_locs={'(150,680)','(170,770)','(170,930)','(210,970)','(250,840)',
             '(340,830)','(890,970)','(850,600)','(920,600)','(990,600)',
             '(850,610)','(920,610)','(990,610)'}
for x in list(c.findall('comp')):
    x0,y0=p(x.get('loc'))
    if x.get('loc') in remove_locs or (x.get('name')=='NOT Gate' and x0>=830):c.remove(x)
    elif x.get('name')=='Tunnel' and x.get('loc')=='(930,970)':c.remove(x)
for w in list(c.findall('wire')):
    a,b=p(w.get('from')),p(w.get('to'))
    old_seq=max(a[0],b[0])<=400 and min(a[1],b[1])>=600
    old_write=min(a[1],b[1])>=600 and max(a[1],b[1])<=910 and max(a[0],b[0])>=830
    old_operand=(w.get('from')=='(760,930)' or w.get('from')=='(760,940)' or w.get('from')=='(760,950)' or w.get('from')=='(760,960)' or w.get('from')=='(890,970)')
    if old_seq or old_write or old_operand:c.remove(w)

# Preserve the LR1 ROM, its output splitter, S/Cn routes and all upper datapath wires.
micro=c.find("comp[@name='ROM']")
micro.find("a[@name='contents']").text=dc.find("comp[@name='ROM'][@loc='(310,550)']/a[@name='contents']").text
attr(micro,'label','MicroROM')
# The operand now comes from program memory. Former micro-ROM operand outputs are free.
wire('(760,1040)','(760,1100)');tunnel('(760,1100)','LD_PC','north')
wire('(80,910)','(110,910)');tunnel('(110,910)','RESET','west')

# One continuous MicroROM block, like the example: direct address and enable wiring.
# Restore exactly the LR1 output chains: OUT=4, !B=5, !A=5 inverters.
tunnel('(770,610)','CLK');wire('(770,610)','(1170,610)')
wire('(1170,610)','(1170,660)');wire('(1170,660)','(1170,720)');wire('(1170,720)','(1170,780)')
for source_y,route_x,gate_y,label,invert in [(890,820,680,'LD_OUT',False),(900,850,740,'LD_B',True),(910,880,800,'LD_A',True)]:
    wire(pos(760,source_y),pos(route_x,source_y))
    wire(pos(route_x,gate_y+20),pos(route_x,source_y))
    count=5 if invert else 4
    outputs=list(range(1140-40*(count-1),1141,40))
    wire(pos(route_x,gate_y+20),pos(outputs[0]-30,gate_y+20))
    for i,x in enumerate(outputs):
        comp('NOT Gate',pos(x,gate_y+20),'1')
        wire(pos(x,gate_y+20),pos(outputs[i+1]-30 if i+1<len(outputs) else 1190,gate_y+20))
    wire(pos(1170,gate_y-20),pos(1190,gate_y-20))
    comp('AND Gate',pos(1240,gate_y),'1',inputs=2)
    wire(pos(1240,gate_y),pos(1270,gate_y));tunnel(pos(1270,gate_y),label,'west')

# Add the verified PC/CMT/JMP and clock-control circuits beneath the original drawing.
# Reuse the user's own 8-bit counter subcircuit, not the example's counter.
dy=600
for x in dc.findall('comp'):
    px,py=p(x.get('loc'))
    if py<800:continue
    if x.get('name')=='Button' and x.get('loc')=='(80,1360)':continue
    xx=deepcopy(x);xx.set('loc',pos(px,py+dy))
    if xx.get('name')=='ST_8_lib2':xx.set('name','ST_8_lib1')
    c.append(xx)
for w in dc.findall('wire'):
    a,b=p(w.get('from')),p(w.get('to'))
    if min(a[1],b[1])<800:continue
    if w.get('from')=='(80,1360)':continue
    wire(pos(a[0],a[1]+dy),pos(b[0],b[1]+dy))
tunnel('(90,1960)','RESET')

# Address concatenation [KOP][CMT], connected directly to the existing micro-ROM.
group=['(170,560)','(170,650)','(220,560)','(160,560)','(160,650)']
for x in dc.findall('comp'):
    if x.get('loc') not in group:continue
    xx=deepcopy(x);px,py=p(x.get('loc'));xx.set('loc',pos(px+100,py+260));c.append(xx)
for w in dc.findall('wire'):
    a,b=p(w.get('from')),p(w.get('to'))
    if 160<=a[0]<=220 and 160<=b[0]<=220 and 560<=a[1]<=650 and 560<=b[1]<=650:
        wire(pos(a[0]+100,a[1]+260),pos(b[0]+100,b[1]+260))
wire('(320,820)','(350,820)');wire('(350,820)','(350,830)');wire('(350,830)','(400,830)')

# Verify that every original datapath component and wire above y=550 is identical.
for tag in ['comp','wire']:
    def upper(x):
        return p(x.get('loc'))[1]<=550 if tag=='comp' else max(p(x.get('from'))[1],p(x.get('to'))[1])<=550
    expected=[E.tostring(x) for x in original.findall(tag) if upper(x)]
    actual=[E.tostring(x) for x in c.findall(tag) if upper(x)]
    assert actual==expected,(tag,'upper datapath changed')
    print('Unchanged upper datapath:',tag,len(expected))
E.indent(t,space='  ')
t.write(BASE/'lab2_var10_from_lab1.circ',encoding='utf-8',xml_declaration=True)
print('Created lab2_var10_from_lab1.circ')
