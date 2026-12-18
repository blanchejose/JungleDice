"""Arenes en pierre en ruine (portes d'entree et de sortie) et temple a etages, textures CC0 Poly Haven. Rejouable."""
import unreal, math, random
assert not unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(), "PIE"
EAL = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); ME = unreal.MaterialEditingLibrary
EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LC = unreal.LinearColor; V = unreal.Vector
def R(pitch=0, yaw=0, roll=0): return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)
random.seed(11)
TAG = "Ruines"; N = "/Game/Jungle/Nature/"
CUBE = unreal.load_asset("/Engine/BasicShapes/Cube")
CYL = unreal.load_asset("/Engine/BasicShapes/Cylinder")

# ---------------- materiaux : projection monde (pas d'etirement sur les cubes) ----------------
def tex(path, normal=False, masque=False):
    t = unreal.load_asset(path); assert t, path
    if normal: t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP); t.set_editor_property("srgb", False)
    if masque: t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS); t.set_editor_property("srgb", False)
    EAL.save_loaded_asset(t, False); return t
def mat_vide(nom):
    path = "/Game/Jungle/Materials/" + nom
    if EAL.does_asset_exist(path):
        m = unreal.load_asset(path); ME.delete_all_material_expressions(m)
    else:
        m = AT.create_asset(nom, "/Game/Jungle/Materials", unreal.Material, unreal.MaterialFactoryNew())
    return m
def expr(m, cls, x, y, **props):
    e = ME.create_material_expression(m, cls, x, y)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e
def lien(a, ao, b, bi):
    assert ME.connect_material_expressions(a, ao, b, bi), "lien %s.%s -> %s.%s" % (a.get_name(), ao, b.get_name(), bi)

WAT = unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedTexture")
WAN = unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedNormal")
assert WAT and WAN

def jeu_textures(nom):
    b = N + nom + "/" + nom + "_"
    return tex(b + "diff_2k"), tex(b + "nor_gl_2k", normal=True), tex(b + "arm_2k", masque=True)

def projete(m, t, taille, x, y, normale=False):
    to = expr(m, unreal.MaterialExpressionTextureObject, x - 250, y, texture=t)
    if normale: to.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    elif t.get_editor_property("compression_settings") == unreal.TextureCompressionSettings.TC_MASKS:
        to.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    f = expr(m, unreal.MaterialExpressionMaterialFunctionCall, x, y); f.set_material_function(WAN if normale else WAT)
    sz = expr(m, unreal.MaterialExpressionConstant3Vector, x - 250, y + 80, constant=LC(taille, taille, taille))
    lien(to, "", f, "TextureObject"); lien(sz, "", f, "TextureSize")
    return f

