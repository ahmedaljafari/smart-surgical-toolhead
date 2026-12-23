import json,sys
g=json.load(open("build/grid.json"))
for r in sys.argv[1:]: print(r,[(p["num"],p["net"].split("(")[0].lstrip("/"),round(p["x"],1),round(p["y"],1)) for p in g["pads"] if p["ref"]==r])
