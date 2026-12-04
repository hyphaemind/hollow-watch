"""Window-local room assemblies and evaluated-mesh intrusion checks for the Fab kit."""
import math
import re
from statistics import median
from functools import lru_cache
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

# Recess extents measured on native meshes by tools/measure_openings.py (not board cells).
AP={('ground',0):(2.48,1.74,3.44,3.08),('ground',1):(2.019,1.64,2.36,3.28),('ground',2):(2.018,1.88,2.36,2.72),('first',0):(.999,1.78,1.28,1.96),('first',1):(1.,1.779,1.28,1.96),('roof',0):(1.76,2.,1.76,1.44)}
Y=Vector((0,1,0));Z=Vector((0,0,1)); X=Vector((1,0,0))
FACES=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
# vertex order x-major then y then z

def tree(o,dg=None):
 e=o.evaluated_get(dg or bpy.context.evaluated_depsgraph_get()); m=e.to_mesh()
 try:
  pts=[e.matrix_world@v.co for v in m.vertices]; return BVHTree.FromPolygons(pts,[tuple(p.vertices) for p in m.polygons]),pts
 finally: e.to_mesh_clear()

def mat(n,c,rough=.8,emit=0):
 if m:=bpy.data.materials.get(n):return m
 m=bpy.data.materials.new(n);m.use_nodes=True;b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=rough
 if emit:b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=emit
 return m

def box(a,n,pos,size,material):
 mesh=bpy.data.meshes.new(n);mesh.from_pydata([(x*size[0]/2,y*size[1]/2,z*size[2]/2) for x in (-1,1) for y in (-1,1) for z in (-1,1)],[],FACES);mesh.update();mesh.materials.append(material);o=bpy.data.objects.new(a.name+'_'+n,mesh);bpy.context.collection.objects.link(o);o.parent=a;o.location=pos;o['room_part']=n;return o