def materiau_pierre(nom, base, mousse, taille_b, taille_m, seuil):
    """Pierre projetee en coordonnees monde ; mousse sur les faces du dessus et pres du sol."""
    m = mat_vide(nom); m.set_editor_property("tangent_space_normal", False)
    bd, bn, bm = jeu_textures(base); md, mn, mm = jeu_textures(mousse)
    fbd = projete(m, bd, taille_b, -900, -700); fbn = projete(m, bn, taille_b, -900, -400, True); fbm = projete(m, bm, taille_b, -900, -100)
    fmd = projete(m, md, taille_m, -900, 200); fmn = projete(m, mn, taille_m, -900, 500, True); fmm = projete(m, mm, taille_m, -900, 800)
    # masque de mousse : normale vers le haut + bas des murs
    vn = expr(m, unreal.MaterialExpressionVertexNormalWS, -1300, 1100)
    nz = expr(m, unreal.MaterialExpressionComponentMask, -1150, 1100, r=False, g=False, b=True, a=False); lien(vn, "", nz, "")
    s1 = expr(m, unreal.MaterialExpressionSubtract, -1000, 1100, const_b=seuil); lien(nz, "", s1, "A")
    k1 = expr(m, unreal.MaterialExpressionMultiply, -850, 1100, const_b=4.0); lien(s1, "", k1, "A")
    wp = expr(m, unreal.MaterialExpressionWorldPosition, -1300, 1300)
    wz = expr(m, unreal.MaterialExpressionComponentMask, -1150, 1300, r=False, g=False, b=True, a=False); lien(wp, "", wz, "")
    d2 = expr(m, unreal.MaterialExpressionDivide, -1000, 1300, const_b=-120.0); lien(wz, "", d2, "A")
    a2 = expr(m, unreal.MaterialExpressionAdd, -850, 1300, const_b=0.55); lien(d2, "", a2, "A")
    mx = expr(m, unreal.MaterialExpressionMax, -700, 1200); lien(k1, "", mx, "A"); lien(a2, "", mx, "B")
    # variation : la mousse suit le relief de la pierre (canal AO) pour ne pas faire une tache uniforme
    ao = expr(m, unreal.MaterialExpressionComponentMask, -700, 1400, r=True, g=False, b=False, a=False); lien(fbm, "XYZ Texture", ao, "")
    var = expr(m, unreal.MaterialExpressionMultiply, -550, 1300); lien(mx, "", var, "A"); lien(ao, "", var, "B")
    sat = expr(m, unreal.MaterialExpressionSaturate, -400, 1300); lien(var, "", sat, "")
    def mel(a, b, x, y, ca="XYZ Texture", cb="XYZ Texture"):
        l = expr(m, unreal.MaterialExpressionLinearInterpolate, x, y); lien(a, ca, l, "A"); lien(b, cb, l, "B"); lien(sat, "", l, "Alpha"); return l
    col = mel(fbd, fmd, -300, -600); nor = mel(fbn, fmn, -300, -300)
    rb = expr(m, unreal.MaterialExpressionComponentMask, -500, 0, r=False, g=True, b=False, a=False); lien(fbm, "XYZ Texture", rb, "")
    rm = expr(m, unreal.MaterialExpressionComponentMask, -500, 100, r=False, g=True, b=False, a=False); lien(fmm, "XYZ Texture", rm, "")
    rough = expr(m, unreal.MaterialExpressionLinearInterpolate, -300, 0); lien(rb, "", rough, "A"); lien(rm, "", rough, "B"); lien(sat, "", rough, "Alpha")
    sombre = expr(m, unreal.MaterialExpressionMultiply, -150, -600, const_b=0.85); lien(col, "", sombre, "A")
    ME.connect_material_property(sombre, "", unreal.MaterialProperty.MP_BASE_COLOR)
    ME.connect_material_property(nor, "", unreal.MaterialProperty.MP_NORMAL)
    ME.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    ME.connect_material_property(ao, "", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    ME.recompile_material(m); EAL.save_loaded_asset(m, False); return m

M_PIERRE = materiau_pierre("M_PierreRuine", "stone_block_wall", "mossy_rock", 260.0, 300.0, 0.6)
M_DALLES = materiau_pierre("M_DallesRuine", "mossy_cobblestone", "mossy_rock", 220.0, 300.0, 0.97)

m = mat_vide("M_Sombre")                                   # interieur du sanctuaire
c = expr(m, unreal.MaterialExpressionConstant3Vector, -300, 0, constant=LC(0.004, 0.004, 0.003))
ME.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR); ME.recompile_material(m); EAL.save_loaded_asset(m, False); M_SOMBRE = m

# ---------------- nettoyage ----------------
for a in EA.get_all_level_actors():
    if a.actor_has_tag(TAG): EA.destroy_actor(a)

def bloc(label, cx, cy, z0, sx, sy, sz, yaw=0.0, mat=None, collision=True, dossier="Ruines", pitch=0.0, mesh=None):
    """Bloc de sx*sy*sz (cm), pose avec sa base a z0."""
    a = EA.spawn_actor_from_object(mesh or CUBE, V(cx, cy, z0 + sz / 2.0), R(pitch=pitch, yaw=yaw))
    a.set_actor_scale3d(V(sx / 100.0, sy / 100.0, sz / 100.0)); a.set_actor_label(label); a.tags = [TAG]; a.set_folder_path(dossier)
    c = a.static_mesh_component; c.set_material(0, mat or M_PIERRE)
    if not collision: c.set_collision_profile_name("NoCollision")
    return a

