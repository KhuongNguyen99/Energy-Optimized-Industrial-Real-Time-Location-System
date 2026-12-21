"""Create both stack studies from the KiCad STEP. See BUILD.md for OCP."""
from pathlib import Path
import json
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString as TX
from OCP.XCAFDoc import XCAFDoc_DocumentTool,XCAFDoc_ColorType
from OCP.XCAFApp import XCAFApp_Application
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_Color, Quantity_TypeOfColor
from OCP.STEPCAFControl import STEPCAFControl_Reader,STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs,STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID
S=Path(__file__).resolve().parent
R=S.parent/'review'
source=R/'Tag-envelope.step'
def inspect(path):
    rd=STEPControl_Reader()
    assert rd.ReadFile(str(path))==IFSelect_RetDone
    assert rd.TransferRoots()
    shape=rd.OneShape()
    bounds=Bnd_Box()
    BRepBndLib.AddOptimal_s(shape,bounds,False,False)
    it=TopExp_Explorer(shape,TopAbs_SOLID)
    n=0
    while it.More():
        n+=1
        it.Next()
    return [round(a,5) for a in bounds.Get()], n
bbox,count=inspect(source)
assert bbox==[0.,0.,-1.635,22.8,32.43,4.195] and count>30,(bbox,count)
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
ref=STEPControl_Reader()
assert ref.ReadFile(str(source))==IFSelect_RetDone
assert ref.TransferRoots()
bare=ref.OneShape()
def sensor_space(tol_xy=0,toward_board=0):
    test=BRepPrimAPI_MakeBox(gp_Pnt(8.6-tol_xy,23.5-12.1-tol_xy,-2.55),4+2*tol_xy,3.4+2*tol_xy,1.35+toward_board).Shape()
    gap=BRepExtrema_DistShapeShape(bare,test)
    assert gap.IsDone()
    return round(gap.Value(),6)
clear=[sensor_space(),sensor_space(.25,.20)]
print('sensor to assembled board gaps mm',clear,flush=True)
assert min(clear)>.15,clear
report={'RT1_to_board_minimum_mm':{'nominal':clear[0],'expanded_xy_0p25_and_z_0p2':clear[1]}, 'board':{'bounds':bbox,'solids':count}}
for style,w,h in [('short',30.5,27.),('slim',27.,30.5)]:
    doc=TDocStd_Document(TX('R5 '+style))
    app=XCAFApp_Application.GetApplication_s()
    app.NewDocument(TX('MDTV-XCAF'),doc)
    r=STEPCAFControl_Reader()
    r.SetColorMode(True)
    r.SetNameMode(True)
    assert r.ReadFile(str(source))==IFSelect_RetDone
    assert r.Transfer(doc)
    st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct=XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    parts=[]
    def block(name,y,z,dx,dy,dz,color,cx=11.4):
        # y from upper edge of carrier, positive toward button. Z up from KiCad bottom.
        x=cx-dx/2
        assert y>=.8
        shape=BRepPrimAPI_MakeBox(gp_Pnt(x,23.5-y-dy,z),dx,dy,dz).Shape()
        lab=st.AddShape(shape,False)
        TDataStd_Name.Set_s(lab,TX(name))
        ct.SetColor(lab,Quantity_Color(*color,Quantity_TypeOfColor.Quantity_TOC_RGB),XCAFDoc_ColorType.XCAFDoc_ColorSurf)
        parts.append(dict(name=name,XYZ=[round(x,4),y,z],size=[dx,dy,dz]))
    block('ANT1 - NFC loop and backing allowance',1.95,4.35,15.,15.,.27,(.53,.175,.029))
    block('BAT1 - protected pack body limit',1.1,-7.85,25.5,24.,5.3,(.40,.45,.48))
    block('RT1 - insulated chip and flex allowance',8.7,-2.55,4.,3.4,1.35,(.91,.53,.06),10.6)
    block('RX1 - receiver and ferrite allowance',.8,-15.4,w,h,2.,(.011,.135,.14))
    # Slabs are separated along Z. The NTC lies against the pack.
    assert 4.35>bbox[5] and -2.55<bbox[2]
    assert -15.4+2+.8+4.75<=-7.85+1e-7
    wr=STEPCAFControl_Writer()
    wr.SetNameMode(True)
    wr.SetColorMode(True)
    assert wr.Transfer(doc,STEPControl_AsIs)
    out=R/('Tag-'+style+'-stack.step')
    assert wr.Write(str(out))==IFSelect_RetDone
    env,n=inspect(out)
    assert n==count+4,(n,count)
    dims=[round(env[i+3]-env[i],4) for i in range(3)]
    assert dims==[w,round(9.73+h,2),20.02],dims
    report[style]=dict(bounds=env,overall_mm=dims,solids=n,added_envelopes=parts)
    print(style,dims,n)
(S.parent/'checks/stack.json').write_text(json.dumps(report,indent=2))
