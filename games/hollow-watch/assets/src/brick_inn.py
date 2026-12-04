"""Offline architectural art pass. No runtime or settlement dependencies."""
# pyright: reportMissingImports=false
import argparse
from copy import deepcopy
import json
import math
import random
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

V = Vector
UP = V((0, 0, 1))


def rgb(code):
    v = [int(code[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c < .04045 else ((c + .055) / 1.055) ** 2.4 for c in v)


def material(name, shades, rough, scale, bump=.028, metal=0, grain=(1, 1, 1), glow: float=0):
    mat = bpy.data.materials.new('mat_' + name)
    mat.diffuse_color = (*rgb(shades[1]), 1)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = metal
    if glow:
        shader.inputs['Emission Color'].default_value = (*rgb(shades[1]), 1)
        shader.inputs['Emission Strength'].default_value = glow
    coord = nodes.new('ShaderNodeTexCoord')
    mapping = nodes.new('ShaderNodeVectorMath'); mapping.operation = 'MULTIPLY'
    mapping.inputs[1].default_value = grain
    links.new(coord.outputs['Object'], mapping.inputs[0])
    noise = nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 4
    links.new(mapping.outputs['Vector'], noise.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements.new(.50)
    for el, color in zip(ramp.color_ramp.elements, (shades[2], shades[1], shades[0])):
        el.color = (*rgb(color), 1)
    links.new(noise.outputs['Fac'], ramp.inputs[0]); links.new(ramp.outputs['Color'], shader.inputs['Base Color'])
    if bump:
        roughness = nodes.new('ShaderNodeMapRange')
        roughness.inputs['To Min'].default_value = rough * .65
        roughness.inputs['To Max'].default_value = min(1, rough * 1.22)
        links.new(noise.outputs['Fac'], roughness.inputs[0]); links.new(roughness.outputs[0], shader.inputs['Roughness'])
        detail = nodes.new('ShaderNodeBump'); detail.inputs['Distance'].default_value = bump*.38
        detail.inputs['Strength'].default_value = .20
        links.new(noise.outputs['Fac'], detail.inputs['Height']); links.new(detail.outputs[0], shader.inputs['Normal'])
    return mat


def weather(mat, stain, amount, stretch, spread=1.2):
    """Streaking follows the structure's vertical grain rather than individual brick IDs."""
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    shader=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    old=shader.inputs['Base Color'].links[0].from_socket
    tex=next(n for n in nodes if n.type=='TEX_COORD')
    anis=nodes.new('ShaderNodeVectorMath'); anis.operation='MULTIPLY'; anis.inputs[1].default_value=stretch
    noise=nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=spread
    noise.inputs['Roughness'].default_value=.69; noise.inputs['Detail'].default_value=4.5
    links.new(tex.outputs['Object'],anis.inputs[0]); links.new(anis.outputs['Vector'],noise.inputs['Vector'])
    mask=nodes.new('ShaderNodeMapRange'); mask.inputs['From Min'].default_value=.42
    mask.inputs['From Max'].default_value=.69; mask.inputs['To Max'].default_value=amount
    links.new(noise.outputs['Fac'],mask.inputs[0])
    mix=nodes.new('ShaderNodeMixRGB'); mix.label='Salt and rain streaks'
    mix.inputs[2].default_value=(*rgb(stain),1)
    links.new(mask.outputs[0],mix.inputs[0]); links.new(old,mix.inputs[1]); links.new(mix.outputs[0],shader.inputs['Base Color'])


def make_mesh(name, vertices, faces, mat, col, pivot=None):
    if pivot is not None:
        vertices = [V(v) - pivot for v in vertices]
    mesh = bpy.data.meshes.new(name); mesh.from_pydata(vertices, (), faces); mesh.update()
    obj = bpy.data.objects.new(name, mesh); col.objects.link(obj)
    if pivot is not None:
        obj.location = pivot
    if mat:
        mesh.materials.append(mat)
    return obj


class Batch:
    def __init__(self, collection):
        self.col, self.data = collection, {}

    def prism(self, group, mat, poly, depth, bevel: float=0):
        vertices, faces = self.data.setdefault((group, mat), ([], []))
        # Orient the visible cap away from the depth vector.
        if (poly[1] - poly[0]).cross(poly[2] - poly[0]).dot(depth) > 0:
            poly = poly[::-1]
        size, start = len(poly), len(vertices)
        if bevel:
            center = sum(poly, V((0, 0, 0))) / size
            inset = [p.lerp(center, min(.29, bevel / (p - center).length)) for p in poly]
            rings = (inset, [p + depth.normalized()*bevel for p in poly], [p+depth for p in poly])
        else:
            rings = (poly, [p+depth for p in poly])
        for ring in rings:
            vertices.extend(ring)
        faces.append(tuple(start + i for i in range(size)))
        for band in range(len(rings) - 1):
            a, b = start + band * size, start + (band + 1) * size
            faces.extend((a+(i+1)%size, a+i, b+i, b+(i+1)%size) for i in range(size))
        faces.append(tuple(start + (len(rings)-1)*size + i for i in reversed(range(size))))

    def box(self, group, mat, center, width, depth, height, x=V((1,0,0)), y=V((0,1,0)), bevel: float=0):
        top = center + UP*height/2
        points = [top + x*width*s/2 + y*depth*t/2 for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))]
        self.prism(group, mat, points, -UP*height, bevel)

    def flush(self):
        for (name, mat), (verts, faces) in self.data.items():
            make_mesh('geo_' + name + '_' + mat.name[4:], verts, faces, mat, self.col)


def new_collection(parent, name):
    col = bpy.data.collections.new(name); parent.children.link(col)
    return col


def light(col, name, kind, pos, target, color, power, size):
    data = bpy.data.lights.new(name, kind); data.color = rgb(color); data.energy = power
    if kind == 'AREA':
        data.shape, data.size = 'DISK', size
    elif kind == 'POINT':
        data.shadow_soft_size = size

    obj = bpy.data.objects.new(name, data); col.objects.link(obj); obj.location = pos
    if target is not None:
        obj.rotation_euler = (V(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()
    return obj


def empty(col, name, pos, forward=None):
    obj = bpy.data.objects.new(name, None); col.objects.link(obj); obj.location = pos
    obj.empty_display_type, obj.empty_display_size = 'PLAIN_AXES', .12
    if forward is not None:
        obj.rotation_euler = forward.to_track_quat('-Y', 'Z').to_euler()
    return obj


def cord(col, name, material, points, radius):
    curve=bpy.data.curves.new(name,'CURVE'); curve.dimensions='3D'
    curve.bevel_depth=radius; curve.bevel_resolution=1; curve.use_fill_caps=True
    spline=curve.splines.new('POLY'); spline.points.add(len(points)-1)
    for knot,p in zip(spline.points,points): knot.co=(*p,1)
    obj=bpy.data.objects.new(name,curve); col.objects.link(obj); curve.materials.append(material)


def engraving(col, name, text, mat, position, normal, size):
    data=bpy.data.curves.new(name,'FONT'); data.body=text
    data.align_x='CENTER'; data.align_y='CENTER'; data.size=size
    data.space_character=1.09; data.materials.append(mat)
    obj=bpy.data.objects.new(name,data); col.objects.link(obj)
    obj.location=position; obj.rotation_euler=normal.to_track_quat('Z','Y').to_euler()


def rect(l, b, r, t):
    return [(l,b), (r,b), (r,t), (l,t)]


def extent(pts):
    return min(u for u,v in pts), min(v for u,v in pts), max(u for u,v in pts), max(v for u,v in pts)


def metric_pose(pose):
    """Preserve the projection while fixing the architectural scale in portrait."""
    pose=deepcopy(pose)
    front=next(w for w in pose['walls'] if w['name']=='front')
    door=next(c for c in front['cells'] if c['id']=='cell_c2_r2')['corners']
    height=((door[0][2]-door[3][2])+(door[1][2]-door[2][2]))*.5
    scale=1.90/height
    eye=V(pose['camera']['position'])
    def world(p):
        return list(eye+(V(p)-eye)*scale)
    for wall in pose['walls']:
        for field in ('outer','verts'):
            wall[field]=[world(p) for p in wall[field]]
        for cell in wall['cells']:
            cell['corners']=[world(p) for p in cell['corners']]
    for key in ('target','path'):
        pose['camera'][key]=world(pose['camera'][key])
    return pose


def footing(batch, mats, walls, camera, optics):
    """Set street grade, front stoops, and side quay foundations from door sills."""
    front=next(w for w in walls if w['name']=='front')
    bottom=[V(p) for p in front['outer'][2:]]
    street_axis=(bottom[0]-bottom[1]).normalized()
    inward=street_axis.cross(UP)
    end=(bottom[0]+bottom[1])*.5
    if inward.dot(camera-end)<0:
        inward.negate()
    middle=next(c for c in front['cells'] if c['id']=='cell_c2_r2')['corners']
    threshold=(middle[2][2]+middle[3][2])*.5
    # A usable landing connects two consistent risers; the door itself stays at its authored aperture.
    risers, rise, tread, landing = 2, .15, .32, .58
    entrance_ground=threshold-risers*rise
    road_start=(camera-end).dot(inward)
    camera_cross=(camera-end).dot(street_axis)
    half_frustum=math.tan(math.radians(optics['verticalFov'])*.5)*optics['aspect']
    street_grade=min(.075,max(.034,(camera.z-1.60-entrance_ground)/road_start))
    def ground(point):
        return entrance_ground+max(0.,(point-end).dot(inward)-1.08)*street_grade
    def stone(name, mat, left, right, depth, back, height, thick):
        a,c=left+depth*back,right+depth*back
        points=[a,c,c+depth*height,a+depth*height]
        batch.prism(name,mat,points,-UP*thick,.014)
    probes=[]
    for cell in front['cells']:
        if cell['row']!=2:
            continue
        r,l=map(V,cell['corners'][2:])
        l,r=l-street_axis*.074,r+street_axis*.074
        # Two contiguous treads, with a flat, deeper top landing. Risers are never tapered.
        for j,(near,far) in enumerate(((landing,landing+tread),(0,landing))):
            z=threshold-rise*(1-j)
            aa,bb=l.copy(),r.copy(); aa.z=bb.z=z
            stone('entry_riser' if j==0 else 'entry_landing',mats['plinth'],aa,bb,inward,near,far-near-.004,z-entrance_ground+.095)
        aa,bb=l.copy(),r.copy(); aa.z=bb.z=entrance_ground
        stone('entry_apron',mats['plinth'],aa,bb,inward,landing+tread,.23,.13)
        center=(l+r)*.5
        probes.append((cell['id'], [center+inward*offset for offset in (landing+tread+.1,landing+tread*.50,landing*.45)]))
        # The lower block closes the stair to the cobbles, avoiding a floating cladding band.
        a,c=l+inward*(landing+tread),r+inward*(landing+tread)
        z=threshold-.222
        a.z=c.z=z
        for side in (a,c):
            top=side.copy(); top.z=threshold-.067
            flank=street_axis*(.11 if side is c else -.11)
            batch.prism('stoop_cheek',mats['plinth'],[top,top+flank,top+flank-inward*.58,top-inward*.58],-UP*.25,.015)
    for wall in walls:
        if wall['name']=='front':
            continue
        cell=next(c for c in wall['cells'] if c['row']==2)
        l,r=map(V,reversed(cell['corners'][2:]))
        deck_axis=r-l; deck_axis.z=0; deck_axis.normalize()
        facing=deck_axis.cross(UP)
        if facing.dot(camera-(l+r)*.5)<0:
            facing.negate()
        l-=deck_axis*.12; r+=deck_axis*.12
        # Service platforms are level and accessed from inside the warehouse.
        # Only the inn doors are the public access; do not stair-step across the central street.
        l.z=r.z=min(l.z,r.z)-.096
        depth=.40
        batch.prism('quay_cap',mats['plinth'],[l,r,r+facing*depth,l+facing*depth],-UP*.12,.012)
        count=max(6,round((r-l).length/.37))
        low=min(ground(l),ground(r))-.11
        for k in range(max(1,math.ceil((l.z-low)/.205))):
            top=l.z-.091-k*.205
            for j in range(-1,count):
                u0=max(0.,(j+.015+(k%2)*.5)/count); u1=min(1.,(j+.985+(k%2)*.5)/count)
                if u1-u0<.017:
                    continue
                p=l.lerp(r,u0)+facing*(depth-.037); q=l.lerp(r,u1)+facing*(depth-.037)
                p.z=q.z=top
                a,c=p.copy(),q.copy(); a.z=max(ground(a)-.08,top-.198); c.z=max(ground(c)-.08,top-.198)
                if min(p.z-a.z,q.z-c.z)>.025:
                    batch.prism('quay_retaining',mats['fieldstone'][(2*j+k)%len(mats['fieldstone'])],[a,c,q,p],-facing*.41,.012)
    # Real ground mesh with a sloping top; the camera heights do not define a visible floor seam.
    for s,t in ((-.42,1.08),(1.08,road_start+2.0)):
        a,c=end+inward*s,end+inward*t
        corners=[a-street_axis*13,a+street_axis*13,c+street_axis*13,c-street_axis*13]
        for p in corners:
            p.z=ground(p)-.010
        batch.prism('street_bed',mats['ground'],corners,-UP*.35)
    for row in range(round((road_start+2)/.29)):
        relative=(row+.53)*.29-.22
        for col in range(-18,19):
            rng=random.Random(124001+row*49+col)
            cross=.282*(col+.49*(row%2)+rng.uniform(-.12,.12))
            if abs(cross-camera_cross)>max(0,road_start-relative)*half_frustum+.89:
                continue
            # Keep an exposed mortar strip, not a row of tall pavers, around each threshold.
            if relative<1.14 and abs(cross)<(bottom[0]-bottom[1]).length*.49:
                continue
            center=end+inward*relative+street_axis*cross
            w,d=rng.uniform(.244,.277),rng.uniform(.248,.282)
            coords=[(-.37,-.50),(.37,-.47),(.50,-.18),(.44,.46),(-.38,.48),(-.50,.18)]
            poly=[center+street_axis*(w*u+rng.uniform(-.008,.008))+inward*(d*v+rng.uniform(-.008,.008)) for u,v in coords]
            lift=rng.uniform(-.005,.010)
            for p in poly:
                p.z=ground(p)+lift
            # Six-sided PBR setts are shallow. Replace extra bevel loops with a textured mortar bed outside the play area.
            batch.prism('setts',rng.choice(mats['setts']),poly,-UP*.039,.009 if row>6 and col%3==0 else 0)
    return ground, probes, {'front_door_height_m':round(middle[0][2]-middle[3][2],3), 'front_risers':risers,
                    'front_rise_m':rise, 'front_tread_m':tread,'front_landing_m':landing,
                    'street_grade':round(street_grade,3)}


def zone(index, pose, b, mats, camera_origin, rng, lights):
    name = pose['name']; outer = [V(v) for v in pose['outer']]
    origin = outer[3]; x = outer[2] - origin; x.z = 0; x.normalize()
    toward = x.cross(UP)
    if toward.dot(camera_origin - origin) < 0:
        toward.negate()
    local = lambda p: ((p-origin).dot(x), (p-origin).z)
    def point(xy, d: float=0):
        return origin + x*xy[0] + UP*xy[1] + toward*d
    outer2 = [local(p) for p in outer]
    _, low, wide, high = extent(outer2)
    skin = make_mesh('geo_' + name + '_shell', pose['verts'], [tuple(f) for f in pose['faces']], mats['mortar'], b.col)
    # The triangulator follows image-space winding, not Blender normals.
    if skin.data.polygons[0].normal.dot(toward) < 0:
        skin.data.flip_normals()
    solid = skin.modifiers.new('solid_masonry_back', 'SOLIDIFY'); solid.thickness = .17
    uv = skin.data.uv_layers.new(name='uv_material')
    lm = skin.data.uv_layers.new(name='uv_lightmap')
    for loop in skin.data.loops:
        u,v = local(skin.data.vertices[loop.vertex_index].co)
        uv.data[loop.index].uv = (u, v)
        lm.data[loop.index].uv = (.035 + index/3 + .265*u/wide, .10+.80*(v-low)/(high-low))
    skin.data.uv_layers.active = lm
    cells = []
    cuts = []
    for cell in pose['cells']:
        quad = [V(p) for p in cell['corners']]
        q = [local(p) for p in quad]
        cells.append((cell,q))
        c = extent(q); cuts.append((c[0]-.028, c[1]-.032, c[2]+.028, c[3]+.032))
    brick_mats = mats['brick'] if name != 'left' else mats['fieldstone']
    nominal, rise = ((.278,.112) if name != 'left' else (.44,.18))
    # Clip each brick course to the tapered facade, then subtract rectangular jamb safety bands.
    def span(z):
        def edge(top, bottom):
            return bottom[0] + (top[0]-bottom[0]) * min(1, max(0, (z-bottom[1])/(top[1]-bottom[1])))
        return edge(outer2[0],outer2[3]), edge(outer2[1],outer2[2])
    for row in range(math.ceil((high-low)/rise)):
        v = low + row*rise; top = v + rise - .011
        start, end = span(v + rise/2)
        if name != 'front':
            if (v < min(outer2[3][1], outer2[2][1]) or top > max(outer2[0][1], outer2[1][1])):
                continue
            for (u0,v0),(u1,v1) in [(outer2[3],outer2[2]),(outer2[0],outer2[1])]:
                if abs(v1-v0) < .001:
                    continue
                intercept = u0 + (u1-u0)*((v if (u0,v0)==outer2[3] else top)-v0)/(v1-v0)
                lower = (u0,v0)==outer2[3]
                if (v1 < v0) == lower:
                    start = max(start, intercept)
                else:
                    end = min(end, intercept)
        if top > high or end <= start:
            continue
        u = -nominal*(row%2)*.52
        while u < end:
            step = nominal*rng.uniform(.86,1.19); l,r = max(start,u)+.005, min(end,u+step)-.005; u += step
            runs = [(l,r)]
            for ca,cb,cc,cd in cuts:
                if v < cd and top > cb:
                    runs = [(a,z) for a,d in runs for a,z in ((a,min(d,ca)),(max(a,cc),d)) if z-a > .035]
            for a,c in runs:
                if c-a < .038:
                    continue
                bump = rng.uniform(.022,.049)
                p = [point((u0+rng.uniform(-.005,.005),h+rng.uniform(-.003,.003)),bump) for u0,h in rect(a,v,c,top)]
                b.prism(name+'_masonry', rng.choice(brick_mats), p, -toward*(bump+.008), .009)
    def beam(group, mat, a, c, width, thick, protrude=.09, bevel=.012):
        if math.dist(a,c) < .025:
            return
        du,dv = c[0]-a[0], c[1]-a[1]
        length = math.hypot(du,dv); u,v = -dv*width/(2*length),du*width/(2*length)
        ps = [(a[0]-u,a[1]-v),(c[0]-u,c[1]-v),(c[0]+u,c[1]+v),(a[0]+u,a[1]+v)]
        b.prism(group, mat, [point(p,protrude) for p in ps], -toward*thick, bevel)
    for f in (.045, .96):
        a = outer2[3] if f < .1 else outer2[0]
        c = outer2[2] if f < .1 else outer2[1]
        lift = .055 if f < .1 else -.12
        if name=='front' or f>.1:
            beam(name+'_courses',mats['plinth'],(a[0],a[1]+lift),(c[0],c[1]+lift),.14,.21,.14)
    centers = {}
    for cell,q in cells:
        ul,ur,lr,ll = q
        u,v = (sum(p[k] for p in q)/4 for k in range(2))
        l,bot,r,top = extent(q)
        ident = cell['id'][5:]; width = (r-l)*.89; height = top-bot
        centers[(cell['column'],cell['row'])] = point((u,v))
        back = 1.08 if cell['row']==2 else .94
        empty(b.col,cell['id'],point((u,v),-.13),toward)
        empty(b.col,'lamp_'+ident,point((u+(r-l)*.27,v+height*.28),-.64),toward)
        for j, (a,c) in enumerate(zip(q,q[1:]+q[:1])):
            if j%2:
                start,end = (tuple(i+(k-i)*f for i,k in zip(a,c)) for f in (.02,.98))
                beam(name+'_jamb',mats['oak'],start,end,.128,.225,.153)
            elif j==0 or cell['row']<2:
                beam(name+'_jamb',mats['trim'] if name=='front' else mats['oak'],a,c,.106,.18,.116)
            if name=='front' and j in (1,3):
                # Masonry quoin blocks interrupt the long wood jamb.
                for f in (.14,.72):
                    qa = (a[0]+(c[0]-a[0])*f,a[1]+(c[1]-a[1])*f)
                    qb = (qa[0]+(c[0]-a[0])*.13,qa[1]+(c[1]-a[1])*.13)
                    beam(name+'_quoin',mats['trim'],qa,qb,.22,.20,.19)
        if cell['row']<2:
            beam(name+'_dripstones',mats['plinth'],(ll[0]-.08,ll[1]-.066),(lr[0]+.08,lr[1]-.066),.088,.24,.195)
            if name=='front':
                for f in (.23,.76):
                    a = (ll[0]+(lr[0]-ll[0])*f,ll[1]+(lr[1]-ll[1])*f)
                    beam(name+'_corbels', mats['plinth'], a,(a[0],a[1]-.17),.112,.195,.153)
            # Set lintel details outside the opening so the sill and keystone frame the symbol.
            if name=='front':
                for k in range(7):
                    a=k/7; c=(k+1)/7-.014
                    def arch(s):
                        arc=math.sin(math.pi*s)
                        return (ul[0]+(ur[0]-ul[0])*s,ul[1]+(ur[1]-ul[1])*s+.112+arc*(.107 if cell['row']==0 else .048))
                    beam(name+'_segmental_lintel',mats['plinth'],arch(a),arch(c),.101,.25,.134)
                u1=(ul[0]+ur[0])*.5; z1=(ul[1]+ur[1])*.5
                beam(name+'_keystone',mats['trim'],(u1,z1+.149),(u1,z1+.292 if cell['row']==0 else z1+.242),.107,.22,.166)
            else:
                for f in (.18,.50,.82):
                    u1=ul[0]+(ur[0]-ul[0])*f; z1=ul[1]+(ur[1]-ul[1])*f
                    beam(name+'_tie_plate',mats['iron'],(u1-.045,z1+.134),(u1+.045,z1+.134),.051,.112,.145)
        # Room sides and back are physical depth, not a lit fill quad.
        cast_back = (point((u,v))-camera_origin).normalized()
        def deep(p, d):
            return point(p,-.03)+cast_back*d
        for a,c in zip(q,q[1:]+q[:1]):
            b.prism(name+'_reveals', mats['room'],[deep(a,0),deep(c,0),deep(c,back),deep(a,back)],
                    (point(c)-point(a)).cross(cast_back).normalized()*.032)
        b.prism(name+'_room_back', mats['room'] if name=='front' else mats['warehouse_dark'],
                [deep(p,back) for p in q], cast_back*.078)
        # Independent hinge leaf, open against the near jamb; grain runs vertically.
        left = (cell['column'] != 4 and cell['column'] % 2 == 0)
        hinge_top,hinge_bottom = (ul,ll) if left else (ur,lr)
        hinge = point(hinge_bottom,.145) + x*(-.072 if left else .072)
        radial=camera_origin-hinge; radial.z=0; radial.normalize()
        swing = radial*.96 + x*(.10 if left else -.10)
        rise3 = point(hinge_top,.145)-point(hinge_bottom,.145)
        leaf_w = min(.67 if cell['row']!=2 else .91,width*(.45 if cell['row']!=2 else .68))
        leaf = Batch(b.col)
        end=swing*leaf_w; cap=rise3*.94
        leaf.prism('leaf',mats['oak'],[hinge,hinge+end,hinge+end+cap,hinge+cap],
                   -(swing.cross(UP)).normalized()*.045,.007)
        vv,ff = next(iter(leaf.data.values()))
        door=make_mesh('geo_leaf_'+ident,vv,ff,mats['oak'],b.col,hinge)
        uv=door.data.uv_layers.new(name='uv_material')
        for face in door.data.polygons:
            loop_ids = list(face.loop_indices)
            points = [door.data.vertices[door.data.loops[i].vertex_index].co for i in loop_ids]
            a=(points[1]-points[0]).normalized(); z=face.normal.cross(a)
            projected=[(p.dot(a),p.dot(z)) for p in points]
            lo,bot,hi,top=extent(projected)
            for i,(tu,tv) in zip(loop_ids,projected):
                uv.data[i].uv=((face.index%4+.09+.82*(tu-lo)/(hi-lo))/4,
                               (face.index//4+.09+.82*(tv-bot)/(top-bot))/3)
        for pivot_height in (.22,.77):
            at=hinge+rise3*pivot_height-toward*.065+swing*.027
            b.box(name+'_hinge',mats['iron'],at,.157,.22,.113,x,toward,.012)
        wall_side = (-1 if left else 1)
        room_floor = (ll[1]+lr[1])*.5
        b.box(name+'_crate',mats['oak'],deep((u+wall_side*width*.27,room_floor+.20),back-.19),.32,.21,.34,x,toward,.024)
        b.box(name+'_interior_shelf',mats['oak'],deep((u,v+height*.21),back-.13),width*.65,.16,.055,x,toward,.008)
        b.box(name+'_interior_tin',mats['iron'],deep((u-wall_side*width*.27,v+height*.21+.105),back-.14),.10,.09,.16,x,toward,.009)
        if cell['row']<2:
            # Recessed curtain folds and peeling sash wood rim the windows without crossing the symbol.
            near,lift=(.17, .10)
            for a in range(7):
                frac=a/7
                uu=u+wall_side*(r-l)*(.35+.103*frac)
                height_fold=height*(.68+.16*frac)
                pp=deep((uu,v+height*.41-height_fold*.5),back-near-(.021 if a%2 else 0))
                b.box(name+'_room_curtain',mats['canvas'] if (cell['column']+cell['row'])%2 else mats['ship_red'],
                    pp,.038+(r-l)*.01,.028,height_fold,x,toward,.009)
            if cell['column']%2==0:
                b.box(name+'_room_sill_case',mats['oak'],deep((u-wall_side*width*.38,room_floor+lift),back-.28),.29,.19,.19,x,toward,.013)
        elif name=='front':
            for slope in (-1,1):
                x_sill=u+slope*(r-l)*.43
                b.box('entry_inner_stop',mats['petrol'],deep((x_sill,room_floor+height*.44),.31),.083,.071,height*.9,x,toward,.010)
        lamp_at=deep((u+wall_side*width*.23,v+height*.28),back-.29)
        b.box(name+'_interior_fixture',mats['iron'],lamp_at+UP*.082,.13,.14,.034,x,toward,.008)
        # A static model and anchor are always present; the lit props are render-only cues.
        if (cell['column'],cell['row']) in {(0,0),(1,1),(2,0),(2,2),(3,1),(4,2)}:
            b.box(name+'_interior_bulb',mats['room_glow'],lamp_at,.074,.07,.128,x,toward,.011)
            light(lights,'room_preview_'+ident,'POINT',lamp_at-cast_back*.095,None,
                  'ffb26c',23 if cell['column'] in (1,2,3) else 10,.115)
    if name == 'front':
        roof_y = max(outer2[0][1],outer2[1][1])
        a = (-.30,roof_y+.045); c = (wide+.32,roof_y+.045)
        for off,h,d in [(0,.135,.20),(.13,.085,.25),(.205,.053,.34)]:
            beam('eaves',mats['tar'],(a[0],a[1]+off),(c[0],c[1]+off),h,.32,d)
        # Asymmetric slate roof with rows of overlapping shingle faces.
        pitch = 1.12
        for row in range(8):
            f = row/8; nf=(row+1)/8
            for i in range(29):
                x0 = -.30+(wide+.59)*(i-(row%2)*.34)/29
                x1 = min(wide+.34,x0+(wide+.59)/29-.013)
                if x1 <= x0:
                    continue
                separate=.042*math.sin(x0*1.4)
                p = [point((u,roof_y+.20+pitch*t+separate+rng.uniform(-.014,.014)),.33-t*2.15)
                     for u,t in ((x0,f),(x1,f),(x1,nf+.028),(x0,nf+.028))]
                b.prism('slates',rng.choice(mats['slate']),p,-UP*.038,.009)
        for s,h,d in ((.18,.87,-1.58),(.79,1.08,-2.38)):
            u=wide*s
            b.box('chimney',rng.choice(mats['brick']),point((u,roof_y+pitch+h*.09),d),.38,.41,h,x,toward,.026)
            for off,w,size in ((.51,.49,.11),(.59,.42,.061)):
                b.box('chimney_cap',mats['plinth'],point((u,roof_y+pitch+h*off),d),w,w+.025,size,x,toward,.011)
        # A small roof dormer and an inn fascia break the stack of identical storeys.
        u=wide*.48; base=roof_y+.52
        dormer=[point(q,-.78) for q in [(u-.43,base),(u+.43,base),(u+.43,base+.39),(u+.03,base+.74),(u-.43,base+.39)]]
        b.prism('dormer',mats['tar'],dormer,-toward*.56,.014)
        for a,c in [((u-.54,base+.37),(u+.03,base+.81)),((u+.03,base+.81),(u+.53,base+.37))]:
            beam('dormer_rake',mats['slate'][0],a,c,.065,.71,-.67,.009)
        b.box('dormer_shutter',mats['oak'],point((u,base+.28),-.749),.29,.054,.34,x,toward,.012)
        lintel=max(max(h for _,h in q) for cell,q in cells if cell['row']==2)
        above=min(min(h for _,h in q) for cell,q in cells if cell['row']==1)
        fascia=(lintel+above)*.50
        beam('ground_floor_fascia',mats['tar'],(.04,fascia),(wide-.04,fascia),.21,.25,.165)
        for offset in (-.100,.100):
            beam('fascia_edge',mats['oak'],(.03,fascia+offset),(wide-.03,fascia+offset),.045,.27,.204)
        data=bpy.data.curves.new('inn_fascia_lettering','FONT')
        data.body='THE SALT LANTERN'; data.align_x='CENTER'; data.align_y='CENTER'; data.size=.149
        data.space_character=1.15; data.extrude=.0006; data.materials.append(mats['sign'])
        sign=bpy.data.objects.new('geo_inn_fascia_lettering',data); b.col.objects.link(sign)
        sign.location=point((wide*.50,fascia),.169); sign.rotation_euler=toward.to_track_quat('Z','Y').to_euler()
        for p in (.055,.945):
            u=wide*p
            beam('drain_pipe',mats['iron'],(u,roof_y+.13),(u-.039,low+.20),.058,.095,.22,.012)
        # Smaller corbels, a corroded fascia and black rain spatters divide the inn into readable stories.
        for u in (.21,wide*.23,wide*.77,wide-.21):
            beam('fascia_corbel',mats['plinth'],(u,fascia-.071),(u-.008,fascia-.245),.102,.21,.207,.015)
    return skin, centers, (origin,x,toward,wide)


def setup_scene(mode, pose):
    scene = bpy.context.scene if mode=='16x9' else bpy.data.scenes.new('portrait')
    scene.name = 'brick_inn_' + ('landscape' if mode=='16x9' else 'portrait')
    scene.unit_settings.system='METRIC'
    scene.render.engine='CYCLES'; scene.cycles.samples=30; scene.cycles.use_denoising=True
    scene.cycles.max_bounces=6; scene.cycles.volume_bounces=0
    scene.render.resolution_x,scene.render.resolution_y = (1152,648) if mode=='16x9' else (540,960)
    scene.render.resolution_percentage=100; scene.view_settings.view_transform='AgX'; scene.view_settings.exposure=-.06
    world = bpy.data.worlds.new(scene.name+'_world'); scene.world=world
    bg = next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs['Color'].default_value=(*rgb('18373d'),1); bg.inputs['Strength'].default_value=.22
    comp=bpy.data.node_groups.new('harbor_optics','CompositorNodeTree')
    scene.compositing_node_group=comp
    comp.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    layers=comp.nodes.new('CompositorNodeRLayers'); layers.scene=scene
    glare=comp.nodes.new('CompositorNodeGlare'); glare.inputs['Type'].default_value='Fog Glow'
    glare.inputs['Threshold'].default_value=2.9; glare.inputs['Strength'].default_value=.31
    glare.inputs['Size'].default_value=.55
    output=comp.nodes.new('NodeGroupOutput')
    comp.links.new(layers.outputs['Image'],glare.inputs['Image']); comp.links.new(glare.outputs['Image'],output.inputs['Image'])
    cam_spec=pose['camera']; pos=V(cam_spec['position']); target=V(cam_spec['target']); forward=(target-pos).normalized()
    art = new_collection(scene.collection,'brick_inn_art'); lights = new_collection(scene.collection,'brick_inn_lighting'); rig = new_collection(scene.collection,'brick_inn_layout')
    data=bpy.data.cameras.new(cam_spec['name']); data.sensor_fit='VERTICAL'
    data.lens=data.sensor_height/(2*math.tan(math.radians(cam_spec['verticalFov'])/2))
    cam=bpy.data.objects.new(cam_spec['name'],data); rig.objects.link(cam)
    cam.location,cam.rotation_euler=pos,forward.to_track_quat('-Z','Y').to_euler(); scene.camera=cam
    empty(rig,'cam_path_in',V(cam_spec['path']))
    return scene,art,lights,rig,pos


def service_frontage(batch, mats, lights, p0, p1, rise, left, street_z, rng):
    """A shuttered chandlery and net loft give both sides scale and identifiable uses."""
    width=(p1-p0).length; axis=(p1-p0).normalized()
    face=axis.cross(UP)
    if face.y>0: face=-face
    def pos(u,z,d=0.): return p0+axis*u+UP*z+face*d
    quayside='SALT & ROPE' if left else 'NET LOFT'
    base=mats['petrol'] if left else mats['ship_red']
    fill=mats['oak'] if left else mats['fieldstone'][1]
    sill=.27
    for side in (.086,width-.075):
        at=pos(side,rise*.50,.089)
        batch.box('side_structural_post',fill,at,.16,.17,rise,axis,face,.029)
    for z,w in ((sill,.175),(rise*.54,.154),(rise-.09,.133)):
        batch.box('side_crossbeam',base,pos(width*.5,z,.102),width+.04,.24,w,axis,face,.017)
    mid=width*(.56 if left else .43)
    door_h=min(1.78,rise*.57)
    doorway=min(.94,width*.48)
    for i in range(8):
        z=(i%4)*door_h*.248+sill+.109
        u=mid+(-.25 if i<4 else .25)*doorway
        batch.box('service_door_panels',base,pos(u,z,.235),doorway*.48,.11,door_h*.23,axis,face,.02)
    for side in (-.53,.53):
        batch.box('service_door_posts',mats['tar'],pos(mid+side*doorway,sill+door_h*.49,.213),.143,.23,door_h+.04,axis,face,.014)
    for z in (sill+.05,sill+door_h):
        batch.box('service_frame_header',mats['tar'],pos(mid,z,.245),doorway+.23,.25,.118,axis,face,.010)
    batch.box('service_door_handle',mats['iron'],pos(mid+.052,sill+door_h*.47,.312),.044,.071,.102,axis,face,.009)
    # Dark folding awning; fabric folds project in true depth and are off the reels.
    h=sill+door_h+.14; span=min(1.43,width*.73); stretch=.59 if left else .40
    for i in range(11):
        a=mid-span*.5+span*i/11; b=a+span/11
        drop=-.118+(.021 if i%2 else -.013)
        z=.038 if i%2 else .027
        batch.prism('rain_awning',mats['canvas'] if left else mats['tar'],
                    [pos(a,h+z,.13),pos(b,h,.13),pos(b,h+drop,.13+stretch),pos(a,h+drop+z,.13+stretch)],-UP*.042,.008)
    batch.box('awning_front_rail',mats['tar'],pos(mid,h-.142,.13+stretch),span+.035,.045,.067,axis,face,.01)
    bracket_h=min(rise*.77,h+.65)
    batch.box('quay_fascia',mats['tar'],pos(mid,bracket_h,.139),span+.12,.13,.247,axis,face,.017)
    engraving(batch.col,'geo_quay_fascia',quayside,mats['sign'],pos(mid,bracket_h,.209),face,.12)
    if left:
        lantern=pos(mid-.44,h-.36,.39)
        batch.box('chandlery_glass',mats['room_glow'],lantern,.127,.105,.187,axis,face,.015)
        batch.box('chandlery_cap',mats['iron'],lantern+UP*.106,.174,.144,.033,axis,face,.011)
        light(lights,'chandlery_warm','POINT',lantern+face*.09,None,'ffa655',28,.115)
    for i in range(3):
        u=width*(.14+.10*i) if not left else width*(.62+.12*i)
        at=pos(u,.22,.37); at.z=street_z(at)+rng.uniform(.13,.25)
        batch.box('quay_packing_case',fill,at,rng.uniform(.25,.37),.26,.34,axis,face,.018)


def painted_puddles_and_fire(batch, mats, scene, lights, pose, street_z, rng):
    cam=scene.camera; origin=cam.location
    for u,v,z_aim,span in ((.30,.86,.002,.72),(.51,.89,.002,.57),(.68,.85,.003,.68),(.62,.79,.003,.36)):
        h=math.tan(math.radians(pose['camera']['verticalFov'])*.5)
        ray=cam.rotation_euler.to_quaternion() @ V(((u*2-1)*pose['camera']['aspect']*h,(1-v*2)*h,-1))
        p=origin+ray*5
        for _ in range(5):
            p=origin+ray*((street_z(p)-origin.z)/ray.z)
        p.z=street_z(p)+z_aim
        poly=[p+V((math.cos(i*math.tau/13)*span*rng.uniform(.53,1.),math.sin(i*math.tau/13)*span*.47*rng.uniform(.72,1.14),0)) for i in range(13)]
        for pt in poly: pt.z=street_z(pt)+z_aim
        # Puddles sit below the highs of the setts, so highlights break at exposed stone.
        batch.prism('puddle_slick',mats['puddle'],poly,-UP*.009)
    h=math.tan(math.radians(pose['camera']['verticalFov'])*.5)
    u,v=(.871,.895) if pose['camera']['aspect']>1 else (.839,.840)
    ray=cam.rotation_euler.to_quaternion() @ V(((u*2-1)*pose['camera']['aspect']*h,(1-v*2)*h,-1))
    at=origin+ray*3.3
    for _ in range(6):
        at=origin+ray*((street_z(at)-origin.z)/ray.z)
    at.z=street_z(at)
    def ring(z,r): return [at+V((math.cos(i*math.tau/12)*r,math.sin(i*math.tau/12)*r,z)) for i in range(12)]
    for z,r,th in ((.19,.135,.041),(.54,.19,.033)):
        cap=ring(z,r); inner=ring(z,r-.019)
        for i in range(12):
            j=(i+1)%12
            batch.prism('brazier_basket',mats['iron'],[cap[i],cap[j],inner[j],inner[i]],-UP*th,.004)
    for lo,hi in zip(ring(.19,.14),ring(.54,.183)):
        along=(hi-lo).normalized(); axis=along.cross(UP).normalized()*.009
        batch.prism('brazier_straps',mats['iron'],[lo-axis,lo+axis,hi+axis,hi-axis],along.cross(axis).normalized()*.013,.004)
    for leg in ring(.105,.13)[::4]:
        batch.box('brazier_legs',mats['iron'],leg,.022,.034,.211,bevel=.005)
    for i in range(21):
        a=i*2.4; r=rng.uniform(.014,.123); z=rng.uniform(.409,.49)
        p=at+V((math.cos(a)*r,math.sin(a)*r,z)); rad=rng.uniform(.023,.047)
        batch.box('brazier_coal',mats['coal'] if i%3 else mats['embers'],p,rad*2,rad*1.5,rad,bevel=.009)
    for i in range(9):
        a=i*2.39; r=rng.uniform(.013,.126); z=.46+rng.uniform(0,.045); ht=rng.uniform(.073,.25)*(1-r*.9)
        p=at+V((math.cos(a)*r,math.sin(a)*r,z)); d=V((math.cos(a),math.sin(a),0)); w=rng.uniform(.018,.035)
        tip=p+UP*ht+d*.067
        batch.prism('brazier_flame',mats['flame'] if i%3 else mats['embers'],
                    [p-d*w,p+d*w,p+d*(w*.86)+UP*(ht*.36),tip,p-d*(w*.57)+UP*(ht*.64)],d.cross(UP)*.012,.002)
    light(lights,'embers_falloff','POINT',at+UP*.55,None,'ff853f',42,.136)
    for i in range(12):
        a=i*2.39; d=rng.uniform(.034,.17); z=rng.uniform(.55,.97)
        p=at+V((math.cos(a)*d,math.sin(a)*d,z)); r=rng.uniform(.0023,.0051)
        batch.box('brazier_spark',mats['embers'],p,r,r,r*1.55)


def rain_study(art, scene, pose, mats):
    """Keep gusts off the central symbol strip; this is a still, not a runtime emitter."""
    rng=random.Random(71207)
    cam=scene.camera; origin=cam.location; rotation=cam.rotation_euler.to_quaternion()
    f=math.tan(math.radians(pose['camera']['verticalFov'])*.5)
    aspect=pose['camera']['aspect']
    verts=[]; faces=[]
    for i in range(114):
        depth=rng.uniform(3.6,15.0)
        u,v=(rng.uniform(.022,.224) if i%2 else rng.uniform(.777,.988)),rng.uniform(.052,.92)
        if aspect<1 and v<.635 and v>.23:
            continue
        center=origin+rotation @ V(((2*u-1)*f*aspect*depth,(1-2*v)*f*depth,-depth))
        h=rng.uniform(.023,.087)*depth/8
        lean=rotation @ V((h*.31,h,0)); width=rotation @ V((rng.uniform(.0005,.0014)*depth/8,0,0))
        k=len(verts)
        verts.extend((center-lean-width,center-lean+width,center+lean+width*.30,center+lean-width*.30))
        faces.append((k,k+1,k+2,k+3))
    ob=make_mesh('geo_rain_lighting_study',verts,faces,mats['rain'],art)
    ob.visible_shadow=False; ob.visible_glossy=False; ob.visible_diffuse=False


def scenery(scene, art, lights, rig, pos, pose, mats):
    rng=random.Random(60127); batch=Batch(art); shells=[]; positions={}
    front_data = None
    for index,wall in enumerate(pose['walls']):
        skin,centers,wall_data=zone(index,wall,batch,mats,pos,rng,lights)
        shells.append(skin); positions.update(centers)
        origin,x,n,width=wall_data
        if wall['name']=='front':
            front_data=(origin.y,origin+x*width*.5,width)
            for s in (.038,.962):
                at=origin+x*width*s+n*.32+UP*(1.63 if s<.5 else 1.50)
                batch.box('bracket',mats['iron'],at,.10,.26,.11,x,n,.016)
                at+=n*.23
                batch.box('lantern_glass',mats['glow'],at- UP*.17,.16,.16,.25,x,n,.018)
                for delta in (-.31,-.025):
                    batch.box('lantern_cap',mats['iron'],at+UP*delta,.23,.22,.055,x,n,.02)
                for dx in (-.087,.087):
                    for dy in (-.087,.087):
                        batch.box('lantern_bars',mats['iron'],at +x*dx+n*dy-UP*.17,.018,.02,.268,x,n,.006)
                light(lights,'street_oil','POINT',at+n*.16-UP*.19,None,'ffad62',132 if s<.5 else 89,.19)
    if front_data is None:
        raise ValueError('The look layout is missing the front facade')
    wall_y,mid,front_width=front_data
    street_z,probes,access=footing(batch,mats,pose['walls'],pos,pose['camera'])
    ground=street_z(mid)
    for col in range(5):
        empty(rig,f'giant_H1_c{col}',(positions[col,1]+positions[col,2])*.5)
    for col in (1,2):
        for row in (0,1):
            empty(rig,f'giant_H2_c{col}_r{row}',sum((positions[c,r] for c in (col,col+1) for r in (row,row+1)),V((0,0,0)))/4)
    empty(rig,'boss_spawn',(positions[2,1]+positions[3,2])*.5+V((0,.60,0)))
    # Side elevations belong to separate harbor businesses, not mirrored tower flats.
    for wall in pose['walls'][1:]:
        # Close the precisely calibrated facade onto a real building mass outside the street.
        # The faces behind the side apertures stay recessed inside camera space.
        is_left=wall['name']=='left'
        near_coord=min((2,3),key=lambda i:(V(wall['outer'][i])-pos).length)
        near_bottom=V(wall['outer'][near_coord])
        near_top=V(wall['outer'][3-near_coord])
        out=-1 if is_left else 1
        width=2.44 if is_left else 2.03
        p0=V((near_bottom.x+out*.20,near_bottom.y+.10,0)); p0.z=street_z(p0)-.12
        p1=p0+V((out*width,.31 if is_left else -.24,0)); rise=near_top.z-p0.z-(.33 if is_left else 1.18)
        top0=p0+UP*rise; top1=p1+UP*(rise+.12); peak=top0.lerp(top1,.36 if is_left else .66)+UP*(.64 if is_left else .38)
        mat=mats['petrol'] if is_left else mats['oyster']
        batch.prism('weatherboard_end',mat,[p0,p1,top1,peak,top0],V((out*.43,1.45,0)),.032)
        for step in range(max(1,int(rise/.18))):
            if is_left:
                u=p0+UP*(step*.18+.02); v=p1+UP*(step*.18+.018)
                batch.prism('weatherboard_cladding',mat if step%5 else mats['oak'],[u,v,v+UP*.157,u+UP*.157],V((0,.08,0)),.009)
        for offset in (.26,.74) if is_left else (.19,.84):
            at=p0.lerp(p1,offset)+UP*(rise*.75)-V((0,.06,0))
            batch.box('closed_quayside_hatch',mats['tar'],at,.35,.10,.68,bevel=.016)
            for z in (-.33,.33):
                batch.box('closed_hatch_lintel',mats['oak'],at+UP*z,.47,.17,.076,bevel=.012)
            batch.box('closed_hatch_bar',mats['oak'],at-V((0,.064,0)),.040,.075,.59,bevel=.007)
        service_frontage(batch,mats,lights,p0,p1,rise,is_left,street_z,rng)
        far_top=V(wall['outer'][near_coord-2])
        roof_a=near_top+V((out*.075,-.14,.055)); roof_b=far_top+V((out*.091,.37,.055))
        for k in range(6):
            t0=k/6; t1=(k+1)/6
            aa,bb=roof_a.lerp(roof_b,t0),roof_a.lerp(roof_b,t1+.012)
            peak=V((out*(1.22 if is_left else .84),.085,.49 if is_left else .36))
            batch.prism('side_slate_roof',mats['slate'][k%2],[aa,bb,bb+peak,aa+peak],-UP*.057,.011)
        # Close the exposed wall ends so the set does not look like flats on a stage.
        start=near_top+V((out*.19,.012,-.03)); ground_end=start.copy(); ground_end.z=street_z(start)-.11
        bend=V((out*.47,.048,0))
        batch.prism('gable_seam',mats['tar'],[ground_end,ground_end+bend,start+bend,start],V((out*.14,.27,0)),.013)
        # Return the pitched roof onto the corner wall's gable; use the same eave as the authored extension.
        back=V((out*.22,1.80,0))

        cap0=top0+V((-out*.14,-.12,.053)); cap1=top1+V((out*.13,-.10,.052))
        ridge=top0.lerp(top1,.36 if is_left else .66)+UP*(.72 if is_left else .44)-V((0,.098,0))
        for e in (cap0,cap1):
            batch.prism('return_roof_cap',mats['slate'][0],[e,ridge,ridge+back,e+back],-UP*.098,.012)
        fascia_start=roof_a+V((out*.10,.012,-.045)); fascia_end=roof_b+V((out*.10,.012,-.045))
        batch.prism('side_fascia',mats['tar'],[fascia_start,fascia_end,fascia_end-UP*.119,fascia_start-UP*.119],V((out*.083,0,0)),.01)
        # Nearby working props describe the scale of the quays without competing with a symbol.
        for offset in (.29,.66) if is_left else (.38,):
            at=p0.lerp(p1,offset)-V((0,.43,0)); at.z=street_z(at)
            for h1,h2,radius in ((.02,.20,.235),(.20,.47,.26),(.47,.66,.236)):
                points=[at+V((math.cos(2*math.pi*i/12)*radius,math.sin(2*math.pi*i/12)*radius,h2)) for i in range(12)]
                batch.prism('quay_barrel',mats['oak'],points,-UP*(h2-h1),.013)
            for h in (.13,.54):
                points=[at+V((math.cos(2*math.pi*i/12)*.249,math.sin(2*math.pi*i/12)*.249,h)) for i in range(12)]
                batch.prism('quay_barrel_hoop',mats['iron'],points,-UP*.032,.004)
            if is_left and offset>.5:
                coil=[at+V((.047+(.15-k*.00066)*math.cos(k*.29),(-.056)+(.11-k*.00042)*math.sin(k*.29),.677+k*.00016)) for k in range(100)]
                cord(art,'geo_berth_coil',mats['hemp'],coil,.009)
        if not is_left:
            hook=p0.lerp(p1,.23)+UP*1.42-V((0,.095,0))
            loop=[hook+V((.112*math.sin(a*.18),-.096,.26*math.cos(a*.18)-.24)) for a in range(39)]
            cord(art,'geo_dock_line',mats['hemp'],loop,.010)
            for i in (7,15,24,30):
                batch.box('net_cork',mats['cork'],loop[i],.084,.058,.094,bevel=.017)
    for delta,y in ((-front_width*.5-.49,wall_y-1.55),(front_width*.5+.34,wall_y-1.31)):
        for off,k in ((0,1),(.68,.72)):
            cx=mid.x+delta+off; at=V((cx,y+.09*off,0)); at.z=street_z(at)+.29*k
            batch.box('dock_crates',mats['oak'],at,.61*k,.55*k,.57*k,bevel=.028)
            for dx in (-.23,.23):
                batch.box('dock_crate_iron',mats['iron'],at+V((dx*k,-.285*k,0)),.032,.029,.52*k,bevel=.006)
    painted_puddles_and_fire(batch,mats,scene,lights,pose,street_z,rng)
    # Broad wet silhouettes with intermittent lit windows, not disconnected triangles against a void.
    for row in range(2):
        for i in range(20):
            dist=wall_y+2.9+row*11+rng.uniform(-.55,1.36); x=mid.x+(i-10)*2.12+row*.86
            if row==0 and abs(x-mid.x)<4.2:
                continue
            w=rng.uniform(1.64,2.68); z=ground+rng.uniform(3.8,8.6)+row*2.2; d=rng.uniform(2.1,3.4)
            top=z+rng.uniform(.63,1.44)
            batch.box('distant_harbor',mats['skyline'][i%2],V((x,dist,(ground+z)/2)),w,d,z-ground)
            roof=[V((x-w*.56,dist-d*.52,z-.018)),V((x+.12*w,dist-d*.52,top)),V((x+w*.56,dist-d*.52,z-.018))]
            batch.prism('distant_roof',mats['skyline'][0],roof,V((0,d,0)))
            batch.box('distant_stacks',mats['skyline'][0],V((x+.32,dist-.42,top-.04)),.216,.23,.86)
            if row==0:
                for ux in (-.24,.21):
                    for zz in (.38,.69,.86):
                        at=V((x+w*ux,dist-d*.51,ground+(z-ground)*zz))
                        batch.box('distant_windows',mats['tar'],at,.27,.033,.43)
                        if (i+int(zz*7)+(ux>0))%4==1:
                            batch.box('distant_window_lit',mats['distant_glass'],at-V((0,.031,0)),.14,.026,.23)
    # A small crane silhouette and slack rigging, behind the walkable yard.
    crane=V((mid.x+5.63,wall_y+6.6,0)); crane.z=ground
    batch.box('harbor_crane_spine',mats['skyline'][0],crane+UP*5.21,.165,.19,10.42)
    jib=[crane+UP*9.85,crane+V((-.99,0,11.23)),crane+V((-3.1,0,10.63))]
    cord(art,'geo_crane_jib',mats['iron'],jib,.054)
    cord(art,'geo_crane_brace',mats['iron'],[crane+UP*10.61,jib[-1]],.031)
    cord(art,'geo_crane_tackle',mats['iron'],[jib[-1],jib[-1]-UP*1.51,jib[-1]-UP*1.59+V((.064,0,0))],.013)
    batch.flush()
    light(lights,'moon_key','AREA',V((mid.x-5.3,wall_y-4.1,ground+7.3)),mid+UP*2.7,'8abfc3',1170,4.9)
    light(lights,'sea_bounce','AREA',V((mid.x+4.3,wall_y-8.8,ground+3.2)),mid+UP*.65,'72b7af',270,7.0)
    light(lights,'roof_backlight','AREA',V((mid.x+.2,wall_y+5.8,ground+11.8)),mid+UP*3.5,'78afba',1020,8.7)
    light(lights,'fog_laneway','AREA',V((mid.x-3.2,wall_y+2.8,ground+4.4)),V((mid.x-3.9,wall_y-1.7,ground+1.3)),'6dc8cc',630,3.2)
    light(lights,'camera_bounce','AREA',V((mid.x-1,wall_y-8.3,ground+4.5)),mid+UP*.8,'c8c9b7',267,6.8)
    # A lightweight participating medium for the offline render only.
    fog = bpy.data.materials.new('mat_sea_fog'); nodes,links=fog.node_tree.nodes,fog.node_tree.links
    output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
    for link in list(output.inputs['Surface'].links): links.remove(link)
    scatter=nodes.new('ShaderNodeVolumeScatter'); scatter.inputs['Anisotropy'].default_value=.42
    scatter.inputs['Color'].default_value=(*rgb('9cb6b2'),1)
    coord=nodes.new('ShaderNodeTexCoord'); scale=nodes.new('ShaderNodeVectorMath'); scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(.45,.25,1.75)
    noise=nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=.52; noise.inputs['Detail'].default_value=1.9
    density=nodes.new('ShaderNodeMath'); density.operation='MULTIPLY'; density.inputs[1].default_value=.026
    links.new(coord.outputs['Object'],scale.inputs[0]); links.new(scale.outputs['Vector'],noise.inputs['Vector'])
    links.new(noise.outputs['Fac'],density.inputs[0]); links.new(density.outputs[0],scatter.inputs['Density'])
    links.new(scatter.outputs[0],output.inputs['Volume'])
    fog_box=Batch(art); fog_box.box('fog',fog,V((mid.x,(pos.y+wall_y)/2+9.2,ground+6.3)),54,49,18); fog_box.flush()
    return shells, probes, access


def materials():
    mats = {
        'brick':[material('brine_brick_'+str(i),(a,b,c),.79,6,.036) for i,(a,b,c) in enumerate([
            ('786456','825d4c','47292a'),('866951','976550','5b3938'),('837467','7b5643','402c2b'),('947364','a06a56','59403a')])],
        'fieldstone':[material('fieldstone_'+str(i),c,.83,4,.052) for i,c in enumerate([
            ('818b84','586d6e','283638'),('929389','657775','394848'),('858079','5a6461','33393d')])],
        'setts':[material('wet_sett_'+str(i),c,.42,11,.031) for i,c in enumerate([
            ('747f73','4d5651','252d31'),('7b7e72','42494c','21292a'),('837b66','535147','333639')])],
        'slate':[material('slate_'+str(i),c,.68,11,.021) for i,c in enumerate([
            ('4e5f5b','2d3b42','161c21'),('536467','344146','19232c')])],
        'skyline':[material('harbor_distant_'+str(i),c,.88,5,.011) for i,c in enumerate([
            ('3a575b','365054','2f4146'),('4e5a5a','42565a','354c50')])],
        'mortar':material('lime_mortar',('6e6761','615957','3f3938'),.88,11,.035),
        'room':material('damp_plaster',('676661','4b514a','272d2d'),.94,6,.05),
        'warehouse_dark':material('warehouse_shadow',('4c4b43','343a35','262b29'),.93,7,.043),
        'trim':material('limestone',('878477','65645d','464b48'),.72,5,.044),
        'plinth':material('weathered_granite',('727574','4f5352','353e40'),.66,7,.045),
        'tar':material('quayside_tar',('434846','272e30','192222'),.59,5,.031),
        'sign':material('weathered_sign_paint',('d2b88b','a7926e','6f6650'),.88,17,.008),
        'hemp':material('working_hemp',('93836a','756449','3c362a'),.88,21,.012),
        'cork':material('net_float_cork',('b37d56','80583e','4a372c'),.76,13,.021),
        'oak':material('tarred_oak',('785e49','52392d','2e2422'),.71,12,.029,grain=(1,1,.05)),
        'iron':material('black_iron',('555c58','313c3f','20272a'),.36,9,.012,.53),
        'ground':material('wet_mortar',('595a50','373c3e','24292b'),.33,15,.022),
        'glow':material('oiled_glass',('e6b16e','ffb35f','e88f51'),.34,6,0,glow=5),
        'room_glow':material('room_glass',('da904e','f5b076','bc693c'),.43,5,0,glow=1.7),
        'petrol':material('peeling_copper_green',('57736e','324f4d','172f31'),.78,12,.035,grain=(.43,1,1.4)),
        'ship_red':material('worn_iron_oxide',('9d6248','663723','291e1d'),.72,11,.038,grain=(.61,1,.54)),
        'oyster':material('oyster_shell_plaster',('9a9272','6d6857','3e4644'),.88,10,.082),
        'canvas':material('waterlogged_canvas',('53665d','434b44','272e2d'),.92,24,.026,grain=(1.8,.67,1.2)),
        'puddle':material('puddle_surface',('374b46','2e3f3a','1d302b'),.115,12,.027),
        'coal':material('charred_coke',('3c3430','241e20','160c10'),.88,14,.031),
        'flame':material('flame_gold',('fda562','ffb967','f86d2a'),.68,7,0,glow=16),
        'embers':material('banked_cinders',('ef6022','ee742f','ac3623'),.73,13,0,glow=9.6),
        'distant_glass':material('salted_window_glass',('b08664','d6af78','b19a66'),.83,23,.024,glow=.62),
        'rain':material('rain_rim',('628990','5a7f84','4b7471'),.78,17,0,glow=.39),
    }
    for mat in mats['brick'] + mats['fieldstone'] + [mats['mortar'],mats['plinth'],mats['oyster'],mats['petrol'],mats['ship_red']]:
        weather(mat,'1d281e',.72,(1.52,1.51,.44),1.45)
    for mat in mats['slate']:
        shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        shader.inputs['Specular IOR Level'].default_value=.23
    for mat in mats['setts']:
        weather(mat,'243033',.79,(.32,.70,2.8),.89)
    return mats


def projection(scene, pose):
    bpy.context.view_layer.update()
    max_error=0; clear=0
    dg=bpy.context.evaluated_depsgraph_get(); origin=scene.camera.location
    for wall in pose['walls']:
        for cell in wall['cells']:
            for p,(x,y) in zip(cell['corners'],cell['screen']):
                v=world_to_camera_view(scene,scene.camera,V(p))
                max_error=max(max_error,abs(v.x-x),abs((1-v.y)-y))
            pts=[V(p) for p in cell['corners']]
            for u,z in ((.5,.5),(.33,.45),(.67,.55)):
                sample=pts[0].lerp(pts[1],u).lerp(pts[3].lerp(pts[2],u),z)
                delta=sample-origin
                hit,where,_,_,ob,_=scene.ray_cast(dg,origin,delta.normalized(),distance=delta.length-.017)
                assert not hit, (cell['id'], ob.name if ob else None, tuple(where))
            clear+=1
    assert max_error<1e-5, max_error
    return max_error,clear


def bake_shells(scene, shells, out):
    # This atlas covers the architectural shell only. Remove thickness during UV baking so the hidden back never overlaps.
    image=bpy.data.images.new('brick_inn_shell_lightmap',width=2048,height=2048,alpha=True,float_buffer=True)
    mrt=shells[0].data.materials[0]; nodes=mrt.node_tree.nodes
    node=nodes.new('ShaderNodeTexImage'); node.image=image; node.label='Shell lightmap / UV 1'; nodes.active=node
    bpy.ops.object.select_all(action='DESELECT')
    mods=[]
    for ob in shells:
        ob.select_set(True); mods.append(ob.modifiers[0]); mods[-1].show_render=False
    muted=[(ob,ob.hide_render) for ob in scene.objects if ob.name.startswith('room_preview_')
           or any(tag in ob.name for tag in ('_interior_bulb_', '_masonry_', 'geo_fog_'))]
    for ob,_ in muted: ob.hide_render=True
    bpy.context.view_layer.objects.active=shells[0]
    scene.render.bake.use_pass_color=False; scene.render.bake.use_pass_direct=True; scene.render.bake.use_pass_indirect=True
    scene.cycles.samples=5
    assert bpy.ops.object.bake(type='DIFFUSE',margin=12)=={'FINISHED'}
    image.file_format='OPEN_EXR'; image.filepath_raw=str(out/'brick-inn-shell-lightmap.exr'); image.save()
    for mod in mods: mod.show_render=True
    for ob,was_hidden in muted: ob.hide_render=was_hidden
    image.pack(); scene.cycles.samples=30


def render_access_detail(scene, pose, out):
    stopped=scene.camera
    data=bpy.data.cameras.new('cam_entry_review'); data.sensor_fit='VERTICAL'; data.lens=32.5
    cam=bpy.data.objects.new('cam_entry_review',data); scene.collection.objects.link(cam)
    front=next(w for w in pose['walls'] if w['name']=='front')
    center=next(c for c in front['cells'] if c['id']=='cell_c2_r2')['corners']
    sill=(V(center[2])+V(center[3]))*.5
    cam.location=sill+V((-.86,-4.15,1.53))
    aim=sill+V((0,-.22,.57))
    cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
    previous=(scene.render.resolution_x,scene.render.resolution_y,scene.render.filepath)
    scene.camera=cam
    scene.render.resolution_x,scene.render.resolution_y=1000,530
    scene.render.filepath=str(out/'brick-inn-entry-detail.png')
    assert bpy.ops.render.render(write_still=True)=={'FINISHED'}
    scene.camera=stopped
    scene.render.resolution_x,scene.render.resolution_y,scene.render.filepath=previous
    bpy.data.objects.remove(cam,do_unlink=True); bpy.data.cameras.remove(data)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('layout',type=Path); parser.add_argument('out',type=Path)
    parser.add_argument('--bake',action='store_true'); parser.add_argument('--draft',action='store_true')
    parser.add_argument('--entry-detail',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]); args.out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    poses=json.loads(args.layout.read_text()); mats=materials(); report={}
    for mode,raw in poses.items():
        pose=metric_pose(raw)
        scene,art,lights,rig,pos=setup_scene(mode,pose)
        bpy.context.window.scene=scene
        shells,probes,access=scenery(scene,art,lights,rig,pos,pose,mats)
        err,clear=projection(scene,pose)
        rain_study(art,scene,pose,mats)
        dg=bpy.context.evaluated_depsgraph_get(); rise_checks=[]
        for ident,points in probes:
            hits=[]
            for point in points:
                hit,xy,_,_,ob,_=scene.ray_cast(dg,point+UP*.7,-UP,distance=1.20)
                assert hit and ob and ob.name.startswith(('geo_street_bed_','geo_setts_','geo_entry_')),(ident,ob.name if ob else '')
                hits.append(xy.z)
            rises=[round(b-a,3) for a,b in zip(hits,hits[1:])]
            assert all(abs(r-access['front_rise_m'])<=.003 for r in rises),(ident,rises)
            rise_checks.append(rises)
        access['measured_risers_m']=rise_checks
        for ob in art.objects:
            if ob.type=='MESH': ob.data.calc_loop_triangles()
        tris=sum(len(ob.data.loop_triangles) for ob in art.objects if ob.type=='MESH')
        report[mode]={'triangles_base_mesh':tris,'scene_objects':len(scene.objects),'apertures':len([o for o in art.objects if o.name.startswith('cell_')]),'unobstructed_apertures':clear,'max_projection_error_normalized':err,'access':access}
        print('ART_QA',mode,json.dumps(report[mode]),flush=True)
        if args.draft:
            scene.render.resolution_percentage=60; scene.cycles.samples=7
        scene.render.image_settings.file_format='PNG'; scene.render.filepath=str(args.out/('brick-inn-landscape.png' if mode=='16x9' else 'brick-inn-portrait.png'))
        assert bpy.ops.render.render(write_still=True)=={'FINISHED'}
        if mode=='16x9' and args.bake:
            bake_shells(scene,shells,args.out)
        if mode=='16x9' and args.entry_detail:
            render_access_detail(scene,pose,args.out)
    bpy.context.window.scene=bpy.data.scenes['brick_inn_landscape']
    assert bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'brick-inn-study.blend'),compress=True)=={'FINISHED'}
    (args.out/'scene-report.json').write_text(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