def objet(label, path, x, y, z, s=1.0, yaw=None, dossier="Ruines"):
    a = EA.spawn_actor_from_object(unreal.load_asset(path), V(x, y, z), R(yaw=random.uniform(0, 360) if yaw is None else yaw))
    a.set_actor_scale3d(V(s, s, s)); a.set_actor_label(label); a.tags = [TAG]; a.set_folder_path(dossier); return a

def feu(label, x, y, z, dossier):
    l = EA.spawn_actor_from_class(unreal.PointLight, V(x, y, z), R())
    c = l.point_light_component if hasattr(l, "point_light_component") else l.get_component_by_class(unreal.PointLightComponent)
    c.set_editor_property("intensity", 18.0); c.set_editor_property("light_color", unreal.Color(r=255, g=150, b=70, a=255))
    c.set_editor_property("attenuation_radius", 450.0); c.set_editor_property("cast_shadows", False)
    l.set_actor_label(label); l.tags = [TAG]; l.set_folder_path(dossier); return l

VASE = N + "antique_ceramic_vase_01/antique_ceramic_vase_01_1k/StaticMeshes/antique_ceramic_vase_01_1k"
POT = N + "ceramic_pot/ceramic_pot_1k/StaticMeshes/ceramic_pot_1k"
OR = N + "brass_vase_01/brass_vase_01_1k/StaticMeshes/brass_vase_01_1k"

# ---------------- arenes ----------------
# v3 (2026-12-10) : arenes agrandies pour un vrai combat ; les murs de pierre bloquent eux-memes
# (joueur, ennemis, balles), il n'y a plus de murs invisibles Z*_Mur.
EP = 70; PORTE = 300
ARENES = {"Z1": (-1500, -1650, 800, {"E": "Entree", "N": "Sortie"}),       # ruines ouvertes
          "Z2": (-1800, 1620, 650, {"S": "Entree", "N": "Sortie"})}        # petit labyrinthe

def mur(nom, x0, y0, x1, y1, dossier, hmin=290, hmax=340, ep=EP):
    """Mur en blocs de ~150 cm de x0,y0 a x1,y1, sommet irregulier (ruine), avec collision."""
    L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(round(L / 150.0))); yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
    for i in range(n):
        t = (i + 0.5) / n; cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        h = random.uniform(hmin, hmax) if random.random() > 0.18 else random.uniform(hmin - 60, hmin)
        bloc("%s_%d" % (nom, i), cx + random.uniform(-3, 3), cy + random.uniform(-3, 3), -30, L / n + 6, ep + random.uniform(-6, 10), h + 30,
             yaw + random.uniform(-1.0, 1.0), collision=True, dossier=dossier)
        if random.random() < 0.35:                                         # pierre de couronnement
            bloc("%s_c%d" % (nom, i), cx, cy, h, L / n * 0.8, EP + 16, 22, yaw + random.uniform(-3, 3), collision=False, dossier=dossier)

def porte(nom, cx, cy, axe_x, role, dossier):
    """Deux piliers + linteau autour d'une ouverture de PORTE cm. axe_x : le mur suit l'axe X."""
    for sgn in (-1, 1):
        px, py = (cx + sgn * (PORTE / 2 + 55), cy) if axe_x else (cx, cy + sgn * (PORTE / 2 + 55))
        bloc("%s_Pilier%d" % (nom, sgn), px, py, -30, 110, 110, 450, dossier=dossier)
        bloc("%s_Base%d" % (nom, sgn), px, py, -10, 140, 140, 40, dossier=dossier)
    bloc("%s_Linteau" % nom, cx, cy, 420, (PORTE + 240) if axe_x else 130, 130 if axe_x else (PORTE + 240), 80, dossier=dossier)
    bloc("%s_Seuil" % nom, cx, cy, -14, PORTE if axe_x else 120, 120 if axe_x else PORTE, 18, mat=M_DALLES, collision=False, dossier=dossier)
    # un vase et une flamme de chaque cote, cote exterieur
    return

