from pathlib import Path
from copy import deepcopy
import xml.etree.ElementTree as E
from fix_step_pc import fix_step_pc
BASE=Path(__file__).resolve().parents[1]
OUT=BASE/'ЛР2_вариант10_4части.circ'
t=E.parse(BASE/'lab2_var10_from_lab1.circ');r=t.getroot()
full=deepcopy(r.find("circuit[@name='lab2_from_lab1']"))
helpers=['alu_74381_lib','REG4_lib','ST_8_lib1','ST_4_lib2','part2_clock_ctrl']
for x in list(r.findall('circuit')):
    if x.get('name') not in helpers:r.remove(x)
def attr(x,k,v):
    a=x.find(f"a[@name='{k}']")
    if a is None:a=E.SubElement(x,'a',name=k)
    a.set('val',str(v))
def add(c,n,loc,lib='0',**kw):
    x=E.SubElement(c,'comp',name=n,loc=loc,lib=lib)
    for k,v in kw.items():attr(x,k,v)
    return x
def wire(c,a,b):E.SubElement(c,'wire',{'from':a,'to':b})
def remove_wire(c,a,b):
    for w in list(c.findall('wire')):
        if {w.get('from'),w.get('to')}=={a,b}:c.remove(w);return
    raise ValueError((a,b))
def note(c,x,y,txt,size=16):return add(c,'Text',f'({x},{y})','9',text=txt,font=f'Monospaced plain {size}',halign='left',valign='top')
def name(c,n):c.set('name',n);attr(c,'circuit',n)
def rom_contents(mem,width):return f'addr/data: 8 {width}\n'+'\n'.join(' '.join(f'{v:x}' for v in mem[i:i+16]) for i in range(0,256,16))+'\n'

# Fix: LD_PC must return low between consecutive JMPs and while CLK is low.
# A level permanently high on two adjacent JMPs cannot clock the PC twice.
full.remove(full.find("comp[@name='Tunnel'][@loc='(760,1100)']"))
remove_wire(full,'(760,1040)','(760,1100)')
wire(full,'(760,1040)','(760,1130)');wire(full,'(760,1130)','(850,1130)')
add(full,'Tunnel','(800,1170)',label='CLK',facing='east');wire(full,'(800,1170)','(850,1170)')
add(full,'AND Gate','(900,1150)','1',inputs=2);wire(full,'(900,1150)','(940,1150)')
add(full,'Tunnel','(940,1150)',label='LD_PC',facing='west')
# Tie unused CMT load/data inputs low; do not rely on floating input semantics.
full.remove(full.find("comp[@name='Tunnel'][@loc='(120,1470)']"))
remove_wire(full,'(120,1470)','(230,1470)')
add(full,'Constant','(180,1470)',value='0x0');wire(full,'(180,1470)','(230,1470)')
add(full,'Constant','(200,1500)',value='0x0');wire(full,'(200,1500)','(220,1500)')
wire(full,'(220,1490)','(220,1500)');wire(full,'(220,1500)','(220,1510)');wire(full,'(220,1510)','(220,1520)')
for y in [1490,1500,1510,1520]:wire(full,f'(220,{y})',f'(230,{y})')

parts=[]
# Part 1 is theoretical in the official instructions; provide an explicit overview.
c=E.Element('circuit',name='Part1_Architecture');attr(c,'circuit','Part1_Architecture');attr(c,'appearance','logisim_evolution')
note(c,50,40,'ЛР №2 · Вариант 10 · Часть 1. Архитектура',22)
note(c,50,100,'Теоретический лист: функциональная схема, не исполняемая модель.',16)
note(c,70,180,'[ СК / PC, 8 бит ]  ──адрес──>  [ ПЗУ программ 256 × 8 ]',19)
note(c,440,240,'Команда: [ КОП 7..4 ][ Data 3..0 ]',18)
note(c,70,320,'[ СМТ, 4 бита ] ──┐\n                 ├──> [ Адрес = (КОП << 4) | СМТ ]\n[ КОП, 4 бита ] ──┘',18)
note(c,70,450,'[ Адрес, 8 бит ] ──> [ MicroROM 256 × 16 ] ──> [ АЛУ + RegA / RegB / RegOUT ]',18)
note(c,70,530,'Data поступает в RegB непосредственно из ПЗУ программ.\nОбычная команда: 16 микротактов; СМТ изменяется по спаду CLK.\nСК увеличивается на 15-м микротакте по фронту CLK.',17)
note(c,70,650,'JMP: PC = Data × 2; СМТ = 0. Цели: 00, 02, …, 1E (16 адресов).\nLD_PC = бит15 MicroROM AND CLK; затем задержка НЕ–НЕ на такте СК.\nCR_CMT = CR OR LD_PC: останов шага команды учитывает переход.',17)
note(c,70,780,'Часть 2 — сборка и безопасный NOP.\nЧасть 3 — проверяемый стенд формата управляющего слова.\nЧасть 4 — готовый процессор с POST и циклической программой.',17)
parts.append(c)

c=deepcopy(full);name(c,'Part2_Hardware')
for rom in c.findall("comp[@name='ROM']"):
    prog=rom.find("a[@name='label']").get('val')=='ProgramROM'
    rom.find("a[@name='contents']").text=rom_contents([0 if prog else 6]*256,8 if prog else 16)
note(c,850,70,'Часть 2. Сборка процессора\nБезопасная прошивка: 0006\nProgramROM: только NOP\nСК делает +1 каждые 16 тактов.\nRegA, RegB, RegOUT сохраняются.',16)
parts.append(c)

