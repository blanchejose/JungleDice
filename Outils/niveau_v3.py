"""L_Jungle v2 : terrain genere (relief + lit de riviere), vraie eau, sol texture, jungle tropicale plus aeree. Rejouable."""
import unreal, math, random
assert not unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(), "PIE"
EAL = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); ME = unreal.MaterialEditingLibrary
EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == "L_Jungle"
LC = unreal.LinearColor; V = unreal.Vector
def R(pitch, yaw, roll): return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)
random.seed(7)
TAG = "DecorJungle"
N = "/Game/Jungle/Nature/"

# ---------------- trace du niveau ----------------
# v3 (2026-12-10) : arenes agrandies pour un vrai combat (zone 1 : 1600 x 1600, zone 2 : 1300 x 1300)
CHEMINS = [
    [(0, 0), (-350, -800), (-650, -1650)],                              # depart -> porte est de la zone 1
    [(-1500, -800), (-1750, -350), (-2000, 120)],                       # porte nord de la zone 1 -> gue
    [(-2000, 700), (-1850, 830), (-1800, 930)],                         # gue -> totem -> porte sud de la zone 2
    [(-1800, 2300), (-1800, 2500)],                                     # porte nord de la zone 2 -> temple
]
RIVIERE = [(-3100, 500), (-1500, 350), (-600, 700), (100, 1500), (700, 3100)]
ARENES = [(-1500, -1650, 820, 820), (-1800, 1620, 670, 670)]
PLATS = [(0, 0, 700), (-1850, 830, 230), (-1800, 2700, 700)]           # depart, totem 2, temple
def dist_seg(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)
def dist_ligne(px, py, pts): return min(dist_seg(px, py, a, b) for a, b in zip(pts, pts[1:]))
def d_chemin(x, y): return min(dist_ligne(x, y, c) for c in CHEMINS)
def d_arene(x, y):
    return min(max(abs(x - cx) - hx, abs(y - cy) - hy, 0) if (abs(x - cx) > hx or abs(y - cy) > hy) else 0 for cx, cy, hx, hy in ARENES)
def d_plat(x, y): return min(max(0, math.hypot(x - cx, y - cy) - r) for cx, cy, r in PLATS)
def lisse(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def hauteur(x, y):
    """Relief : 0 sur le parcours, buttes douces ailleurs, bords releves, lit de riviere creuse."""
    jeu = min(d_chemin(x, y) - 150, d_arene(x, y) - 50, d_plat(x, y))
    poids = lisse(jeu / 700.0)
    n = (math.sin(x * 0.0021 + 1.3) * math.cos(y * 0.0017 - 0.7) + 0.6 * math.sin(x * 0.0047 + y * 0.0031 + 2.1)
         + 0.35 * math.sin(x * 0.009 - y * 0.0075))
    buttes = (max(0.0, n) * 140 + 40) * poids
    bord = lisse((max(abs(x), abs(y)) - 2300) / 700.0) * 380
    # esplanade du temple : plate jusqu'a y=2930, puis la colline remonte derriere lui (toile de fond)
    dtx = max(0.0, abs(x + 1800) - 640); dty = max(0.0, y - 2930, 2250 - y)
    bord *= lisse(math.hypot(dtx, dty) / 280.0)
    z = buttes + bord
    dr = dist_ligne(x, y, RIVIERE)
    z = z * lisse((dr - 180) / 520.0)
    if dr < 380:
        z -= 112 * (1 - lisse((dr - 90) / 260.0))
    return z

# ---------------- materiaux (deja construits par niveau_v2.py) ----------------
M_TERRAIN = unreal.load_asset("/Game/Jungle/Materials/M_Terrain"); M_EAU = unreal.load_asset("/Game/Jungle/Materials/M_Eau")
assert M_TERRAIN and M_EAU

# ---------------- nettoyage ----------------
for a in EA.get_all_level_actors():
    if a.actor_has_tag(TAG) or isinstance(a, unreal.InstancedFoliageActor) or a.get_actor_label() in ("Floor", "Totem_Depart"):
        EA.destroy_actor(a)
for a in EA.get_all_level_actors():
    lab = a.get_actor_label()
    if lab.startswith(("Z1_Mur", "Z2_Mur")) and not a.actor_has_tag("Ruines"):   # anciens murs caches : les murs de pierre bloquent maintenant eux-memes
        EA.destroy_actor(a); continue
    if lab in ("Mur_Nord", "Mur_Sud", "Mur_Est", "Mur_Ouest"):
        a.set_actor_hidden_in_game(True)
    if lab in ("Mur_Nord", "Mur_Sud", "Mur_Est", "Mur_Ouest"):              # le terrain monte a ~600 sur les bords : murs invisibles de -200 a 2000
        l = a.get_actor_location(); sc = a.get_actor_scale3d()
        a.set_actor_location(V(l.x, l.y, 900), False, False); a.set_actor_scale3d(V(sc.x, sc.y, 22))

# ---------------- terrain (Geometry Script) ----------------
GP = unreal.GeometryScript_Primitives; GE = unreal.GeometryScript_MeshEdits; GQ = unreal.GeometryScript_MeshQueries
dm = unreal.DynamicMesh()
opt = unreal.GeometryScriptPrimitiveOptions()
GP.append_rectangle_xy(dm, opt, unreal.Transform(), 6400, 6400, 160, 160)
res = GQ.get_all_vertex_positions(dm, False)
pos = res[1] if isinstance(res, tuple) else res
GL = unreal.GeometryScript_List
nv = GL.convert_vector_list_to_array(pos)
newp = []; cols = []
for p in list(nv):
    x, y = p.x, p.y
    newp.append(V(x, y, hauteur(x, y)))
    chem = 1 - lisse((d_chemin(x, y) - 90) / 110.0)
    dr = dist_ligne(x, y, RIVIERE); berge = 1 - lisse((dr - 200) / 150.0)
    cols.append(LC(max(chem, berge * 0.8), berge, 0, 1))
pl = GL.convert_array_to_vector_list(newp)
GE.set_all_mesh_vertex_positions(dm, pl)
cl = GL.convert_array_to_color_list(cols)
unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(dm, cl)
unreal.GeometryScript_Normals.set_per_vertex_normals(dm)
TPATH = "/Game/Jungle/Terrain/SM_Terrain"
if EAL.does_asset_exist(TPATH):
    EAL.delete_asset(TPATH)
ao = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
ao.set_editor_property("enable_collision", True)
res = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, TPATH, ao)
sm, outcome = res if isinstance(res, tuple) else (res, None)
print("terrain", outcome, sm)
sm.set_material(0, M_TERRAIN)
bs = sm.get_editor_property("body_setup"); bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
EAL.save_loaded_asset(sm, False)
ter = EA.spawn_actor_from_object(sm, V(0, 0, 0), R(0, 0, 0))
ter.set_actor_label("Terrain"); ter.tags = [TAG]; ter.set_folder_path("Decor")

