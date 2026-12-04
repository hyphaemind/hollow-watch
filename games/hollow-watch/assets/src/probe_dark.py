"""Why is the ground black and why is one gable black?

Two guesses have already failed: that the scene had no world, and that a boolean had
left a face wound backwards. Rather than guess a third time, this reports the facts for
the two objects in question: which way their faces point, what material they carry, and
how that normal sits against the moon.

  blender --background <scene.blend> --python probe_dark.py
"""
import bpy
import mathutils


def face_normals(name_fragment, limit=4):
    rows = []
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH' or name_fragment not in obj.name:
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        world = obj.matrix_world.to_3x3()
        normals = [(world @ polygon.normal).normalized() for polygon in mesh.polygons[:limit]]
        rows.append({
            'object': obj.name,
            'polygons': len(mesh.polygons),
            'materials': [slot.material.name if slot.material else None for slot in obj.material_slots],
            'first_normals': [(round(n.x, 3), round(n.y, 3), round(n.z, 3)) for n in normals],
            'location': tuple(round(v, 2) for v in obj.location),
        })
    return rows


def main():
    sun = bpy.data.objects.get('moon')
    if sun:
        direction = (sun.matrix_world.to_3x3() @ mathutils.Vector((0, 0, -1))).normalized()
        print(f'MOON points {tuple(round(v, 3) for v in direction)} '
              f'energy {sun.data.energy}')
        print(f'MOON comes FROM {tuple(round(-v, 3) for v in direction)}')

    for fragment in ('geo_street', 'geo_facade', 'geo_dormer', 'geo_gable'):
        rows = face_normals(fragment)
        if not rows:
            print(f'{fragment}: no object matched')
            continue
        for row in rows[:6]:
            print(f'{row["object"]}: {row["polygons"]} polys, materials {row["materials"]}, '
                  f'at {row["location"]}, first normals {row["first_normals"]}')
            if sun and row['first_normals']:
                n = mathutils.Vector(row['first_normals'][0])
                lit = n.dot(-direction)
                print(f'    normal dot (direction to moon) = {lit:+.3f}  '
                      f'{"lit" if lit > 0 else "FACING AWAY, renders black"}')

    print()
    print('every mesh whose first face points downward:')
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH' or not obj.data.polygons:
            continue
        world = obj.matrix_world.to_3x3()
        n = (world @ obj.data.polygons[0].normal).normalized()
        if n.z < -0.5:
            print(f'  {obj.name} normal z {n.z:.3f}')


if __name__ == '__main__':
    main()
