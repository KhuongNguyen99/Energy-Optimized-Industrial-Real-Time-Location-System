import numpy as np,json
src=np.array([(414,886),(1907,883),(1941,2750),(447,2779)],float)
dst=np.array([(43,0),(0,0),(0,54),(43,54)],float)
A=[];b=[]
for (x,y),(u,v) in zip(src,dst):
 A.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]]);b.extend([u,v])
H=np.r_[np.linalg.solve(A,b),1].reshape(3,3)
for name,p in [('negative upper',(1560.8,2396.8)),('positive lower',(1560.8,2486.0))]:
 a=H@np.r_[p,1];print(name,a[:2]/a[2])