# ---------------- eau : un grand plan, visible seulement dans le lit creuse ----------------
eau = EA.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Plane"), V(0, 0, -38), R(0, 0, 0))
eau.set_actor_label("Eau_Riviere"); eau.tags = [TAG]; eau.set_folder_path("Decor"); eau.set_actor_scale3d(V(64, 64, 1))
eau.static_mesh_component.set_material(0, M_EAU)
eau.static_mesh_component.set_collision_profile_name("NoCollision")   # le profil BlockAll du Plane l'emportait au chargement
eau.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
eau.static_mesh_component.set_editor_property("cast_shadow", False)

# ---------------- decor pose (rochers, gue, troncs) ----------------
def poser(label, mesh_path, x, y, s, dz=0, yaw=None, dossier="Rochers", collision=True):
    a = EA.spawn_actor_from_object(unreal.load_asset(mesh_path), V(x, y, hauteur(x, y) + dz), R(0, random.uniform(0, 360) if yaw is None else yaw, 0))
    a.set_actor_label(label); a.tags = [TAG]; a.set_actor_scale3d(V(s, s, s)); a.set_folder_path("Decor/" + dossier)
    o = a.static_mesh_component.static_mesh.get_bounds().origin; ry = math.radians(a.get_actor_rotation().yaw)   # pivots decales (rock_moss_set_02) : centrer le rocher sur (x, y)
    a.set_actor_location(V(x - s * (o.x * math.cos(ry) - o.y * math.sin(ry)), y - s * (o.x * math.sin(ry) + o.y * math.cos(ry)), hauteur(x, y) + dz), False, True)
    if not collision: a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return a
RM = N + "rock_moss_set_02/rock_moss_set_02_1k/StaticMeshes/rock_moss_set_02_rock%02d"
ROCHERS = [RM % i for i in range(7, 14)]
for i, y in enumerate((170, 300, 430, 560, 680)):                 # gue : pierres qui depassent de l'eau
    poser("Gue_%d" % (i + 1), random.choice(ROCHERS), -2000 + random.uniform(-30, 30), y, 1.0, dz=-5)
k = 0
for seg in range(len(RIVIERE) - 1):                                # rochers moussus sur les berges
    p, q = RIVIERE[seg], RIVIERE[seg + 1]
    for t in (0.2, 0.55, 0.85):
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        nx, ny = -(q[1] - p[1]), q[0] - p[0]; L = math.hypot(nx, ny); nx, ny = nx / L, ny / L
        cote = random.choice((-1, 1)); x += nx * cote * random.uniform(230, 300); y += ny * cote * random.uniform(230, 300)
        if abs(x + 2000) < 350 or abs(x) > 2900 or abs(y) > 2900: continue
        if d_arene(x, y) < 160 or d_chemin(x, y) < 140 or d_plat(x, y) < 60: continue
        k += 1; poser("Berge_Rocher%d" % k, random.choice(ROCHERS + [N + "boulder_01/boulder_01_1k/StaticMeshes/boulder_01_1k"]), x, y, random.uniform(1.0, 1.8), dz=-15)
