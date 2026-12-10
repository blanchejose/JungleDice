"""Outils pour construire et ranger des graphes Blueprint depuis Python."""
import unreal
B = unreal.BlueprintEditorLibrary; G = unreal.BlueprintGraphEditor; P = unreal.BlueprintGraphPinLibrary
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
SBF = unreal.SubobjectDataBlueprintFunctionLibrary
EXEC = "exec"
GS = "/Script/Engine.GameplayStatics:"
KS = "/Script/Engine.KismetSystemLibrary:"
KM = "/Script/Engine.KismetMathLibrary:"
KStr = "/Script/Engine.KismetStringLibrary:"
KT = "/Script/Engine.KismetTextLibrary:"

def title(n): return str(B.get_node_title(n)).replace("\n", " | ")
def pname(p): return str(P.get_pin_name(p))
def is_exec(p): return "exec" in str(P.get_pin_type_display_string(p)).lower()
def is_out(p): return P.get_pin_direction(p) == unreal.EdGraphPinDirection.EGPD_OUTPUT

# ---------- types ----------
class T:
    bool = staticmethod(lambda: B.get_basic_type_by_name("bool"))
    int = staticmethod(lambda: B.get_basic_type_by_name("int"))
    float = staticmethod(lambda: B.get_basic_type_by_name("real"))
    string = staticmethod(lambda: B.get_basic_type_by_name("string"))
    text = staticmethod(lambda: B.get_basic_type_by_name("text"))
    vector = staticmethod(lambda: B.get_struct_type(unreal.Vector.static_struct()))
    obj = staticmethod(lambda c: B.get_object_reference_type(c))
    cls = staticmethod(lambda c: B.get_class_reference_type(c))

def classe(path):
    """'/Game/X/BP_Y' -> classe generee."""
    if path.startswith("/Script/"):
        return unreal.load_class(None, path)
    n = path.split("/")[-1]
    return unreal.load_class(None, "%s.%s_C" % (path, n))

def gc(path):
    n = path.split("/")[-1]
    return "%s.%s_C" % (path, n)

# ---------- composants ----------
def composants(bp):
    out = {}
    for h in SDS.k2_gather_subobject_data_for_blueprint(bp):
        d = SBF.get_data(h)
        out[str(SBF.get_variable_name(d))] = (h, d)
    return out

def ajouter_composant(bp, nom, cls):
    c = composants(bp)
    if nom in c:
        return SBF.get_object(c[nom][1])
    root = SDS.k2_gather_subobject_data_for_blueprint(bp)[0]
    p = unreal.AddNewSubobjectParams(parent_handle=root, new_class=cls, blueprint_context=bp)
    h, reason = SDS.add_new_subobject(p)
    assert SBF.is_handle_valid(h), ("ajout composant", nom, reason)
    SDS.rename_subobject(h, unreal.Text(nom))
    return SBF.get_object(SBF.get_data(h))

def retirer_composant(bp, nom):
    c = composants(bp)
    if nom in c:
        root = SDS.k2_gather_subobject_data_for_blueprint(bp)[0]
        SDS.delete_subobject(root, c[nom][0], bp)

def template(bp, nom):
    return SBF.get_object(composants(bp)[nom][1])

# ---------- variables ----------
def variable(bp, nom, typ, defaut=None):
    if nom not in [str(v) for v in B.list_member_variable_names(bp)]:
        assert B.add_member_variable(bp, nom, typ), nom
    return nom

def vider_variables_inutiles(bp):
    return B.remove_unused_variables(bp)

