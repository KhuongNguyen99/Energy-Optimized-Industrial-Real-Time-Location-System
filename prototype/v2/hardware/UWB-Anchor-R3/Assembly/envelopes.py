"""Conceptual mechanical block models only. No antenna trace or IC geometry implied.
Run uv run --python 3.11 --with cadquery-ocp==7.8.1.1.post1 envelopes.py.
"""
from pathlib import Path
import json
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Pnt,gp_Ax2,gp_Dir
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString as TX
from OCP.XCAFDoc import XCAFDoc_DocumentTool,XCAFDoc_ColorType
from OCP.XCAFApp import XCAFApp_Application
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_Color, Quantity_TypeOfColor
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs,STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
S=Path(__file__).resolve().parent
pads=json.loads((S/'../design/pads.json').read_text())
silver=(.52,.57,.58);gold=(.76,.43,.085);dark=(.025,.029,.035);red=(.42,.017,.028);blue=(.025,.13,.27);green=(.022,.19,.085)
def build(ref):
    doc=TDocStd_Document(TX('Concept '+ref));app=XCAFApp_Application.GetApplication_s();app.NewDocument(TX('MDTV-XCAF'),doc)
    st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct=XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    def add(name,shape,color):
        lab=st.AddShape(shape,False);TDataStd_Name.Set_s(lab,TX(name))
        ct.SetColor(lab,Quantity_Color(*color,Quantity_TypeOfColor.Quantity_TOC_RGB),XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    def box(name,x,y,z,w,h,d,c):
        # M1 stack assumption: 8.51 mm socket + 2.54 mm male header insulator.
        # M2 has a separate, provisional 9 mm mated height.
        if ref=='M1':
            if name=='EXT socket':d+=2.05
            elif z>=9:z+=2.05
        # Re-use the local block definitions. Pin locations are in new R3 carrier coordinates.
        if name.startswith('Header '):
            u,v=(106-y-h,23-x-w) if ref=='M1' else (91-x-w,y-11.74)
        else:
            u,v=(x-4,8-y-h) if ref=='M1' else (111-x-w,y-11.74)
        add(name,BRepPrimAPI_MakeBox(gp_Pnt(u,v,z),w,h,d).Shape(),c)
    if ref=='M1':
        box('PoE ISO module envelope',4,8,9,28,98,1.6,blue)
        box('WROOM assembly',8.9,6,10.6,18.1,25.5,1.1,dark)
        box('WROOM shield',9.4,12.7,11.7,17.1,18,2.25,silver)
        box('Ethernet jack',12.9,91,10.6,16.8,18,13.7,silver)
        box('Jack opening marker',14,109,11.6,14.5,.12,10,dark)
        box('USB',2.7,67,10.6,8.3,7.7,3.6,silver)
        box('Ethernet PHY',16,51.5,10.6,6,6,1,dark)
        box('PoE stage envelope',11.5,77.2,10.6,13.2,12,7.7,dark)
        box('UEXT connector',11,38,10.6,14,6.5,8,dark)
        for x in (5.29,30.69):box('EXT socket',x-1.24,39.95,.05,2.48,25.4,8.95,dark)
    else:
        box('RF evaluation board estimated perimeter',38,9,9,100,54,1.6,red)
        box('Shield can envelope',110,22,10.6,26,28,3.6,silver)
        for x,y,n in [(75.44,60,8),(97.284,60,10),(75.44,11.74,6),(93.22,11.74,8)]:
            box('Socket',x-1.27,y-1.23,.05,n*2.54,2.46,8.95,dark)
        for y in (27,45):
            add('RF connector envelope',BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-27,y-11.74,13.7),gp_Dir(-1,0,0)),3.1,15).Shape(),gold)
        box('JL359 dual antenna region, geometry provisional',153,21,13.1,30,30,1.2,green)
        for x,y in [(78,25),(87,25),(78,40),(87,40)]:box('Power device region',x,y,10.6,4,4,.9,dark)
    for p in pads:
        if p['ref']==ref:
            box('Header pin '+p['pin'],p['x']-.31,p['y']-.31,-2.64,.62,.62,2.69,silver)
            box('Header tip '+p['pin'],p['x']-.31,p['y']-.31,10.6,.62,.62,.88,silver)
    writer=STEPCAFControl_Writer();writer.SetColorMode(True);writer.SetNameMode(True)
    assert writer.Transfer(doc,STEPControl_AsIs)
    path=S/(ref+'-concept.step')
    assert writer.Write(str(path))==IFSelect_RetDone
    reader=STEPControl_Reader();assert reader.ReadFile(str(path))==IFSelect_RetDone;reader.TransferRoots()
    b=Bnd_Box();BRepBndLib.AddOptimal_s(reader.OneShape(),b,False,False)
    print(ref,'local envelope',b.Get())
for ref in ['M1','M2']:build(ref)