TR = N + "dead_tree_trunk_02/dead_tree_trunk_02_1k/StaticMeshes/dead_tree_trunk_02_1k"
for i, (x, y) in enumerate(((-900, -350), (-400, -1500), (-2350, 300), (-900, 1250), (-2700, 2300), (600, -900), (-300, 2200))):
    if d_arene(x, y) < 200 or d_chemin(x, y) < 150: continue
    poser("Tronc_Couche%d" % (i + 1), TR, x, y, random.uniform(1.0, 1.4), dz=-10, dossier="Troncs")

# ---------------- vegetation (foliage) ----------------
def type_foliage(mesh_path, collision):
    nom = "FT_" + mesh_path.split("/")[-1]; path = "/Game/Jungle/Foliage/" + nom
    ft = unreal.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset(nom, "/Game/Jungle/Foliage", unreal.FoliageType_InstancedStaticMesh, unreal.FoliageType_InstancedStaticMeshFactory())
    mesh = unreal.load_asset(mesh_path); assert mesh, mesh_path
    ft.set_editor_property("mesh", mesh); ft.set_editor_property("collision_with_world", False)
    if collision:
        b = mesh.get_editor_property("body_setup")
        if b: b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); EAL.save_loaded_asset(mesh, False)
    EAL.save_loaded_asset(ft, False); return ft
def nat(nom, sub): return N + "%s/%s_1k/StaticMeshes/%s" % (nom, nom, sub)
ARBRES = [type_foliage(nat("island_tree_0%d" % i, "island_tree_0%d_1k" % i), True) for i in (1, 2, 3)] + \
         [type_foliage(nat("tree_small_02", "tree_small_02_1k"), True)]
GEANT = [type_foliage("/Game/Jungle/Nature/HighPoly_Tree_Model/Meshes/SM_HP_Tree", True)]
CALATHEA = [type_foliage(nat("calathea_orbifolia_01", "calathea_orbifolia_01_" + c), False) for c in "abc"]
ANTHURIUM = [type_foliage(nat("anthurium_botany_01", "anthurium_botany_01_" + c), False) for c in ("a", "b", "c")] + \
            [type_foliage(nat("anthurium_botany_01", "anthurium_botany_04_d"), False)]
FOUGERE = [type_foliage(nat("fern_02", "fern_02_" + c), False) for c in "abcd"] + \
          [type_foliage("/Game/Jungle/Nature/PN_Fern/Meshes/fern_0%d_01" % i, False) for i in (1, 2, 5)]
PACHIRA = [(type_foliage(nat("pachira_aquatica_01", "pachira_aquatica_01_bark_" + c), False),
            type_foliage(nat("pachira_aquatica_01", "pachira_aquatica_01_leaves_" + c), False)) for c in "acd"]

def libre(x, y, mc, mr, mz):
    if abs(x) > 3150 or abs(y) > 3150: return False
    if d_chemin(x, y) < mc: return False
    if dist_ligne(x, y, RIVIERE) < mr: return False
    if dist_seg(x, y, (-2000, 120), (-2000, 700)) < mc: return False
    if d_arene(x, y) < max(mz, 90): return False                      # jamais dans les arenes (murs de pierre a 450)
    if abs(x + 1800) < 620 and 2330 < y < 2990: return False          # ni sur le temple et son parvis
    if d_plat(x, y) < mz * 0.6: return False
    return True
inst = {}
def plante(ft, x, y, smin, smax, dz=-3):
    s = random.uniform(smin, smax)
    inst.setdefault(ft, []).append(unreal.Transform(V(x, y, hauteur(x, y) + dz), R(0, random.uniform(0, 360), 0), V(s, s, s)))
def pachira(x, y, smin, smax):
    b, l = random.choice(PACHIRA); s = random.uniform(smin, smax); yaw = random.uniform(0, 360); z = hauteur(x, y) - 3
    for ft in (b, l): inst.setdefault(ft, []).append(unreal.Transform(V(x, y, z), R(0, yaw, 0), V(s, s, s)))

# arbres : bien moins nombreux, en bosquets, clairieres ouvertes
for gx in range(-3000, 3001, 520):
    for gy in range(-3000, 3001, 520):
        x, y = gx + random.uniform(-200, 200), gy + random.uniform(-200, 200)
        if not libre(x, y, 420, 380, 260): continue
        bord = max(abs(x), abs(y)) > 2500
        if random.random() > (0.8 if bord else 0.42): continue
        if random.random() < 0.1 and libre(x, y, 800, 700, 500): plante(GEANT[0], x, y, 0.36, 0.48)
        else: plante(random.choice(ARBRES), x, y, 2.2, 3.2)