# ---------- graphe ----------
class Graphe:
    def __init__(self, bp, graph=None, ge=None):
        self.bp = bp
        self.ge = ge or G.get_graph_editor(graph or B.find_event_graph(bp))
        self.entree = None; self.sortie = None

    # creation
    def _ok(self, n, what):
        assert n, ("noeud non cree", what); return n
    def fn(self, path, **vals):
        n = self._ok(self.ge.add_call_function_node(path), path)
        self.vals(n, **vals); return n
    def node(self, name, **vals):
        n = self._ok(self.ge.create_node_from_name(name, unreal.Vector2D(0, 0), []), name)
        self.vals(n, **vals); return n
    def macro(self, path):
        return self._ok(self.ge.add_macro_node(path), path)
    def get(self, var):
        return self._ok(self.ge.add_get_member_variable_node(var), var)
    def set(self, var, v=None):
        n = self._ok(self.ge.add_set_member_variable_node(var), var)
        if v is not None: self.val(self.i(n, var), v)
        return n
    def moi(self):
        return self._ok(self.ge.create_node_from_name("Variables|Getareferencetoself", unreal.Vector2D(0, 0), []), "self")
    def branche(self):
        return self._ok(self.ge.add_branch_node(), "branch")
    def evt(self, nom):
        # (pas de find_event_node : il renvoie un objet invalide quand l'evenement n'existe pas -> plantage)
        return self._ok(self.ge.add_custom_event_node(nom), nom)
    def override(self, nom):
        return self._ok(B.add_event_override(self.bp, nom, unreal.IntPoint(0, 0)), nom)
    def membre(self, nom):
        """Appel d'une fonction/evenement de ce Blueprint."""
        path = self.bp.generated_class().get_path_name() + ":" + nom
        n = self.ge.add_call_function_node(path)
        if not n:
            B.compile_blueprint(self.bp)          # fonction toute neuve : il faut compiler pour pouvoir l'appeler
            n = self.ge.add_call_function_node(path)
        return self._ok(n, path)

    # pins
    def o(self, n, p):
        r = B.find_output_pin(n, p); assert r, (title(n), "sortie", p, [pname(x) for x in B.list_output_pins(n)]); return r
    def i(self, n, p):
        r = B.find_input_pin(n, p); assert r, (title(n), "entree", p, [pname(x) for x in B.list_input_pins(n)]); return r
    def val(self, pin, v):
        assert P.set_pin_value(pin, str(v)), (pname(pin), v)
    def vals(self, n, **kw):
        for k, v in kw.items(): self.val(self.i(n, k), v)
    def lien(self, a, b):
        assert P.try_create_connection(a, b), ("lien", pname(a), pname(b))
    def data(self, src, sp, dst, dp):
        self.lien(self.o(src, sp) if isinstance(sp, str) else sp, self.i(dst, dp) if isinstance(dp, str) else dp)
    def cible(self, n, objet_pin):
        """Relie la pin self (Target) d'un appel."""
        self.lien(objet_pin, B.find_self_pin(n))
    def suite(self, *ns):
        """Enchaine des noeuds par leur exec : then -> execute. Un tuple (noeud, 'pin') choisit la sortie."""
        for a, b in zip(ns, ns[1:]):
            if isinstance(a, tuple):
                pa = self.o(a[0], a[1])
            else:
                pa = B.find_then_pin(a)
                if not pa or pname(pa) == "None": pa = self._premiere_sortie_exec(a)
            nb = b[0] if isinstance(b, tuple) else b
            pb = B.find_execute_pin(nb)
            if not pb or pname(pb) == "None": pb = self._premiere_entree_exec(nb)
            self.lien(pa, pb)
        return ns[-1]
    def _premiere_sortie_exec(self, n):
        for p in B.list_output_pins(n):
            if is_exec(p): return p
        raise AssertionError(("pas de sortie exec", title(n)))
    def _premiere_entree_exec(self, n):
        for p in B.list_input_pins(n):
            if is_exec(p): return p
        raise AssertionError(("pas d'entree exec", title(n)))
    def si(self, branche, cond_pin):
        self.lien(cond_pin, B.find_condition_pin(branche))
    def vrai(self, b): return (b, "then")
    def faux(self, b): return (b, "else")

    # fonctions
    def retour(self):
        if not self.sortie:
            self.sortie = self.ge.add_return_node()
        return self.sortie

def fonction(bp, nom, entrees=(), sorties=(), pure=False):
    import re as _re
    vieux = [str(n) for n in B.list_graph_names(bp) if str(n) == nom or _re.fullmatch(_re.escape(nom) + r"_\d+", str(n))]
    for v in vieux:
        B.remove_function_graph(bp, v)
    if vieux:
        B.compile_blueprint(bp)
    ge = G.create_and_edit_function_graph(bp, nom)
    assert ge.get_graph().get_name() == nom, ("nom de fonction pris", nom, ge.get_graph().get_name())
    g = Graphe(bp, ge=ge)
    for n, t in entrees:
        ge.add_graph_input_parameter(n, t)
    res = None
    for n, t in sorties:
        res = ge.add_graph_output_parameter(n, t)
    if pure:
        ge.set_is_pure_function(True)
    nodes = list(ge.list_all_nodes())
    g.entree = [n for n in nodes if n.get_class().get_name() == "K2Node_FunctionEntry"][0]
    rs = [n for n in nodes if n.get_class().get_name() == "K2Node_FunctionResult"]
    g.sortie = rs[0] if rs else None
    return g

