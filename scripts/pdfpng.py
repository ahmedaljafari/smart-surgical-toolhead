import sys,warnings
import pymupdf
p=pymupdf.open("build/sch.pdf")[0]; w,h=p.rect.width,p.rect.height
c=lambda a,b,d,e:pymupdf.Rect(a*w/594,b*h/420,d*w/594,e*h/420)
p.get_pixmap(matrix=pymupdf.Matrix(2.6,2.6),clip=c(10,10,210,295)).save("build/schL.png")
p.get_pixmap(matrix=pymupdf.Matrix(2.6,2.6),clip=c(203,10,410,295)).save("build/schR.png")
