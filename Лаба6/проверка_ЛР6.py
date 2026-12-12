"""Проверка HEX-листингов варианта 10 по модели системы команд К589.

Запуск: python проверка_ЛР6.py
Python 3.10 или новее. Таблицы кодов соответствуют справочнику кафедры ИУ5.
Модель охватывает только команды из приложенных листингов.
"""
from pathlib import Path


def load_hex(part):
    folder = Path(__file__).resolve().parent
    source, = folder.glob(f"ЛР6_часть{part}_*.hex.txt")
    ram = [0] * 256
    occupied = set()
    for line in source.read_text(encoding="utf-8-sig").splitlines():
        if not line or line.startswith("#"):
            continue
        start, values = line.split(":", 1)
        for address, byte in enumerate(bytes.fromhex(values), int(start, 16)):
            if not 0 <= address < 0xF2 or address in occupied:
                raise ValueError(f"Недопустимый адрес {address:02X} в {source.name}")
            occupied.add(address)
            ram[address] = byte
    return ram


class K589:
    """Only instructions used by these lab listings, with traceable RAM and ports."""
    def __init__(self,program,trg=0,stack_start=0xF5):
        self.ram=list(program)
        self.pc=self.ac=self.ra=self.carry=0
        self.sp=stack_start
        self.start_sp=stack_start
        self.ports=[0]*9
        self.trg=trg
        self.stopped=False
    def step(self):
        m=self.ram
        prev=self.pc
        opcode=m[prev]
        n=m[(prev+1)&255]
        alt=m[(prev+2)&255]
        ac=self.ac
        self.pc+=1
        match opcode:
            case 0xBF: self.ac=0
            case 0xCF:
                self.ac=(ac+n)&255
                self.carry=int(ac+n>255)
                self.pc+=1
            case 0x72: self.ac=ac^255
            case 0x7F:
                self.ac=(2*ac)&255
                self.carry=ac>>7
            case 0x4E:
                assert n==7
                self.ac=self.trg
                self.pc+=1
            case 0xA4:
                self.ports[n]=ac
                self.pc+=1
            case 0x0A: self.pc=n
            case 0x54: self.pc=n if self.carry else prev+2
            case 0x65:
                m[self.sp]=(prev+2)&255
                self.sp=(self.sp-1)&255
                self.pc=n
            case 0xA7:
                self.sp=(self.sp+1)&255
                self.pc=m[self.sp]
            case 0xA0: self.stopped=True
            case 0x9E:
                self.ra=n
                self.ac=m[n]
                self.pc+=1
            case 0x9F:
                self.ra=n
                m[n]=ac
                self.pc+=1
            case 0x92: self.pc=n if ac==0 else alt
            case 0x93:
                self.ac=ac>>1
                self.pc=alt if ac&1 else n
            case 0x4C: self.pc=n if ac&128 else alt
            case 0x20|0x30|0x33|0x39:
                pos={0x20:0xF7,0x30:0xF8,0x33:0xF9,0x39:0xFB}[opcode]
                self.pc=n if m[pos]&128 else alt
            case _ if 0xA8<=opcode<=0xAF: self.ac=m[0xF7+opcode-0xA8]
            case _ if 0x5A<=opcode<=0x61: m[0xF7+opcode-0x5A]=ac
            case _ if 0xB7<=opcode<=0xBE: m[0xF7+opcode-0xB7]=0
            case _ if 0xC7<=opcode<=0xCE:
                pos=0xF7+opcode-0xC7
                m[pos]=(m[pos]+1)&255
            case _ if 0x66<=opcode<=0x6D:
                pos=0xF7+opcode-0x66
                m[pos]=(m[pos]-1)&255
            case _ if 0x77<=opcode<=0x7E:
                pos=0xF7+opcode-0x77
                v=m[pos]+ac
                self.ac=m[pos]=v&255
                self.carry=int(v>255)
            case _ if 0x8A<=opcode<=0x91:
                self.pc=n if m[0xF7+opcode-0x8A]==0 else alt
            case _ if 0xE7<=opcode<=0xEF:
                self.ra=ac if opcode==0xEF else m[0xF7+opcode-0xE7]
                self.ac=m[self.ra]
            case _ if 0x95<=opcode<=0x9D:
                self.ra=ac if opcode==0x9D else m[0xF7+opcode-0x95]
                m[self.ra]=ac
            case _: raise ValueError(f'Unknown opcode {opcode:02X}, PC {prev:02X}')
        self.pc&=255
        m[0xF6]=self.sp
        m[0xFF]=self.ac
        return dict(prev=prev, cop=opcode, pc=self.pc, ac=self.ac, ra=self.ra, carry=self.carry,
                    sp=self.sp, ports=self.ports[:], buffer=m[0xF2:0xF7], ron=m[0xF7:0xFF])

