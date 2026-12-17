import unreal, math
AL = unreal.AnimationLibrary; ML = unreal.MathLibrary; EAL = unreal.EditorAssetLibrary
SF, SH = FLEX_F, FLEX_H = (1.0, 1.0)
try:
    SF = SIGNE_F; SH = SIGNE_H
except NameError:
    pass
D = "/Game/Jungle/Personnages/Leopard"
SRC = "/Game/Fab/Leopard_Hybrid_A1/Leopard_Hybrid_A1_Anim"
MESH = unreal.load_asset("/Game/Fab/Leopard_Hybrid_A1/Leopard_Hybrid_A11")
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
tmp = EAS.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0,0,-5000), unreal.Rotator(0,0,0))
c = tmp.skeletal_mesh_component; c.set_skinned_asset_and_update(MESH)
BONES = [str(c.get_bone_name(i)) for i in range(c.get_num_bones())]
PARENT = {b: str(c.get_parent_bone(b)) for b in BONES}
tmp.destroy_actor()
src = unreal.load_asset(SRC)
LOCAL = {b: AL.get_bone_pose_for_frame(src, b, 0, False) for b in BONES}
def rot(roll=0.0, pitch=0.0, yaw=0.0):
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)
def pose(offsets, pivot_extra=None, bob=0.0):
    """offsets: {bone: Quat appliquee dans l'espace du composant}"""
    comp = {}; loc = {}
    for b in BONES:
        p = PARENT[b]
        base = ML.compose_transforms(LOCAL[b], comp[p]) if p in comp else LOCAL[b]
        t = base.translation; q = base.rotation
        if b == "CC_Base_Pivot":
            t = unreal.Vector(0.0, -38.0, t.z)
            if pivot_extra: q = ML.compose_transforms(unreal.Transform(rotation=q.rotator()), unreal.Transform(rotation=pivot_extra)).rotation
        if b == "bip01": t = unreal.Vector(t.x, t.y, t.z + bob)
        if b in offsets:
            q = ML.compose_transforms(unreal.Transform(rotation=q.rotator()), unreal.Transform(rotation=offsets[b])).rotation
        nb = unreal.Transform(t, q.rotator(), base.scale3d)
        comp[b] = nb
        loc[b] = ML.make_relative_transform(nb, comp[p]) if p in comp else nb
    return loc
def creer(nom, n, fn):
    p = D + "/" + nom
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    a = EAL.duplicate_asset(SRC, p)
    ctl = a.controller
    ctl.open_bracket("gen", False)
    ctl.set_frame_rate(unreal.FrameRate(30, 1), False)
    ctl.set_number_of_frames(n - 1, False) if False else ctl.set_number_of_frames(unreal.FrameNumber(n - 1), False)
    frames = [fn(i, n) for i in range(n)]
    have = set(str(x) for x in AL.get_animation_track_names(a))
    for b in BONES:
        if b not in have: ctl.add_bone_curve(b, False)
        ctl.set_bone_track_keys(b, [f[b].translation for f in frames], [f[b].rotation for f in frames], [f[b].scale3d for f in frames], False)
    ctl.close_bracket(False)
    EAL.save_loaded_asset(a)
    print(nom, a.get_play_length(), AL.get_num_frames(a))
    return a
QUEUE = ["bone016","bone017","bone018","bone019","bone020"]
def course(i, n):
    f = 2*math.pi*i/n; o = {}
    A_F, A_H = 28.0, 26.0
    o["bip01_l_upperarm"] = rot(roll=A_F*math.sin(f));          o["bip01_r_upperarm"] = rot(roll=A_F*math.sin(f+math.pi))
    o["bip01_l_forearm"] = rot(roll=SF*38*max(0, math.sin(f+math.pi/2)));  o["bip01_r_forearm"] = rot(roll=SF*38*max(0, math.sin(f+math.pi+math.pi/2)))
    o["bip01_l_thigh"] = rot(roll=A_H*math.sin(f+math.pi));     o["bip01_r_thigh"] = rot(roll=A_H*math.sin(f))
    o["bip01_l_calf"] = rot(roll=SH*30*max(0, math.sin(f+math.pi+math.pi/2))); o["bip01_r_calf"] = rot(roll=SH*30*max(0, math.sin(f+math.pi/2)))
    o["bip01_spine1"] = rot(roll=3*math.sin(2*f)); o["bip01_neck"] = rot(roll=-3*math.sin(2*f))
    for k, b in enumerate(QUEUE): o[b] = rot(yaw=9*math.sin(f - 0.7*k))
    return pose(o, bob=4*math.sin(2*f))
def repos(i, n):
    f = 2*math.pi*i/n; o = {}
    o["bip01_spine1"] = rot(roll=1.5*math.sin(f)); o["bip01_head"] = rot(yaw=4*math.sin(f))
    for k, b in enumerate(QUEUE): o[b] = rot(yaw=7*math.sin(f - 0.5*k))
    return pose(o, bob=1.0*math.sin(f))
def mort(i, n):
    t = i/(n-1); e = 1 - (1-t)**2; o = {}
    for b in ("bip01_l_upperarm","bip01_r_upperarm","bip01_l_thigh","bip01_r_thigh"): o[b] = rot(roll=-15*e)
    for k, b in enumerate(QUEUE): o[b] = rot(yaw=-10*e)
    return pose(o, pivot_extra=rot(pitch=82*e), bob=-10*e)
creer("Leo_Course", 18, course)
creer("Leo_Repos", 60, repos)
creer("Leo_Mort", 30, mort)