for zn, (cx, cy, DEMI, portes) in ARENES.items():
    dos = "Ruines/Arene_" + zn
    bloc(zn + "_Sol", cx, cy, -2, 2 * DEMI, 2 * DEMI, 4, mat=M_DALLES, collision=False, dossier=dos)
    cotes = {"S": ((cx - DEMI, cy - DEMI), (cx + DEMI, cy - DEMI)), "N": ((cx - DEMI, cy + DEMI), (cx + DEMI, cy + DEMI)),
             "O": ((cx - DEMI, cy - DEMI), (cx - DEMI, cy + DEMI)), "E": ((cx + DEMI, cy - DEMI), (cx + DEMI, cy + DEMI))}
    for cote, ((x0, y0), (x1, y1)) in cotes.items():
        if cote in portes:
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2; axe_x = (y0 == y1)
            g = PORTE / 2 + 110                                             # place pour les piliers
            if axe_x:
                mur("%s_Mur%s_a" % (zn, cote), x0 + 60, y0, mx - g, y0, dos); mur("%s_Mur%s_b" % (zn, cote), mx + g, y0, x1 - 60, y1, dos)
            else:
                mur("%s_Mur%s_a" % (zn, cote), x0, y0 + 60, x0, my - g, dos); mur("%s_Mur%s_b" % (zn, cote), x0, my + g, x1, y1 - 60, dos)
            porte("%s_Porte%s" % (zn, portes[cote]), mx, my, axe_x, portes[cote], dos)
            # flambeaux de part et d'autre, cote exterieur de la porte
            ox, oy = (0, 120 if cote == "N" else -120) if axe_x else (120 if cote == "E" else -120, 0)
            for sgn in ((-1, 1) if (zn, cote) != ("Z2", "N") else ()):     # Z2 nord : le temple a ses propres braseros
                fx, fy = (mx + sgn * (PORTE / 2 + 170), my + oy) if axe_x else (mx + ox, my + sgn * (PORTE / 2 + 170))
                bloc("%s_Brasero%s%d" % (zn, cote, sgn), fx, fy, -10, 60, 60, 90, dossier=dos)
                objet("%s_Pot%s%d" % (zn, cote, sgn), POT, fx, fy, 80, 1.1, dossier=dos)
                feu("%s_Feu%s%d" % (zn, cote, sgn), fx, fy, 160, dos)
        else:
            mur("%s_Mur%s" % (zn, cote), x0 + (60 if y0 == y1 else 0), y0 + (0 if y0 == y1 else 60), x1 - (60 if y0 == y1 else 0), y1 - (0 if y0 == y1 else 60), dos)
    for i, (sx, sy) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):   # tours d'angle
        bloc("%s_Tour%d" % (zn, i), cx + sx * DEMI, cy + sy * DEMI, -30, 150, 150, 410, collision=True, dossier=dos)
        bloc("%s_TourCap%d" % (zn, i), cx + sx * DEMI, cy + sy * DEMI, 380, 180, 180, 35, collision=False, dossier=dos)
    for i in range(5):                                                      # blocs tombes dehors
        ang = random.uniform(0, 2 * math.pi); r = DEMI + random.uniform(90, 200)
        bloc("%s_Eboulis%d" % (zn, i), cx + math.cos(ang) * r, cy + math.sin(ang) * r, -25, random.uniform(70, 140), random.uniform(50, 80),
             random.uniform(50, 80), random.uniform(0, 90), collision=False, dossier=dos, pitch=random.uniform(-12, 12))

