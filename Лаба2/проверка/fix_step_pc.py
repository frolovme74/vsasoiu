import xml.etree.ElementTree as ET
from pathlib import Path


def fix_step_pc(circuit):
    obsolete = {'(250,250)', '(270,210)', '(330,230)'}
    for component in list(circuit.findall('comp')):
        if component.get('loc') in obsolete:
            circuit.remove(component)
    obsolete_wires = {
        frozenset(pair) for pair in [
            ('(200,230)', '(220,230)'), ('(210,170)', '(210,190)'),
            ('(210,170)', '(410,170)'), ('(210,190)', '(220,190)'),
            ('(210,250)', '(220,250)'), ('(250,250)', '(280,250)'),
            ('(270,210)', '(280,210)'), ('(330,230)', '(340,230)'),
            ('(330,270)', '(330,350)'), ('(330,270)', '(340,270)'),
            ('(410,170)', '(410,230)'),
        ]
    }
    for wire in list(circuit.findall('wire')):
        if frozenset(wire.attrib.values()) in obsolete_wires:
            circuit.remove(wire)
    for loc, facing in [('(240,230)', 'west'), ('(290,270)', 'east')]:
        tunnel = ET.SubElement(circuit, 'comp', lib='0', loc=loc, name='Tunnel')
        ET.SubElement(tunnel, 'a', name='label', val='STEP_REQUEST')
        ET.SubElement(tunnel, 'a', name='facing', val=facing)
    constant = ET.SubElement(circuit, 'comp', lib='0', loc='(310,230)', name='Constant')
    ET.SubElement(constant, 'a', name='value', val='0x1')
    for start, end in [
        ('(200,230)', '(240,230)'), ('(290,270)', '(340,270)'),
        ('(310,230)', '(340,230)'),
    ]:
        ET.SubElement(circuit, 'wire', {'from': start, 'to': end})


if __name__ == '__main__':
    project = Path(__file__).resolve().parents[1] / 'ЛР2_вариант10_4части.circ'
    tree = ET.parse(project)
    fix_step_pc(tree.getroot().find("circuit[@name='Clock_Control']"))
    ET.indent(tree, space='  ')
    tree.write(project, encoding='utf-8', xml_declaration=True)
