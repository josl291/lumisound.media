"""python check_bolts.py <car> : measures every underside bolt against the plate above it. floating or buried bolts are listed"""
import sys; n=sys.argv[1]; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.argv = ['x']
import bpy, numpy as np, build
from mathutils import Vector
m,k=build.make(n); sc=bpy.context.scene; bpy.context.view_layer.update()
B=[o for o in bpy.data.objects if 'Bolts' in o.name]; 
for o in B: o.hide_viewport=True
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); bad=0; tot=0
for o in B:
    V=np.array([o.matrix_world@v.co for v in o.data.vertices]); key=np.unique(np.round(V[:,:2]/.03).astype(int),axis=0); seen=[]
    for v in V:
        if all(np.hypot(*(v[:2]-s[:2]))>.05 for s in seen): seen.append(v)
    for s in seen:
        g=V[np.hypot(V[:,0]-s[0],V[:,1]-s[1])<.045]; c=g.mean(0); top=g[:,2].max(); r=sc.ray_cast(dg,Vector((c[0],c[1],g[:,2].min()-.02)),Vector((0,0,1))); tot+=1
        gap=(r[1][2]-top) if r[0] else 9
        if gap>.006 or gap<-.012: bad+=1; print(n,o.name,'bolt at',np.round(c,3),'gap mm',round(gap*1000,1),'under',r[4].name if r[0] else None)
print(n,'bolts',tot,'floating or buried',bad)
