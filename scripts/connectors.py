# run with KiCad's python: dumps connector pads (mm from board corner) and nets of the finished board
import pcbnew, json
b = pcbnew.LoadBoard('smart_surgical_toolhead/smart_surgical_toolhead.kicad_pcb'); bb = b.GetBoardEdgesBoundingBox()
out = {f.GetReference(): {p.GetNumber(): [p.GetNetname().lstrip('/'), (p.GetPosition().x-bb.GetX())/1e6, (p.GetPosition().y-bb.GetY())/1e6]
       for p in f.Pads() if p.GetNumber() not in ('', 'MP')} for f in b.GetFootprints() if f.GetReference() in ('J1','J2','J3','J4','J5')}
json.dump(out, open('build/connectors.json', 'w'), indent=1)