def collect(machine,count=None, stop=None):
    trace=[]
    for _ in range(count or 800):
        t=machine.step()
        trace.append(t)
        if machine.stopped or (stop and stop(t)):
            return trace
    if count is None: raise RuntimeError('Instruction limit')
    return trace


def digits(data):
    return " ".join(f"{value:02X}" for value in data)


def main():
    io = K589(load_hex(2), trg=0x85)
    trace = collect(io, 10)
    assert trace[0]["ac"] == trace[1]["ports"][8] == 0x85
    assert trace[-1]["pc"] == 0
    assert [trace[-1]["ports"][p] for p in (1, 5, 0)] == [0x39, 0x89, 0x9E]
    io.trg = 0x43
    assert collect(io, 10)[-1]["ports"][8] == 0x43
    print("Часть 2 · DRG отслеживает TRG. DL01 = C. Коды тона и длительности: 89, 9E.")

    trace = collect(K589(load_hex(3)), 80)
    masks = [state["ports"][8] for state in trace if state["cop"] == 0xA4][:9]
    assert masks == [0x80, 0x40, 0x20, 0x10, 8, 4, 2, 1, 0x80]
    print(f"Часть 3 · последовательность DRG: {digits(masks)}")

    total = K589(load_hex(4))
    trace = collect(total)
    displays = [state for state in trace if state["cop"] == 0xA7]
    assert [(state["ron"][1], state["ron"][2]) for state in displays] == [
        (0, 100), (0, 120), (0, 220), (0, 240)
    ]
    assert [state["ports"][1:5] for state in displays] == [
        [0x66, 0x7D, 0, 0], [0x7F, 0x07, 0, 0],
        [0x39, 0x5E, 0, 0x79], [0x3F, 0x71, 0, 0x79]
    ]
    assert (total.ram[0xFD], total.ram[0xFA]) == (0x84, 0)
    print("Часть 4 · суммы: +100, +120, +220, +240. Показания: 64, 78, E DC, E F0.")

    packet = K589(load_hex(5), stack_start=0xF5)
    ret = []
    for _ in range(200):
        state = packet.step()
        if state["cop"] == 0xA7:
            ret.append(state)
            if len(ret) == 2:
                break
    assert [state["pc"] for state in ret] == [0x13, 0]
    assert ret[0]["buffer"] == [0xA1, 0xB2, 0xC3, 0x13, 0xF5]
    assert ret[1]["buffer"] == [0x28, 0x39, 0x4A, 0, 0xF5]
    assert ret[1]["ports"][4] == 0x5B and ret[1]["ports"][1] == 0
    print("Часть 5 · модель со стартовым SP = F5.")
    for index, state in enumerate(ret, 1):
        print(f"  Пакет {index}: PC после RET = {state['pc']:02X}, F2–F6 = {digits(state['buffer'])}")

    separated = K589(load_hex(5), stack_start=0xF1)
    trace = collect(separated)
    assert [state["pc"] for state in trace if state["cop"] == 0xA7] == [0x13, 0x25]
    assert separated.ports[1] == 0x39
    print("  При SP = F1: возвраты 13 и 25. На DL01 появляется C в обоих случаях.")
    print("Проверены четыре приложенных HEX-листинга.")


if __name__ == "__main__":
    main()