def build(pieces,name,lit_rows,dim):
 made=[]; count={};bpy.context.view_layer.update()
 for o in list(pieces):
  match=re.search(r'_(ground|first|roof)_(\d+)(?:\.\d+)?$',o.name)
  if not match:continue
  key=(match[1],int(match[2]));o['hw_skin']=True;o['hw_house']=name
  if key not in AP:continue
  row={'roof':'r0','first':'r1','ground':'r2'}[key[0]];i=count.get(row,0);count[row]=i+1
  x,z,w,h=AP[key]
  if row=='r0': x,z,w,h=1.755,1.81,1.04,1.18  # glazing, not the projecting stone hood and finial
  bounds=[o.matrix_world@Vector(p) for p in o.bound_box];xx=min(p.x for p in bounds)+x;zz=min(p.z for p in bounds)+z;front=min(p.y for p in bounds); t,_=tree(o)
  hits=[]
  for j in range(-4,5):
   for k in range(-4,5):
    p,n,_,_=t.ray_cast(Vector((xx+j*w/11,front-1,zz+k*h/11)),Y)
    if p is not None and n.dot(-Y)>.98:hits.append((p.y,n))
  if not hits:raise ValueError(f'No front-facing window frame triangles: {o.name}')
  depth=median(v[0] for v in hits); ns=[n for d,n in hits if abs(d-depth)<.065]; inward=-sum(ns,Vector()).normalized();right=inward.cross(Z).normalized();up=right.cross(inward).normalized();frame=Matrix((right,inward,up)).transposed().to_4x4();frame.translation=(xx,depth,zz)
  a=bpy.data.objects.new(f'{name}_{row}_{i}_opening',None);bpy.context.collection.objects.link(a);a.parent=o;a.matrix_parent_inverse=o.matrix_world.inverted();a.matrix_basis=frame;a['hw_opening']=1;a['house']=name;a['row']=row;a['width']=w;a['height']=h;a['surface_samples']=len(ns);a['selected_frame_depth_m']=depth-front;a.empty_display_size=.08;made.append(a)
  # The dormer has narrow cheeks; rays from above verify the outer roof, including
  # the curved shoulder, instead of assuming a vertical extrusion of the opening.
  W,H,near,far=(1.18,1.30,.12,.80) if row=='r0' else (w+.06,h-.10,max(.11,max(p.y for p in bounds)-depth+.055),1.3)
  if row=='r2' and key[1]==1:W=w-.08
  wall=mat('room umber plaster',(.21,.123,.065)); floor=mat('room walnut',(.073,.038,.018)); cloth=mat('room drape',(.105,.047,.023));side=1 if sum(map(ord,a.name))%2 else -1
  for n,pos,size,m in [('rear',(0,far,0),(W,.025,H),wall),('ceiling',(0,(far+near)/2,H/2),(W,far-near,.02),wall),('floor',(0,(far+near)/2,-H/2),(W,far-near,.02),floor),('left',(-W/2,(far+near)/2,0),(.018,far-near,H),wall),('right',(W/2,(far+near)/2,0),(.018,far-near,H),wall),('curtain',(side*.36*W,near+.07,.035*H),(.20*W,.024,.89*H),cloth),('cabinet',(-side*.20*W,far-.13,-.36*H),(.33*W,.14,.27*H),floor)]:made.append(box(a,n,pos,size,m))
  level=1 if row in lit_rows and i==0 else dim
  if name.startswith('fill_'):level=(.3 if row in lit_rows and i==0 else 0.)
  closed=key==('ground',1)
  if closed: made.append(box(a,'solid_door_backing',(0,near+.018,0),(W,.023,H),mat('door recessed wood',(.064,.034,.018))))
  ly=far-.14; lx=-side*.19*W;lz=-.12*H
  stem_low=-.225*H
  made.append(box(a,'lamp_stem',(lx,ly,(stem_low+lz)/2),(.014,.014,lz-stem_low),floor))
  # Pleated linen shade: translucent paper illuminated by the physical lamp behind it.
  m=mat('pleated linen lamp shade',(.65,.38,.15),.72,.65);vv=[];ff=[];N=32
  for height,rad in [(-.034,.099),(.071,.05)]:
   for j in range(N):
    angle=j*2*math.pi/N; radius=rad*(1 if j%2 else .95); vv.append((radius*math.cos(angle),radius*math.sin(angle),height))
  for j in range(N):ff.append((j,(j+1)%N,N+(j+1)%N,N+j))
  mesh=bpy.data.meshes.new('shade pleats');mesh.from_pydata(vv,[],ff);mesh.update();mesh.materials.append(m)
  shade=bpy.data.objects.new(a.name+'_shade',mesh);bpy.context.collection.objects.link(shade);shade.parent=a;shade.location=(lx,ly,lz);shade['room_part']='shade';made.append(shade)
  if not closed:
   glazing=bpy.data.materials.get('clear window glazing')
   if glazing is None:
    glazing=bpy.data.materials.new('clear window glazing');glazing.use_nodes=True; nt=glazing.node_tree; mix=nt.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=.018;clear=nt.nodes.new('ShaderNodeBsdfTransparent');gloss=nt.nodes.new('ShaderNodeBsdfGlossy');gloss.inputs['Roughness'].default_value=.18;nt.links.new(clear.outputs[0],mix.inputs[1]);nt.links.new(gloss.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface'])
   glass=box(a,'glazing',(0,near+.008,0),(min(w,W-.025),.002,min(h,H-.025)),glazing);glass['hw_glazing']=True;made.append(glass)
  ld=bpy.data.lights.new(a.name+'_2700K','POINT');ld.energy=(22 if row=='r0' else 58)*level*(.35 if closed else 1);ld.shadow_soft_size=.045
  if hasattr(ld,'use_temperature'):ld.use_temperature=True;ld.temperature=2700
  else:ld.color=(1,.46,.18)
  lamp=bpy.data.objects.new(ld.name,ld);bpy.context.collection.objects.link(lamp);lamp.parent=a;lamp.location=(lx,ly+.083,lz+.105);lamp['room_part']='lamp';made.append(lamp)
 return made

def audit(scene):
 bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();anchors=[o for o in scene.objects if o.get('hw_opening')];skins=[]
 for o in scene.objects:
  if o.type!='MESH' or o.hide_render or not(o.get('hw_skin') or re.search(r'_(party_[lr]|back|slab_\w+|trim_\d+)(?:\.\d+)?$',o.name)) or o.get('room_part'):continue
  b,pts=tree(o,dg);skins.append((o,b,tuple(min(v[j] for v in pts) for j in range(3)),tuple(max(v[j] for v in pts) for j in range(3))))
 index={o.name:b for o,b,*_ in skins};results={}
 for a in anchors:
  fails=[];samples=0;roof=a['row']=='r0'; t=index[a.parent.name];basis=a.matrix_world;inward=(basis.to_3x3()@Y).normalized();up=(basis.to_3x3()@Z).normalized();orig=basis.translation
  for o in a.children:
   if o.type=='MESH': b,pts=tree(o,dg)
   elif o.type=='LIGHT':
    # Enclose the spherical light source in its conservative world AABB for overlap.
    r=o.data.shadow_soft_size;c=o.matrix_world.translation;pts=[c+Vector((x*r,y*r,z*r)) for x in (-1,1) for y in (-1,1) for z in (-1,1)];b=BVHTree.FromPolygons(pts,FACES)
   else:continue
   lo=[min(v[j] for v in pts) for j in range(3)];hi=[max(v[j] for v in pts) for j in range(3)]
   for shell,tr,mn,mx in skins:
    if any(hi[j]<mn[j] or lo[j]>mx[j] for j in range(3)):continue
    if b.overlap(tr):fails.append([o.name,'surface intersection',shell.name])
   # A disconnected box wholly in front of the front triangle plane has no overlaps.
   if min((v-orig).dot(inward) for v in pts)<.012:fails.append([o.name,'street side of measured window frame'])
   if not roof:
    # Own party walls and back wall are meshes, not planes from the layout. A whole
    # room that slipped past one would never appear in a surface-overlap test.
    for suffix,axis in [('party_l',-basis.to_3x3().col[0]),('party_r',basis.to_3x3().col[0]),('back',inward)]:
     wall=index.get(a['house']+'_'+suffix)
     if wall is None or any(wall.ray_cast(p,axis,20)[0] is None for p in pts):
      fails.append([o.name,'outside measured house shell or missing boundary',suffix]);break
   if roof:
    for p in pts+[sum(pts,Vector())/len(pts)]:
     samples+=1; hit=t.ray_cast(p,up,12)[0]
     if hit is None:fails.append([o.name,'no actual overhead roof at sample']);break
  results[a.name]={'pass':not fails,'parent':a.parent.name,'tested_parts':len(a.children),'window_normal_samples':a['surface_samples'],'overhead_samples':samples,'issues':fails}
 return {'method':'Evaluated triangle BVH pairs; conservative point-light extent; street-side check from measured frame; upward containment samples for open mansard meshes. Not a watertight solid proof.','count':len(results),'passed':sum(r['pass'] for r in results.values()),'openings':results}
