"""Place les acteurs de jeu pour les arenes agrandies (a lancer apres niveau_v3.py et ruines_v2.py). Rejouable."""
import unreal
assert not unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(), "PIE"
EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
V = unreal.Vector
TAG = "JeuArenes"

ZONES = {
    "Z1": dict(c=(-1500, -1650), demi=800, entree=(800, 0), sortie=(0, 800), apparition=(-690, -650),
               table=[1, 2, 2, 2, 2, 3], gemmes=[(-700, 700), (-700, -700), (100, -380)], coffre=(0, -700), de_z=300),
    "Z2": dict(c=(-1800, 1620), demi=650, entree=(0, -650), sortie=(0, 650), apparition=(0, -250),
               table=[2, 2, 2, 2, 3, 3], gemmes=[(-520, 520), (520, 0), (-520, -520)], coffre=(520, 520), de_z=420),
}
TOTEM = (-1850, 830)

par_label = {a.get_actor_label(): a for a in EA.get_all_level_actors()}
for a in list(par_label.values()):
    if a.actor_has_tag(TAG):
        EA.destroy_actor(a)

def tr(base, x, y, z):
    t = unreal.Transform(); t.translation = V(x, y, z); t.rotation = base.rotation; t.scale3d = base.scale3d
    return t

for zn, z in ZONES.items():
    cx, cy = z["c"]; d = z["demi"]
    ar = par_label[zn + "_Arena"]
    ar.set_actor_location(V(cx, cy, 50), False, False)
    ar.set_editor_property("TransformEntree", tr(ar.get_editor_property("TransformEntree"), z["entree"][0], z["entree"][1], 100))
    ar.set_editor_property("TransformSortie", tr(ar.get_editor_property("TransformSortie"), z["sortie"][0], z["sortie"][1], 100))
    ar.set_editor_property("PositionApparition", V(z["apparition"][0], z["apparition"][1], 50))
    ar.set_editor_property("TableRhinos", z["table"])
    for c in ar.get_components_by_class(unreal.BoxComponent):
        if c.get_name() == "ZoneEntree":
            c.modify(); c.set_box_extent(V(d - 110, d - 110, 150))
    # le script de construction ne se relance pas depuis Python : on pose les composants nous-memes
    for c in ar.get_components_by_class(unreal.SceneComponent):
        n = c.get_name()
        if n in ("LianesEntree", "LianesSortie"):
            c.modify(); c.set_relative_transform(ar.get_editor_property("Transform" + ("Entree" if n == "LianesEntree" else "Sortie")), False, False)
        if n == "SpawnRhino":
            c.modify(); c.set_relative_location(ar.get_editor_property("PositionApparition"), False, False)
    par_label[zn + "_De"].set_actor_location(V(cx, cy, z["de_z"]), False, False)
    for i, (gx, gy) in enumerate(z["gemmes"]):
        par_label["%s_Gemme%d" % (zn, i + 1)].set_actor_location(V(cx + gx, cy + gy, 0), False, False)
    par_label[zn + "_Coffre"].set_actor_location(V(cx + z["coffre"][0], cy + z["coffre"][1], 0), False, False)
    # volume de navigation : les ennemis calculent leur chemin autour des murs
    nv = EA.spawn_actor_from_class(unreal.NavMeshBoundsVolume, V(cx, cy, 100), unreal.Rotator())
    nv.set_actor_scale3d(V((d + 150) * 2 / 200.0, (d + 150) * 2 / 200.0, 4.0))
    nv.set_actor_label(zn + "_Navigation"); nv.tags = [TAG]; nv.set_folder_path("Jeu")
    print(zn, "place : arene", ar.get_actor_location(), "zone", d - 110)

par_label["Totem_Zone2"].set_actor_location(V(TOTEM[0], TOTEM[1], 0), False, False)
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
unreal.SystemLibrary.execute_console_command(w, "RebuildNavigation")
print("niveau sauve", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
