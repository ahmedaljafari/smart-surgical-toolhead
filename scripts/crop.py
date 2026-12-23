import sys,pymupdf
n,x1,y1,x2,y2,o=sys.argv[1],*map(float,sys.argv[2:6]),sys.argv[6];k=72/25.4
p=pymupdf.open(f"build/{n}.pdf")[0]; ox,oy=(100,60) if p.rect.width>300 else (0,0)
p.get_pixmap(matrix=pymupdf.Matrix(18,18),clip=pymupdf.Rect((ox+x1)*k,(oy+y1)*k,(ox+x2)*k,(oy+y2)*k)).save(f"build/{o}.png")
