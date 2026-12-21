import numpy as np,json
from pathlib import Path
out=Path('enclosures-M3-R03/work/terminals')
def homography(src,dst):
 A=[];b=[]
 for (x,y),(u,v) in zip(src,dst):
  A.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]]);b.extend([u,v])
 return np.r_[np.linalg.solve(A,b),1].reshape(3,3)
def project(H,p):
 a=H@np.r_[p,1];return (a[:2]/a[2]).tolist()
H=homography([(47,82),(637,86),(620,828),(43,803)],[(0,0),(13.5,0),(13.5,17.5),(0,17.5)])
V={}
for label,p in [('OUT_MINUS',(73,765)),('B_MINUS',(174,769)),('B_PLUS',(457,776)),('OUT_PLUS',(567,785))]:
 u,v=project(H,p);V[label]={'photo4_front_local_xy':[u,v],'installed_xvz_top':[36.7+13.5-u,47.2+17.5-v,5.17],'installed_xvz_underside':[36.7+13.5-u,47.2+17.5-v,3.6]}
res={
 'coordinate_frame':'All positions are installed x,v,z mm; CAD y=-v. R02 base bottom z=0.',
 '4410':{'transform':'x=41.15-EagleY; v=60.4-EagleX; z=3.6+STEPz',
 'JP4_BAT':{'xvz_top':[24.64,43.89,5.17],'xvz_underside':[24.64,43.89,3.6],'pad':'5','drill':1.0},
 'JP4_GND':{'xvz_top':[24.64,46.43,5.17],'xvz_underside':[24.64,46.43,3.6],'pad':'4','drill':1.0},
 'BATT_PLUS_socket_mouth_pin_axis':[32.625,37.896,8.27],
 'BATT_MINUS_socket_mouth_pin_axis':[30.625,37.896,8.27],
 'BATT_PLUS_plug_rear_pin_axis_proxy':[32.625,34.296,8.27],
 'BATT_MINUS_plug_rear_pin_axis_proxy':[30.625,34.296,8.27],
 'outward_direction_xvz':[0,-1,0]},
 '6091':{'transform':'x=25.1+EagleY; v=29.4+EagleX; z=3.6+STEPz',
 'BATT_PLUS_socket_mouth_pin_axis':[25.58,39.83,8.27],
 'BATT_MINUS_socket_mouth_pin_axis':[25.58,41.83,8.27],
 'LOAD_PLUS_socket_mouth_pin_axis':[25.58,48.72,8.27],
 'LOAD_MINUS_socket_mouth_pin_axis':[25.58,50.72,8.27],
 'BATT_PLUS_plug_rear_pin_axis_proxy':[21.98,39.83,8.27],
 'BATT_MINUS_plug_rear_pin_axis_proxy':[21.98,41.83,8.27],
 'LOAD_PLUS_plug_rear_pin_axis_proxy':[21.98,48.72,8.27],
 'LOAD_MINUS_plug_rear_pin_axis_proxy':[21.98,50.72,8.27],
 'outward_direction_xvz':[-1,0,0],
 'LOAD_PLUS_net_name':'5.0V in Eagle, not raw VBAT'},
 'J1':{'nominal_xy':{'negative_upper_round':[11.0,43.6],'positive_lower_square':[11.0,46.14]},
 'photo1_back_calibration':{'source_quad_pixels':[[414,886],[1907,883],[1941,2750],[447,2779]],'destination_front_xy':[[43,0],[0,0],[0,54],[43,54]],'negative_pixel':[1560.8,2396.8],'positive_pixel':[1560.8,2486.0],'negative_xy':[10.867845,43.618822],'positive_xy':[10.914408,46.187389]},
 'layout_screenshot_crosscheck':'Approximately x11.05,v43.55/46.08. Recommended nominal keeps 2.54 pitch; +/-0.25 mm positioning allowance, not supplier drawing tolerance.',
 'installed_z_underside_top':{'Tag-300':[16.2,17.88],'Anchor-800':[16.8,18.48],'Anchor-2200':[18.6,20.28]},
 'source_limit':'J1 not in community STEP; no J1 bore diameter verified.'},
 'V1008':{'orientation':'Component face rotated 180 degrees from photo4, so USB at +v bottom and originally right positive pads on installed left.',
 'photo_crop_origin_pixels':[890,1670],'photo_crop_board_quad_pixels':[[47,82],[637,86],[620,828],[43,803]],
 'assumed_board_width_length':[13.5,17.5], 'terminals':V,
 'uncertainty':'Approximate photo normalized to assumed board outline. Use +/-0.4 mm xy allowance. Two positive pads treated per requested map; OUT_PLUS outer and B_PLUS inner. Electrical continuity not measured.'},
 'PH_mating_notes':{'pitch_mm':2.0,'catalog_url':'https://www.jst-mfg.com/product/pdf/eng/ePH.pdf','plug_rear_extension_beyond_socket_mouth':3.6,'derivation':'Page2 SMT side-entry assembly 9.6 minus page4 header front body 6.0. Nominal JST family dimensions, mating housing not present in Adafruit STEP.',
 'z_limit':'8.27 is exact header contact centerline (STEP pin z4.42..4.92 + placement3.6), not an independently verified crimp-wire centerline. Crimp wire exits slightly lower in catalog sketch; height unspecified. Use explicit routing proxy, not exact cable exit claim.',
 'height_discrepancy':'Supplier STEP plastic4.8 abovePCB versus current JST catalog5.5 abovePCB. Source-model mismatch retained as uncertainty.'}}
(out/'terminal_coordinates.json').write_text(json.dumps(res,indent=2))
print(json.dumps(V,indent=2))