# ---------------- interieur de la zone 1 : ruines ouvertes (couvertures) ----------------
# Coordonnees relatives au centre. Entree a l'est (x=+800), sortie au nord (y=+800), ennemis a l'ouest (x=-650).
# Les murets (220 cm) cachent le joueur des balles ; les allees restent libres pour les charges du rhino.
cx, cy, DEMI, _ = ARENES["Z1"]; dos = "Ruines/Arene_Z1/Couvertures"
MURETS_Z1 = [  # (x, y, longueur, orientation : 0 = le long de X, 90 = le long de Y, hauteur)
    (380, -330, 360, 90, 220), (380, 330, 360, 90, 220),          # pres de l'entree : premier abri
    (-320, -320, 380, 0, 220), (-320, 320, 380, 0, 220),          # ruines centrales
    (-60, 0, 260, 90, 150),                                       # muret bas au centre (on voit par-dessus)
    (100, -620, 300, 0, 240), (100, 620, 300, 0, 240),            # pans de mur au sud et au nord
    (-560, -600, 260, 90, 240), (-560, 600, 260, 90, 240),
]
for i, (x, y, L, yaw, h) in enumerate(MURETS_Z1):
    dx, dy = (L / 2, 0) if yaw == 0 else (0, L / 2)
    mur("Z1_Couvert%d" % i, cx + x - dx, cy + y - dy, cx + x + dx, cy + y + dy, dos, hmin=h, hmax=h + 30, ep=80)
for i, (x, y) in enumerate(((620, -600), (620, 600), (-180, -620), (-180, 620), (150, 0), (230, -230), (230, 230))):
    bloc("Z1_Pilier%d" % i, cx + x, cy + y, -30, 110, 110, random.uniform(330, 420), mesh=CYL, dossier=dos)
    bloc("Z1_PilierBase%d" % i, cx + x, cy + y, -10, 140, 140, 35, dossier=dos)
for i in range(6):                                                         # blocs tombes (petites couvertures basses)
    x, y = random.choice(((450, 0), (-150, -480), (-150, 480), (300, -500), (300, 500), (-420, 0)))
    bloc("Z1_Bloc%d" % i, cx + x + random.uniform(-40, 40), cy + y + random.uniform(-40, 40), -20, random.uniform(90, 140), random.uniform(70, 100),
         random.uniform(70, 100), random.uniform(0, 90), dossier=dos, pitch=random.uniform(-8, 8))

# ---------------- interieur de la zone 2 : petit labyrinthe ----------------
# Grille 5 x 5 de cases de 260 cm. Labyrinthe parfait (parcours en profondeur) puis 2 murs retires pour faire
# des boucles (on peut contourner un ennemi). Entree au sud et sortie au nord, au milieu de la colonne centrale.
cx, cy, DEMI, _ = ARENES["Z2"]; dos = "Ruines/Arene_Z2/Labyrinthe"
NC = 5; CASE = 2 * DEMI / NC
rnd = random.Random(23)
murs = {("v", i, j) for i in range(1, NC) for j in range(NC)} | {("h", i, j) for i in range(NC) for j in range(1, NC)}
vus = {(0, 0)}; pile = [(0, 0)]
while pile:
    i, j = pile[-1]
    voisins = [(a, b) for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)) if 0 <= a < NC and 0 <= b < NC and (a, b) not in vus]
    if not voisins:
        pile.pop(); continue
    a, b = rnd.choice(voisins)
    murs.discard(("v", max(a, i), j) if a != i else ("h", i, max(b, j)))
    vus.add((a, b)); pile.append((a, b))
for m_ in rnd.sample(sorted(murs), 2):                          # boucles
    murs.discard(m_)
