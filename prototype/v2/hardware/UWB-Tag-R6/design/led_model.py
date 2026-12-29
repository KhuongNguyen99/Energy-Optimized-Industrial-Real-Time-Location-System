"""Nominal Vishay 80510 p.5 package clearance model. Top view, pin 1 at upper right."""
from pathlib import Path
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString as TX
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.XCAFApp import XCAFApp_Application
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_Color, Quantity_TypeOfColor
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
doc=TDocStd_Document(TX('VLMRGB1500'))
XCAFApp_Application.GetApplication_s().NewDocument(TX('MDTV-XCAF'),doc)
st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
ct=XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
def body(name,x,y,z,a,b,c,col):
    label=st.AddShape(BRepPrimAPI_MakeBox(gp_Pnt(x,y,z),a,b,c).Shape(),False)
    TDataStd_Name.Set_s(label,TX(name))
    ct.SetColor(label,Quantity_Color(*col,Quantity_TypeOfColor.Quantity_TOC_RGB),XCAFDoc_ColorType.XCAFDoc_ColorSurf)
# Simplified terminal thickness and opaque optical surface. No optical simulation.
for n,(x,y) in enumerate([(.2,.2),(.2,-.45),(-.45,-.45),(-.45,.2)],1):
    body(f'Pad {n}',x,y,0,.25,.25,.03,(.92,.69,.19))
body('PCB',-.5,-.5,.03,1,1,.25,(.04,.08,.065))
body('Lens',-.5,-.5,.28,1,1,.37,(.94,.94,.83))
writer=STEPCAFControl_Writer()
writer.SetColorMode(True)
writer.SetNameMode(True)
assert writer.Transfer(doc,STEPControl_AsIs)
assert writer.Write(str(Path(__file__).resolve().parents[1]/'KiCad/VLMRGB1500-envelope.step'))==IFSelect_RetDone

