"""Adapt the final circuit of the supplied example without changing originals."""
from pathlib import Path
import xml.etree.ElementTree as E

BASE = Path(__file__).resolve().parents[1]
tree = E.parse(BASE / 'Образец вариант 14/lab2.circ')
root = tree.getroot()
for c in list(root.findall('circuit')):
    if c.get('name') in ('part1', 'part3'):
        root.remove(c)
c = root.find("circuit[@name='part4']")
c.set('name', 'lab2_var10')
c.find("a[@name='circuit']").set('val','lab2_var10')
root.find('main').set('name', 'lab2_var10')

def attr(comp, name, val):
    a = comp.find(f"a[@name='{name}']")
    if a is None: a = E.SubElement(comp, 'a', name=name)
    a.set('val', str(val))

def comp(name, loc, lib='0', **attrs):
    x = E.SubElement(c, 'comp', lib=lib, loc=loc, name=name)
    for k,v in attrs.items(): attr(x,k,v)
    return x

def wire(a,b):
    E.SubElement(c,'wire',{'from':a,'to':b})

def tunnel(loc,label,facing='east'):
    return comp('Tunnel',loc,label=label,facing=facing)

def remove_wire(a,b):
    for x in list(c.findall('wire')):
        if {x.get('from'),x.get('to')} == {a,b}: c.remove(x); return
    raise ValueError((a,b))

def read_rom(path):
    mem=[0]*256
    for line in path.read_text().splitlines()[1:]:
        if ':' not in line: continue
        a, words=line.split(':'); start=int(a,16)
        for i,w in enumerate(words.split()): mem[start+i]=int(w,16)
    return mem

micro=read_rom(BASE/'lab2_var10_micro_rom')
program=read_rom(BASE/'lab2_var10_prog_rom')
for x in c.findall("comp[@name='ROM']"):
    isprog=x.find("a[@name='label']") is not None
    mem=program if isprog else micro
    a=x.find("a[@name='contents']")
    a.text=f'addr/data: 8 {8 if isprog else 16}\n'+'\n'.join(' '.join(f'{v:x}' for v in mem[i:i+16]) for i in range(0,256,16))+'\n'
    attr(x,'label','ProgramROM' if isprog else 'MicroROM')

# Preserve the physical output routes, assign the variant-10 bit numbers.
sp=c.find("comp[@name='Splitter'][@loc='(580,610)']")
mapping={0:1,1:2,2:3,3:12,4:4,5:5,6:6,7:7,8:8,9:9,10:10,11:11,12:13,13:14,14:15,15:0}
for bit,branch in mapping.items(): attr(sp,f'bit{bit}',branch)

# Replace the old write-enable delay chains with delayed clock + raw enables.
def point(s):return tuple(map(int,s.strip('()').split(',')))
for x in list(c.findall('comp')):
    px,py=point(x.get('loc'))
    if (x.get('name')=='NOT Gate' and 650<=px<=860 and 530<=py<=650) or (x.get('name')=='AND Gate' and px==930):
        c.remove(x)
    elif x.get('name')=='Tunnel' and ((px==870 and py==470) or (px==950 and py in (510,570,630))):
        c.remove(x)
for x in list(c.findall('wire')):
    p,q=point(x.get('from')),point(x.get('to'))
    if all(600<=v[0]<=950 and 470<=v[1]<=650 for v in (p,q)):
        c.remove(x)
# decoder outputs: branch 1 = OUT, branch 2 = !B, branch 3 = !A
wire('(600,620)','(610,620)');wire('(610,590)','(610,620)')
for branch_y,x,target_y in [(630,650,530),(640,640,590)]:
    wire(f'(600,{branch_y})',f'({x},{branch_y})');wire(f'({x},{target_y})',f'({x},{branch_y})');wire(f'({x},{target_y})',f'(700,{target_y})')
wire('(600,650)','(700,650)')
for x in c.findall("comp[@name='Tunnel']"):
    a=x.find("a[@name='label']")
    if a.get('val')=='nLD_OUT': a.set('val','LD_OUT')
tunnel('(680,470)','CLK');wire('(680,470)','(700,470)')
comp('NOT Gate','(730,470)','1');wire('(730,470)','(740,470)')
comp('NOT Gate','(770,470)','1');wire('(770,470)','(800,470)')
tunnel('(800,470)','CLK_WRITE','west')
for y,raw,out,inv in [(510,'I_OUT','LD_OUT',False),(570,'nI_B','LD_B',True),(630,'nI_A','LD_A',True)]:
    if inv:
        wire(f'(700,{y+20})',f'(730,{y+20})');comp('NOT Gate',f'(760,{y+20})','1');wire(f'(760,{y+20})',f'(880,{y+20})')
    else: wire(f'(700,{y+20})',f'(880,{y+20})')
    tunnel(f'(830,{y-20})','CLK_WRITE');wire(f'(830,{y-20})',f'(880,{y-20})')
    comp('AND Gate',f'(930,{y})','1',inputs='2');wire(f'(930,{y})',f'(950,{y})');tunnel(f'(950,{y})',out,'west')

# Stop single-command stepping at JMP as well as at the normal carry.
remove_wire('(350,980)','(350,1150)');remove_wire('(350,1150)','(380,1150)')
tunnel('(320,980)','CR_RAW','west')
tunnel('(240,1150)','CR_RAW');wire('(240,1150)','(270,1150)')
tunnel('(240,1190)','LD_PC');wire('(240,1190)','(270,1190)')
comp('OR Gate','(320,1170)','1',inputs='2')
wire('(320,1170)','(360,1170)');wire('(360,1150)','(360,1170)');wire('(360,1150)','(380,1150)')

for x in c.findall("comp[@name='REG4_lib2']"):
    attr(x,'label',{'(330,80)':'RegA','(330,200)':'RegB','(610,80)':'RegOUT'}[x.get('loc')])
attr(c.find("comp[@name='Pin'][@loc='(280,1110)']"),'label','AUTO')
attr(c.find("comp[@name='Button'][@loc='(280,1070)']"),'label','STEP_PC')
attr(c.find("comp[@name='Button'][@loc='(310,1090)']"),'label','STEP_CMT')
for a in c.findall("a[@name='simulationFrequency']"):a.set('val','4.0')
E.indent(tree,space='  ')
tree.write(BASE/'lab2_var10.circ',encoding='utf-8',xml_declaration=True)
print('Created lab2_var10.circ')