murs -= {("h", NC // 2, 3), ("h", NC // 2, 4)}                  # couloir d'apparition des ennemis (colonne centrale, au nord)
x0, y0 = cx - DEMI, cy - DEMI
for (s, i, j) in sorted(murs):
    if s == "v":
        x = x0 + i * CASE; mur("Z2_Laby_V%d_%d" % (i, j), x, y0 + j * CASE + 20, x, y0 + (j + 1) * CASE - 20, dos, hmin=260, hmax=300, ep=60)
    else:
        y = y0 + j * CASE; mur("Z2_Laby_H%d_%d" % (i, j), x0 + i * CASE + 20, y, x0 + (i + 1) * CASE - 20, y, dos, hmin=260, hmax=300, ep=60)
for i in range(1, NC):                                          # piliers aux croisements
    for j in range(1, NC):
        bloc("Z2_Laby_Pilier%d_%d" % (i, j), x0 + i * CASE, y0 + j * CASE, -30, 80, 80, 330, dossier=dos)
murs_v = [m_ for m_ in murs if m_[0] == "v"]; murs_h = [m_ for m_ in murs if m_[0] == "h"]
print("labyrinthe :", len(murs_v), "murs verticaux,", len(murs_h), "murs horizontaux")

# ---------------- temple a etages ----------------
TX = -1800; DOS_T = "Ruines/Temple"; FOND = 2955
ETAGES = [(-40, 130, 1000, 420), (90, 105, 840, 360), (195, 100, 680, 310), (295, 95, 560, 260)]   # (z0, h, largeur, profondeur)
for i, (z0, h, lg, pf) in enumerate(ETAGES):
    bloc("Temple_Etage%d" % (i + 1), TX, FOND - pf / 2, z0, lg, pf, h, dossier=DOS_T)
    bloc("Temple_Corniche%d" % (i + 1), TX, FOND - pf / 2 - 6, z0 + h - 14, lg + 24, pf + 12, 18, dossier=DOS_T)
haut = ETAGES[-1][0] + ETAGES[-1][1]                                        # 390
# sanctuaire au sommet, porte face au sud
SY0 = FOND - ETAGES[-1][3] + 20; SY1 = FOND - 10; SL = 420; SH = 290; PO = 180   # PO : largeur de la porte
bloc("Sanctuaire_Fond", TX, SY1 - 20, haut, SL, 40, SH, dossier=DOS_T)
for sgn in (-1, 1):
    bloc("Sanctuaire_Cote%d" % sgn, TX + sgn * (SL / 2 - 25), (SY0 + SY1) / 2, haut, 50, SY1 - SY0, SH, dossier=DOS_T)
    bloc("Sanctuaire_Jambage%d" % sgn, TX + sgn * ((SL / 2 - 50 + PO / 2) / 2), SY0 + 25, haut, SL / 2 - 50 - PO / 2, 50, SH, dossier=DOS_T)
bloc("Sanctuaire_Linteau", TX, SY0 + 25, haut + 215, SL - 40, 64, SH - 215, dossier=DOS_T)
bloc("Sanctuaire_Sol", TX, (SY0 + SY1) / 2, haut - 2, SL - 100, SY1 - SY0 - 40, 4, mat=M_DALLES, collision=False, dossier=DOS_T)
bloc("Sanctuaire_Socle", TX, SY1 - 95, haut, 80, 80, 75, dossier=DOS_T)
# porte de pierre (Blueprint) : descend dans le sol quand le joueur arrive en haut de l'escalier
pt = EA.spawn_actor_from_class(unreal.load_class(None, "/Game/Jungle/Blueprints/Monde/BP_PorteTemple.BP_PorteTemple_C"), V(TX, SY0 + 25, haut), R())
pt.set_actor_label("Temple_Porte"); pt.tags = [TAG]; pt.set_folder_path(DOS_T)
bloc("Sanctuaire_Toit", TX, (SY0 + SY1) / 2, haut + SH, SL + 60, SY1 - SY0 + 50, 40, dossier=DOS_T)
bloc("Sanctuaire_Toit2", TX, (SY0 + SY1) / 2 + 10, haut + SH + 40, SL - 60, SY1 - SY0 - 10, 50, dossier=DOS_T)
bloc("Sanctuaire_Crete", TX, (SY0 + SY1) / 2 + 20, haut + SH + 90, SL - 160, 40, 130, dossier=DOS_T)
# grand escalier central + rampes laterales inclinees
# Il commence juste apres la sortie de l'arene 2 (mur nord a y=2309) pour etre le moins raide possible.
# Les marches ne bloquent pas le joueur : il marche sur une rampe invisible qui passe par le nez des marches
# (pente 47,7 deg, praticable car BP_Joueur a WalkableFloorAngle = 50).
Y_BAS = 2340; Y_HAUT = FOND - ETAGES[-1][3]; NM = 24; LE = 240
for i in range(NM):
    zt = haut * (i + 1) / NM; y0 = Y_BAS + (Y_HAUT - Y_BAS) * i / NM
    m_ = bloc("Temple_Marche%02d" % i, TX, (y0 + Y_HAUT + 40) / 2, -10, LE, Y_HAUT + 40 - y0, zt + 10, dossier=DOS_T)
    m_.static_mesh_component.set_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN, unreal.CollisionResponseType.ECR_IGNORE)
pas = (Y_HAUT - Y_BAS) / NM
y_a, y_b = Y_BAS - pas, Y_BAS + pas * (NM - 1)                              # du sol au nez de la derniere marche
p_ = math.atan2(haut, y_b - y_a); L_ = math.hypot(haut, y_b - y_a); EP_ = 20
rp = EA.spawn_actor_from_object(CUBE, V(TX, (y_a + y_b) / 2 + math.sin(p_) * EP_ / 2, haut / 2 - math.cos(p_) * EP_ / 2), R(pitch=math.degrees(p_), yaw=90))
rp.set_actor_scale3d(V(L_ / 100.0, LE / 100.0, EP_ / 100.0)); rp.set_actor_label("Temple_EscalierRampe"); rp.tags = [TAG]; rp.set_folder_path(DOS_T)
c_ = rp.static_mesh_component
c_.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
c_.set_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN, unreal.CollisionResponseType.ECR_BLOCK)
c_.set_editor_property("hidden_in_game", True); c_.set_editor_property("cast_shadow", False); rp.set_actor_hidden_in_game(True)
pente = math.degrees(math.atan2(haut, Y_HAUT - Y_BAS)); lr = math.hypot(haut, Y_HAUT - Y_BAS)
for sgn in (-1, 1):                                                         # rampes inclinees le long de l'escalier
    bloc("Temple_Rampe%d" % sgn, TX + sgn * (LE / 2 + 30), (Y_BAS + Y_HAUT) / 2, haut / 2 - 30, lr + 20, 60, 60, yaw=90, pitch=pente, dossier=DOS_T)