def vider_graphe(bp, graph=None):
    ge = G.get_graph_editor(graph or B.find_event_graph(bp))
    ge.remove_nodes(list(ge.list_all_nodes()))
    for c in list(ge.list_comment_nodes()):
        ge.remove_comment_node(c)
    return Graphe(bp, ge=ge)

def supprimer_fonctions(bp, garder=()):
    for g in [str(n) for n in B.list_graph_names(bp)]:
        if g not in ("EventGraph", "UserConstructionScript") and g not in garder:
            try:
                B.remove_function_graph(bp, g)
            except Exception as e:
                print("  (garde)", g, e)

# ---------- rangement automatique ----------
COL = 360; PURE_W = 290; PURE_H = 120; GAP_SECTION = 260

def retirer_orphelins(ge):
    """Supprime les noeuds de valeur (sans exec) relies a rien."""
    morts = []
    for n in ge.list_all_nodes():
        cls = n.get_class().get_name()
        if cls in ("K2Node_FunctionEntry", "K2Node_FunctionResult", "EdGraphNode_Comment") or "Event" in cls:
            continue
        pins = list(B.list_all_pins(n))
        if any(is_exec(p) for p in pins):
            continue
        if not any(P.list_connected_pins(p) for p in pins):
            morts.append(n)
    if morts:
        ge.remove_nodes(morts)
    return len(morts)