# sous-bois tropical : grandes feuilles, pachiras, fougeres, en touffes
for gx in range(-3100, 3101, 240):
    for gy in range(-3100, 3101, 240):
        x, y = gx + random.uniform(-100, 100), gy + random.uniform(-100, 100)
        if not libre(x, y, 160, 260, 60): continue
        r = random.random()
        if r < 0.10: pachira(x, y, 1.8, 2.6)
        elif r < 0.30: plante(random.choice(CALATHEA), x, y, 3.5, 5.5)
        elif r < 0.48: plante(random.choice(ANTHURIUM), x, y, 2.5, 4.0)
        elif r < 0.66: plante(random.choice(FOUGERE), x, y, 2.2, 3.2)
# bordure des arenes : un rideau de grandes feuilles (pas d'arbres dedans)
MURS = [((-2370, -2270, -1470, -1370), [(-1470, -1820), (-1920, -1370)]),
        ((-2250, 1450, -1350, 2350), [(-1800, 1450), (-1800, 2350)])]
def perimetre(x0, y0, x1, y1, pas_, decal):
    x0, y0, x1, y1 = x0 - decal, y0 - decal, x1 + decal, y1 + decal; pts = []
    for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        n = max(1, int(math.hypot(bx - ax, by - ay) // pas_)); pts += [(ax + (bx - ax) * k / n, ay + (by - ay) * k / n) for k in range(n)]
    return pts
for (x0, y0, x1, y1), portes in MURS:
    # (l'ancien rideau de feuilles geantes contre les murs est retire : les murs de pierre bordent l'arene,
    #  et ses feuilles debordaient a l'interieur)
    for x, y in perimetre(x0, y0, x1, y1, 150, 170):                   # quelques plantes au pied des murs, cote exterieur
        if min(math.hypot(x - px, y - py) for px, py in portes) < 330: continue
        if random.random() < 0.45: plante(random.choice(FOUGERE + ANTHURIUM), x, y, 2.0, 3.0)
    for x, y in perimetre(x0, y0, x1, y1, 420, 330):
        if min(math.hypot(x - px, y - py) for px, py in portes) < 420: continue
        if random.random() < 0.6: plante(random.choice(ARBRES), x, y, 2.4, 3.2)

for ft, ts in inst.items():
    unreal.InstancedFoliageActor.add_instances(W, ft, ts)
print("foliage:", {ft.get_name(): len(ts) for ft, ts in inst.items()}, "total", sum(len(t) for t in inst.values()))

# ---------------- lumiere chaude de jungle ----------------
for a in EA.get_all_level_actors():
    if isinstance(a, unreal.DirectionalLight):
        a.set_actor_rotation(R(-38, 40, 0), False)
        c = a.get_component_by_class(unreal.DirectionalLightComponent)
        c.set_light_color(LC(1.0, 0.85, 0.62)); c.set_intensity(8.0)
        for k, v in (("enable_light_shaft_bloom", True), ("bloom_scale", 0.25)):
            try: c.set_editor_property(k, v)
            except Exception as e: print("soleil", k, str(e)[:50])
    if isinstance(a, unreal.ExponentialHeightFog):
        c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        for k, v in (("fog_density", 0.02), ("fog_height_falloff", 0.35), ("start_distance", 400.0),
                     ("fog_inscattering_luminance", LC(0.10, 0.13, 0.08)), ("enable_volumetric_fog", True), ("volumetric_fog_scattering_distribution", 0.6)):
            try: c.set_editor_property(k, v)
            except Exception as e: print("brume", k, str(e)[:50])
pp = EA.spawn_actor_from_class(unreal.PostProcessVolume, V(0, 0, 0), R(0, 0, 0))
pp.set_actor_label("PostProcess_Jungle"); pp.tags = [TAG]; pp.set_folder_path("Decor"); pp.set_editor_property("unbound", True)
st = pp.get_editor_property("settings")
for k, v in (("override_auto_exposure_bias", True), ("auto_exposure_bias", -0.8),
             ("override_color_saturation", True), ("color_saturation", unreal.Vector4(1.12, 1.12, 1.12, 1.0)),
             ("override_white_temp", True), ("white_temp", 5600.0),
             ("override_motion_blur_amount", True), ("motion_blur_amount", 0.0),
             ("override_vignette_intensity", True), ("vignette_intensity", 0.45)):
    try: st.set_editor_property(k, v)
    except Exception as e: print("pp", k, str(e)[:60])
pp.set_editor_property("settings", st)

print("niveau sauve", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