# parvis et offrandes : la sortie de l'arene 2 (y=2350) donne directement au pied de l'escalier, dans la zone de depot
bloc("Temple_Parvis", TX, 2490, -6, 900, 260, 10, mat=M_DALLES, collision=False, dossier=DOS_T)
objet("Temple_Idole", OR, TX, SY1 - 95, haut + 75, 2.2, yaw=0, dossier=DOS_T)
for i, dx in enumerate((-110, 110)):
    objet("Temple_VaseSanctuaire%d" % i, VASE, TX + dx, SY1 - 80, haut, 1.6, dossier=DOS_T)
for sgn in (-1, 1):                                                         # obelisques + braseros au pied de l'escalier
    bloc("Temple_Obelisque%d" % sgn, TX + sgn * 330, 2470, -20, 90, 90, 330, dossier=DOS_T)
    bloc("Temple_ObeliskCap%d" % sgn, TX + sgn * 330, 2470, 310, 120, 120, 30, dossier=DOS_T)
    bloc("Temple_Brasero%d" % sgn, TX + sgn * 240, 2450, -10, 70, 70, 100, dossier=DOS_T)
    objet("Temple_PotFeu%d" % sgn, POT, TX + sgn * 240, 2450, 90, 1.2, dossier=DOS_T)
    feu("Temple_Feu%d" % sgn, TX + sgn * 240, 2450, 170, DOS_T)
    for j in range(3):
        objet("Temple_Jarre%d_%d" % (sgn, j), VASE, TX + sgn * random.uniform(420, 500), random.uniform(2540, 2610), 0, random.uniform(1.2, 1.8), dossier=DOS_T)
