import bench as b
from reportlab.pdfgen import canvas
b.c=canvas.Canvas('source/registration.pdf',pagesize=(792,612))
b.photo(0,0,390,330,7,320,1920,1050)
b.photo(400,0,390,330,2,350,1280,1460)
b.photo(0,342,390,270,7,480,2180,360)
b.photo(400,342,390,270,2,1240,1930,500)
b.c.showPage()
b.c.save()
