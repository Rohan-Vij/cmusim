"""Review probe: faces of the E courtyard door band at the water table (read-only). blender -b blender/boss_house.blend --python <this>"""
import bpy, math
th=math.radians(29.4);C,S=math.cos(th),math.sin(th)
def G(x,y): return (x*C+y*S,-x*S+y*C)
for on in ("F_Wall_E_skin","F_Wall_E_detail","M_Walls"):
    o=bpy.data.objects[on];M=o.matrix_world;me=o.data
    for p in me.polygons:
        pts=[M@me.vertices[i].co for i in p.vertices]
        g=[G(q.x,q.y) for q in pts]
        vs=[a[1] for a in g];us=[a[0] for a in g];zs=[q.z for q in pts]
        if min(vs)>-588.5 and max(vs)<-585.0 and min(zs)<24.3 and max(zs)>23.7 and max(zs)-min(zs)<0.5:
            n=M.to_3x3()@p.normal
            print(on,me.materials[p.material_index].name,"u %.2f-%.2f v %.2f-%.2f z %.2f-%.2f n(%.2f,%.2f,%.2f)"%(min(us),max(us),min(vs),max(vs),min(zs),max(zs),*n))