for i, (z0, h, lg, pf) in enumerate(ETAGES[:3]):                            # jarres posees sur les etages
    for sgn in (-1, 1):
        objet("Temple_JarreEtage%d_%d" % (i, sgn), VASE, TX + sgn * (lg / 2 - 60), FOND - pf + 25, z0 + h, 1.4, dossier=DOS_T)
feu("Temple_FeuSanctuaire", TX, SY1 - 120, haut + 170, DOS_T)
# la jungle reprend le temple : plantes sur les gradins et au pied
def nat(nom, sub): return N + "%s/%s_1k/StaticMeshes/%s" % (nom, nom, sub)
PLANTES = [nat("fern_02", "fern_02_" + c) for c in "abcd"] + [nat("anthurium_botany_01", "anthurium_botany_01_" + c) for c in "abc"]
for i, (z0, h, lg, pf) in enumerate(ETAGES):
    for k in range(7 - i):
        sgn = random.choice((-1, 1)); x = TX + sgn * random.uniform(LE / 2 + 80, lg / 2 - 30)
        objet("Temple_Plante%d_%d" % (i, k), random.choice(PLANTES), x, FOND - pf + random.uniform(8, 30), z0 + h, random.uniform(0.9, 1.4), dossier=DOS_T)
for k in range(10):
    sgn = random.choice((-1, 1))
    objet("Temple_PlantePied%d" % k, random.choice(PLANTES), TX + sgn * random.uniform(380, 520), random.uniform(2560, 2620), 0, random.uniform(1.1, 1.6), dossier=DOS_T)

# pas de vegetation dans les arenes ni sur le temple
ZONES_VIDES = [(cx - d - 60, cx + d + 60, cy - d - 60, cy + d + 60) for cx, cy, d, _ in ARENES.values()] + [(TX - 560, TX + 560, 2360, 2980)]
retire = 0
for ifa in [a for a in EA.get_all_level_actors() if isinstance(a, unreal.InstancedFoliageActor)]:
    for c in ifa.get_components_by_class(unreal.InstancedStaticMeshComponent):
        idx = []
        for i in range(c.get_instance_count()):
            p = c.get_instance_transform(i, True).translation
            if any(x0 < p.x < x1 and y0 < p.y < y1 for x0, x1, y0, y1 in ZONES_VIDES): idx.append(i)
        if idx: c.remove_instances(idx); retire += len(idx)
print("plantes retirees", retire)

# cacher le socle et la statue grise du Blueprint du temple (gardes pour la logique)
for a in EA.get_all_level_actors():
    if a.get_class().get_name() == "BP_Temple_C":
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            c.set_editor_property("hidden_in_game", True); c.set_visibility(False, False); c.set_collision_profile_name("NoCollision")
        # la zone de depot des gemmes passe dans le sanctuaire, devant l'idole (on y entre par la porte, qui exige 10 gemmes)
        a.set_actor_location(V(TX, SY0 + 85, haut), False, False)
        for c in a.get_components_by_class(unreal.BoxComponent): c.set_box_extent(V(SL / 2 - 70, 75, 120))
        for c in a.get_components_by_class(unreal.TextRenderComponent):                  # au-dessus de l'idole, devant elle
            c.set_editor_property("relative_location", V(0, 15, 253)); c.set_editor_property("world_size", 14.0)
        print("temple BP : socle et statue caches, zone de depot dans le sanctuaire")

print("niveau sauve", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
print("RUINES OK", len([a for a in EA.get_all_level_actors() if a.actor_has_tag(TAG)]), "acteurs")
