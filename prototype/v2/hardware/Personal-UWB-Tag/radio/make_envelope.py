"""Simplified nominal envelope; not a detailed or manufacturing module model."""
from pathlib import Path
import json
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.XCAFApp import XCAFApp_Application
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_Color, Quantity_TypeOfColor
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.IFSelect import IFSelect_RetDone

base=Path(__file__).resolve().parent
doc=TDocStd_Document(TCollection_ExtendedString('DWM3001C simplified envelope'))
app=XCAFApp_Application.GetApplication_s()
app.NewDocument(TCollection_ExtendedString('MDTV-XCAF'),doc)
st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
ct=XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
parts=[
 ('PCB main region - nominal 1mm thickness',(-9.565,-13.55,0),(19.13,17.77,1.0),(.05,.32,.14)),
 ('ANTENNA END - simplified region marker - no RF trace modeled',(-9.565,4.22,0),(19.13,9.33,1.0),(.16,.48,.24)),
 ('SHIELD ENVELOPE - solid visual block - not internal geometry',(-8.195,-12.20,1.0),(16.4,15.9,2.2),(.72,.74,.77)),
]
for name,position,size,color in parts:
 shape=BRepPrimAPI_MakeBox(gp_Pnt(*position),*size).Shape()
 label=st.AddShape(shape,False)
 TDataStd_Name.Set_s(label,TCollection_ExtendedString(name))
 ct.SetColor(label,Quantity_Color(*color,Quantity_TypeOfColor.Quantity_TOC_RGB),XCAFDoc_ColorType.XCAFDoc_ColorSurf)
writer=STEPCAFControl_Writer();writer.SetColorMode(True);writer.SetNameMode(True)
assert writer.Transfer(doc,STEPControl_AsIs)
path=base/'DWM3001C-envelope.step'
assert writer.Write(str(path))==IFSelect_RetDone
reader=STEPControl_Reader();assert reader.ReadFile(str(path))==IFSelect_RetDone;reader.TransferRoots()
b=Bnd_Box();BRepBndLib.AddOptimal_s(reader.OneShape(),b,False,False)
bounds=list(b.Get())
expected=[-9.565,-13.55,0,9.565,13.55,3.2]
assert all(abs(x-y)<1e-6 for x,y in zip(bounds,expected)),bounds
metadata={'model':'simplified nominal visual envelope, NOT production geometry','source':'Qorvo DWM3001C datasheet RevB May2022, Figure4 p17 and Figure5 boundary','origin':'XY body center, underside Z0; antenna +Y; top +Z','kicad_transform':{'offset_mm':[0,0,0],'rotation_deg':[0,0,0],'scale':[1,1,1]},'bbox_mm':bounds,'nominal_dimensions_mm':[19.13,27.10,3.2],'solids':[{'name':n,'origin_mm':p,'size_mm':s,'rgb':c} for n,p,s,c in parts],'verification':'STEP reread with OCP; exact bounding box within 1e-6 mm','limitations':['Shield modeled as solid rectangular envelope; not actual wall/radius/vent geometry','PCB has no castellations, copper, solder fillets or antenna trace','Green color split identifies nominal antenna no-ground region, not a separate physical PCB','Omitted small BLE antenna and hidden internal components; use datasheet overall envelope for clearance','Do not use volume or mass to predict weight']}
(base/'DWM3001C-envelope-provenance.json').write_text(json.dumps(metadata,indent=2)+'\n')
print(json.dumps(metadata,indent=2))
