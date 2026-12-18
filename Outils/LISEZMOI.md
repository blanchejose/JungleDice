# Outils (scripts Python de l'editeur)

A lancer dans l'editeur Unreal (Python), dans cet ordre, pour reconstruire le niveau L_Jungle :

1. `niveau_v3.py` : terrain, riviere, chemins, vegetation.
2. `ruines_v2.py` : murs des arenes (ruines en zone 1, labyrinthe en zone 2) et temple.
3. `arenes_jeu.py` : arenes, lianes, des, gemmes, coffres, volumes de navigation.

Puis Build > Build Paths pour la navigation. `bpkit.py` sert a construire et ranger les graphes Blueprint par script.

`teinte_jaguar.py` (hors editeur, Python + Pillow) : recolore la texture du leopard en jaguar (T_Jaguar_Diffuse).