def ranger(graph_editor, commentaires=None, x0=0, y0=0):
    """Range un graphe : le fil d'execution de gauche a droite, les valeurs sous le noeud qui les utilise,
    une section par evenement, encadree d'un commentaire."""
    ge = graph_editor
    retirer_orphelins(ge)
    for c in list(ge.list_comment_nodes()):
        ge.remove_comment_node(c)
    nodes = [n for n in ge.list_all_nodes() if n.get_class().get_name() not in ("EdGraphNode_Comment",)]
    if not nodes:
        return
    key = lambda n: n.get_name()
    byk = {key(n): n for n in nodes}
    execn = set(); succ = {}; pins_in = {}
    for n in nodes:
        for p in B.list_all_pins(n):
            if is_exec(p): execn.add(key(n))
    # graphe des liens
    parent = {k: k for k in byk}
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    exec_succ = {k: [] for k in byk}; data_cons = {k: [] for k in byk}; data_in = {k: [] for k in byk}
    for n in nodes:
        for p in B.list_output_pins(n):
            for q in P.list_connected_pins(p):
                m = P.get_owning_node(q)
                if key(m) not in byk: continue
                parent[find(key(n))] = find(key(m))
                if is_exec(p):
                    exec_succ[key(n)].append(key(m))
                else:
                    data_cons[key(n)].append(key(m))
                    data_in[key(m)].append(key(n))
    groups = {}
    for k in byk: groups.setdefault(find(k), []).append(k)

    def ordre_groupe(g):
        # les sections d'evenements d'abord, dans l'ordre de leur ancienne position verticale
        ev = [k for k in g if k in execn and not any(k in exec_succ[x] for x in g)]
        ys = [B.get_node_pos(byk[k]).y for k in (ev or g)]
        return min(ys)
    pos = {}
    y_cur = y0
    for g in sorted(groups.values(), key=ordre_groupe):
        gs = set(g)
        ex = [k for k in g if k in execn]
        preds = {k: 0 for k in ex}
        for k in ex:
            for m in exec_succ[k]:
                if m in preds: preds[m] += 1
        roots = [k for k in ex if preds[k] == 0] or ex[:1]
        roots.sort(key=lambda k: (B.get_node_pos(byk[k]).y, B.get_node_pos(byk[k]).x))
        # rang = plus long chemin d'execution
        rank = {}
        def visit(k, r, pile):
            if k in pile: return
            if rank.get(k, -1) >= r: return
            rank[k] = r
            for m in exec_succ[k]:
                visit(m, r + 1, pile | {k})
        for r in roots: visit(r, 0, frozenset())
        for k in ex:
            rank.setdefault(k, 0)
        # lignes : on suit le premier fil, les autres branches descendent
        row = {}; next_row = [0]
        def rows(k, r):
            if k in row: return
            row[k] = r
            first = True
            for m in exec_succ[k]:
                if m in row: continue
                if first: rows(m, r); first = False
                else:
                    next_row[0] += 1; rows(m, next_row[0])
        for i, r in enumerate(roots):
            if i: next_row[0] += 1
            rows(r, next_row[0])
        for k in ex: row.setdefault(k, 0)
        # noeuds purs : profondeur depuis leur consommateur
        pure = [k for k in g if k not in execn]
        depth = {}
        def d_of(k, seen=()):
            if k in depth: return depth[k]
            if k in seen: return 1
            cons = data_cons[k]
            ds = [1 + (d_of(c, seen + (k,)) if c not in execn else 0) for c in cons] or [1]
            depth[k] = min(ds); return depth[k]
        for k in pure: d_of(k)
        def consommateur_exec(k, seen=()):
            for c in data_cons[k]:
                if c in execn: return c
            for c in data_cons[k]:
                if c not in seen:
                    r = consommateur_exec(c, seen + (k,))
                    if r: return r
            return None
        maxd = {}
        for k in pure:
            c = consommateur_exec(k)
            if c is not None:
                maxd[rank[c]] = max(maxd.get(rank[c], 0), depth[k])
        # x de chaque noeud : juste apres son predecesseur, plus la place de ses valeurs
        mdn = {}
        for k in pure:
            c = consommateur_exec(k)
            if c is not None:
                mdn[c] = max(mdn.get(c, 0), depth[k])
        xn = {}
        for k in sorted(ex, key=lambda k: rank[k]):
            px = [xn[p] + COL for p in ex if k in exec_succ[p] and p in xn and rank[p] < rank[k]]
            xn[k] = max(px or [x0]) + mdn.get(k, 0) * PURE_W
        xr = None
        # hauteur de chaque ligne = espace des noeuds purs en dessous
        placed = set()
        band = {}
        def place_pure(k, x, y):
            if k in placed: return 0
            placed.add(k)
            pos[k] = (x, y)
            h = 0
            for src in data_in[k]:
                if src in execn or src in placed: continue
                h += place_pure(src, x - PURE_W, y + h)
            return max(PURE_H, h)
        nrows = max(row.values()) + 1 if row else 1
        row_y = {}; yy = y_cur
        for rr in range(nrows):
            row_y[rr] = yy
            hmax = 0
            for k in sorted([k for k in ex if row[k] == rr], key=lambda k: rank[k]):
                pos[k] = (xn[k], yy)
                h = 0
                for src in data_in[k]:
                    if src in execn or src in placed: continue
                    h += place_pure(src, xn[k] - PURE_W, yy + 170 + h)
                hmax = max(hmax, h)
            yy += 170 + hmax + 70
        # purs sans consommateur exec (fonctions pures, retours)
        extra_y = yy
        for k in pure:
            if k not in placed:
                cons = [c for c in data_cons[k] if c in pos]
                if cons:
                    cx, cy = pos[cons[0]]
                    extra_y = max(extra_y, cy)
                    place_pure(k, cx - PURE_W, cy + PURE_H)
                else:
                    place_pure(k, x0 + 40 * len(placed), extra_y); extra_y += PURE_H
        bottom = max([pos[k][1] for k in g if k in pos] + [yy]) + PURE_H
        for k in g:
            if k in pos:
                B.set_node_pos(byk[k], unreal.IntPoint(int(pos[k][0]), int(pos[k][1])))
        # commentaire de section
        if commentaires is not None:
            t = None
            for k in roots:
                t = commentaires.get(title(byk[k]).split(" | ")[0]) or t
            if t is None and roots:
                t = title(byk[roots[0]]).split(" | ")[0]
            if t:
                ge.add_comment_to_nodes(t, [byk[k] for k in g])
        y_cur = bottom + GAP_SECTION

def ranger_tout(bp, commentaires=None):
    for g in B.list_graphs(bp):
        try:
            ge = G.get_graph_editor(g)
        except Exception:
            continue
        nom = g.get_name()
        c = (commentaires or {}).get(nom) if isinstance((commentaires or {}).get(nom), dict) else commentaires
        ranger(ge, c if nom == "EventGraph" else None)

def compiler(bp):
    ok = B.compile_blueprint(bp)
    errs = []
    for g in B.list_graphs(bp):
        try:
            errs += [title(n) for n in G.get_graph_editor(g).list_nodes_with_errors()]
        except Exception:
            pass
    print("  compile", bp.get_name(), ok, errs)
    assert not errs, errs
    return ok

def sauver(*assets):
    return unreal.EditorLoadingAndSavingUtils.save_packages([a.get_outermost() for a in assets], False)

