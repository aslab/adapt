import numpy as np, pickle, io, os, sys
def write_dae(path, parts):
    """parts: list of (name, trimesh, rgb[0..1], specular)"""
    f=io.StringIO(); w=f.write
    w('<?xml version="1.0" encoding="utf-8"?>\n<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">\n')
    w('  <asset><contributor><authoring_tool>A1 model generator (ASLab UPM, from A1_V10_Cosmetic)</authoring_tool></contributor>'
      '<unit name="meter" meter="1"/><up_axis>Z_UP</up_axis></asset>\n')
    w('  <library_effects>\n')
    for n,_,c,s in parts:
        a=[x*0.55 for x in c]
        w(f'    <effect id="{n}-fx"><profile_COMMON><technique sid="common"><phong>'
          f'<emission><color>0 0 0 1</color></emission><ambient><color>{a[0]:.3f} {a[1]:.3f} {a[2]:.3f} 1</color></ambient>'
          f'<diffuse><color>{c[0]:.3f} {c[1]:.3f} {c[2]:.3f} 1</color></diffuse><specular><color>{s:.2f} {s:.2f} {s:.2f} 1</color></specular>'
          f'<shininess><float>40</float></shininess></phong></technique></profile_COMMON></effect>\n')
    w('  </library_effects>\n  <library_materials>\n')
    for n,_,_,_ in parts: w(f'    <material id="{n}-mat" name="{n}"><instance_effect url="#{n}-fx"/></material>\n')
    w('  </library_materials>\n  <library_geometries>\n')
    for n,m,_,_ in parts:
        V=m.vertices; N=m.vertex_normals; F=m.faces
        w(f'    <geometry id="{n}-geo" name="{n}"><mesh>\n')
        w(f'      <source id="{n}-pos"><float_array id="{n}-pos-a" count="{V.size}">')
        w(' '.join(f'{x:.4f}'.rstrip('0').rstrip('.') if x!=0 else '0' for x in V.ravel()))
        w(f'</float_array><technique_common><accessor source="#{n}-pos-a" count="{len(V)}" stride="3"><param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common></source>\n')
        w(f'      <source id="{n}-nrm"><float_array id="{n}-nrm-a" count="{N.size}">')
        w(' '.join(f'{x:.3f}' for x in N.ravel()))
        w(f'</float_array><technique_common><accessor source="#{n}-nrm-a" count="{len(N)}" stride="3"><param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common></source>\n')
        w(f'      <vertices id="{n}-vtx"><input semantic="POSITION" source="#{n}-pos"/><input semantic="NORMAL" source="#{n}-nrm"/></vertices>\n')
        w(f'      <triangles material="{n}-sym" count="{len(F)}"><input semantic="VERTEX" source="#{n}-vtx" offset="0"/><p>')
        w(' '.join(map(str,F.ravel())))
        w('</p></triangles>\n    </mesh></geometry>\n')
    w('  </library_geometries>\n  <library_visual_scenes><visual_scene id="Scene" name="Scene">\n')
    for n,_,_,_ in parts:
        w(f'    <node id="{n}" name="{n}"><instance_geometry url="#{n}-geo"><bind_material><technique_common>'
          f'<instance_material symbol="{n}-sym" target="#{n}-mat"/></technique_common></bind_material></instance_geometry></node>\n')
    w('  </visual_scene></library_visual_scenes>\n  <scene><instance_visual_scene url="#Scene"/></scene>\n</COLLADA>\n')
    open(path,'w').write(f.getvalue())
if __name__=='__main__':
    parts=pickle.load(open('parts.pkl','rb'))
    cols={'white':(0.925,0.933,0.941),'blue':(0.05,0.35,0.80),'blue_dark':(0.03,0.20,0.60)}
    out=[]
    for k,m in parts.items():
        m=m.copy(); m.merge_vertices(); out.append(('A1_'+k,m,cols[k],0.25))
    dst=sys.argv[1] if len(sys.argv)>1 else 'A1_body.dae'
    write_dae(dst,out)
    print(dst,round(os.path.getsize(dst)/1e6,1),'MB',[(p[0],len(p[1].faces)) for p in out])
