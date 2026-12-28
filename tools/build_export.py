import bpy
def export_sel(path):
    bpy.ops.export_scene.fbx(filepath=path+'.fbx', use_selection=True, apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True, object_types={'MESH', 'EMPTY'},
                             use_mesh_modifiers=False, use_triangles=True, add_leaf_bones=False, bake_anim=False, path_mode='COPY', embed_textures=True, mesh_smooth_type='FACE')
    bpy.ops.export_scene.gltf(filepath=path+'.glb', use_selection=True, export_format='GLB', export_yup=True, export_apply=False, export_animations=False)