# Part 3: an actual independently testable control-word decoder, not a duplicate CPU.
c=E.Element('circuit',name='Part3_ControlWord');attr(c,'circuit','Part3_ControlWord');attr(c,'appearance','logisim_evolution')
for x in full.findall('comp'):
    px,py=map(int,x.get('loc').strip('()').split(','))
    if x.get('name')=='ROM':continue
    if x.get('name')=='Splitter' and x.get('loc') not in ['(740,880)','(820,1040)']:continue
    if px>=740 and 600<=py<=1170:c.append(deepcopy(x))
for w in full.findall('wire'):
    def inside(s):x,y=map(int,s.strip('()').split(','));return x>=740 and 600<=y<=1170
    if inside(w.get('from')) and inside(w.get('to')):c.append(deepcopy(w))
for x in list(c.findall("comp[@name='Tunnel']")):
    label=x.find("a[@name='label']").get('val')
    if label!='CLK':c.remove(x)
topclk=c.find("comp[@name='Tunnel'][@loc='(770,610)']");topclk.set('loc','(770,580)');attr(topclk,'facing','south');wire(c,'(770,580)','(770,610)')
add(c,'Pin','(650,880)',width=16,label='UWORD',appearance='classic');wire(c,'(650,880)','(740,880)')
add(c,'Pin','(700,610)',label='CLK',appearance='classic');wire(c,'(700,610)','(770,610)')
for loc,source,label,width in [('(1380,680)','(1270,680)','LD_OUT',1),('(1380,740)','(1270,740)','LD_B',1),('(1380,800)','(1270,800)','LD_A',1),('(990,990)','(870,990)','Cn',1),('(990,1050)','(870,1050)','S',3),('(1030,1150)','(940,1150)','LD_PC',1)]:
    add(c,'Pin',loc,type='output',facing='west',width=width,label=label,appearance='classic');wire(c,source,loc)
note(c,50,40,'Часть 3. Формат 16-разрядного управляющего слова',22)
note(c,50,110,'15  LD_PC (прямой, стробируется CLK)\n14  S2       13  S1       12  S0\n11  RES      10  Cn        9  RES       8  RES\n 7  D3        6  D2        5  D1        4  D0\n 3  RES       2  !LD_A     1  !LD_B     0  LD_OUT',19)
note(c,50,300,'D3..D0 отключены; в прошивке равны 0. RES = 0.\nБезопасное слово: 0006. Активный ноль: !LD_A, !LD_B.\nИнверторов: LD_A — 5, LD_B — 5, LD_OUT — 4.\nCLK=0: все выходные стробы пассивны.\nCLK=1: наблюдать декодирование UWORD на выходах.',17)
note(c,50,460,'Примеры HEX: 0006 — покой; 0004 — B; 0002 — A;\n0007 — OUT; 3002 — ADD; 2402 — SUB; 8006 — JMP.',17)
parts.append(c)

c=deepcopy(full);name(c,'Part4_Program')
note(c,850,70,'Часть 4. Готовая программа\n00 POST    60\n01 NOP     00\n02 LOAD 0  10\n03 ADD 1   31\n04 OUT     70\n05 SUB 1   51\n06 OUT     70\n07 JMP 1   91\n\nPOST: F → E → D → 0\nЦикл: 1 → 0 → 1 → 0 …',17)
parts.append(c)
for c in parts:r.append(c)
# Show the four parts first, then only the reusable LR2 components.
ordered=parts+[r.find(f"circuit[@name='{n}']") for n in helpers]
for c in list(r.findall('circuit')):r.remove(c)
for c in ordered:r.append(c)
# Finish a command on its actual clocked completion pulse, including a gated JMP.
# The old RUN latch sampled CR too early to stop an early transition reliably.
ctrl=r.find("circuit[@name='part2_clock_ctrl']")
remove_wire(ctrl,'(200,290)','(370,290)')
wire(ctrl,'(210,250)','(210,400)');add(ctrl,'Tunnel','(210,400)',label='DONE',facing='north')
wire(ctrl,'(200,290)','(230,290)');wire(ctrl,'(230,290)','(230,430)');add(ctrl,'Tunnel','(230,430)',label='RST_RAW',facing='north')
wire(ctrl,'(260,350)','(260,470)');add(ctrl,'Tunnel','(260,470)',label='CLK_RAW',facing='north')
for y,label in [(450,'DONE'),(490,'CLK_RAW')]:
    add(ctrl,'Tunnel',f'(450,{y})',label=label,facing='east');wire(ctrl,f'(450,{y})',f'(500,{y})')
add(ctrl,'AND Gate','(550,470)','1',inputs=2)
wire(ctrl,'(550,470)','(600,470)')
add(ctrl,'Tunnel','(550,510)',label='RST_RAW',facing='east');wire(ctrl,'(550,510)','(600,510)')
add(ctrl,'OR Gate','(650,490)','1',inputs=2)
wire(ctrl,'(650,490)','(680,490)');add(ctrl,'Tunnel','(680,490)',label='RUN_RESET',facing='west')
wire(ctrl,'(370,290)','(370,400)');add(ctrl,'Tunnel','(370,400)',label='RUN_RESET',facing='north')
fix_step_pc(ctrl)
rename={'alu_74381_lib':'ALU74381','REG4_lib':'Register4','ST_8_lib1':'Counter8','ST_4_lib2':'Counter4','part2_clock_ctrl':'Clock_Control'}
for c in r.findall('circuit'):
    if c.get('name') in rename:name(c,rename[c.get('name')])
    for x in c.findall('comp'):
        if x.get('name') in rename:x.set('name',rename[x.get('name')])
r.find('main').set('name','Part4_Program')
E.indent(t,space='  ');t.write(OUT,encoding='utf-8',xml_declaration=True)
print(OUT)
