#!/usr/bin/env python3
# renommer_wc.py : applique la convention de nommage de l'ecole : tout porte les initiales WC_
#   - fichiers  : src/*.c src/*.h tests/*.c interface/*.glade  ->  WC_nom
#   - fonctions : toutes celles definies dans src/ et tests/ (static comprises), sauf main
#   - types     : typedef / struct / enum definis dans le projet
#   - widgets   : identifiants Glade (+ noms de style adm_/esp_ construits par le design)
# Le script est idempotent (ce qui commence deja par WC_ n'est pas touche) et affiche un rapport.
# Lancer depuis ~/CarthageAirways :  python3 outils/renommer_wc.py
import os, re, sys, glob, subprocess

P = "WC_"
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(RACINE)
MOTS_C = {"if", "for", "while", "switch", "return", "sizeof", "defined", "main", "else", "do", "case"}
TYPES_BASE = {"int", "char", "double", "float", "long", "short", "void", "unsigned", "signed", "const", "struct", "enum", "union"}


def lire(f): return open(f, encoding="utf-8", errors="surrogateescape").read()
def ecrire(f, s): open(f, "w", encoding="utf-8", errors="surrogateescape").write(s)


# ------------------------------------------------------------------ decoupage du C : code / chaine / caractere / commentaire
def segments(src):
    out, i, n, debut = [], 0, len(src), 0
    while i < n:
        c = src[i]
        if c == '"' or c == "'":
            out.append(("code", src[debut:i])); j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == "\\" else 1
            out.append(("chaine" if c == '"' else "car", src[i:j + 1])); i = debut = j + 1
        elif src.startswith("//", i):
            out.append(("code", src[debut:i])); j = src.find("\n", i); j = n if j < 0 else j
            out.append(("com", src[i:j])); i = debut = j
        elif src.startswith("/*", i):
            out.append(("code", src[debut:i])); j = src.find("*/", i + 2); j = n if j < 0 else j + 2
            out.append(("com", src[i:j])); i = debut = j
        else:
            i += 1
    out.append(("code", src[debut:]))
    return out


def code_seul(src):
    """le code sans chaines, commentaires ni lignes de preprocesseur (pour reperer les definitions)"""
    t = "".join(s if k == "code" else ('""' if k == "chaine" else (" " if k == "com" else "' '")) for k, s in segments(src))
    return re.sub(r"(?m)^[ \t]*#.*(?:\\\n.*)*$", "", t)


def definitions(src):
    t = code_seul(src)
    fonctions, types, prof, i = set(), set(), 0, 0
    for m in re.finditer(r"[{}]|\btypedef\b|\b(struct|enum|union)\s+([A-Za-z_]\w*)\s*\{|\b([A-Za-z_]\w*)\s*\(", t):
        if m.start() < i: continue
        g = m.group(0)
        if g == "{": prof += 1; continue
        if g == "}": prof -= 1; continue
        if prof != 0: continue
        if g == "typedef":
            j, p = m.end(), 0
            while j < len(t) and not (t[j] == ";" and p == 0):
                p += (t[j] == "{") - (t[j] == "}"); j += 1
            corps = t[m.end():j]
            fp = re.search(r"\(\s*\*\s*([A-Za-z_]\w*)\s*\)", corps)
            if fp: types.add(fp.group(1))
            else:
                apres = re.sub(r"\{.*\}", " ", corps, flags=re.S)
                noms = [x for x in re.findall(r"[A-Za-z_]\w*", apres) if x not in TYPES_BASE]
                if noms: types.add(noms[-1])
            tag = re.match(r"\s*(?:struct|enum|union)\s+([A-Za-z_]\w*)", corps)
            if tag: types.add(tag.group(1))
            i = j; continue
        if m.group(2):
            types.add(m.group(2)); continue
        nom = m.group(3)
        if nom in MOTS_C: continue
        j, p = m.end(), 1
        while j < len(t) and p:
            p += (t[j] == "(") - (t[j] == ")"); j += 1
        k = j
        while k < len(t) and t[k] in " \t\r\n": k += 1
        if k < len(t) and t[k] == "{": fonctions.add(nom)
    return fonctions, types


# ------------------------------------------------------------------ 1. inventaire
fichiers_c = sorted(glob.glob("src/*.c") + glob.glob("src/*.h") + glob.glob("tests/*.c") + glob.glob("tests/*.h"))
fichiers_glade = sorted(glob.glob("interface/*.glade"))
if not fichiers_c: sys.exit("Aucun fichier dans src/ : lance le script depuis ~/CarthageAirways")

fonctions, types = set(), set()
for f in fichiers_c:
    fo, ty = definitions(lire(f)); fonctions |= fo; types |= ty
fonctions = {x for x in fonctions if not x.startswith(P)}
types = {x for x in types if not x.startswith(P)} - fonctions
ids = set()
for f in fichiers_glade:
    ids |= set(re.findall(r'<widget\b[^>]*\bid="([^"]+)"', lire(f)))
ids = {x for x in ids if not x.startswith(P)}
renommes = [f for f in fichiers_c + fichiers_glade if not os.path.basename(f).startswith(P)]
bases = sorted({os.path.basename(f) for f in renommes}, key=len, reverse=True)
bases_o = [b[:-2] + ".o" for b in bases if b.endswith(".c")]
IDENT = {x: P + x for x in fonctions | types}


def regle_fichiers(s, liste):
    for b in liste:
        s = re.sub(r"(?<![\w.])" + re.escape(b) + r"(?!\w)", P + b, s)
    return s


def chaine(lit):
    """transforme le contenu d'une chaine C : identifiant Glade, nom de style adm_/esp_, nom de fichier"""
    q, s = lit[0], lit[1:-1]
    if s in ids or s in ("adm", "esp") or (s[:4] in ("adm_", "esp_")): s = P + s
    return q + regle_fichiers(s, bases) + q


# ------------------------------------------------------------------ 2. adaptations du design au prefixe WC_ (avant renommage)
def remplacer_une(f, avant, apres, deja):
    if not os.path.exists(f): return
    s = lire(f)
    if deja in s: return
    if avant not in s: print("  ATTENTION : motif introuvable dans", f, "->", avant[:50]); return
    ecrire(f, s.replace(avant, apres, 1))

remplacer_une("src/ui_theme.c",
              "    const char *d = strchr(nom_glade, '_'), *f;\n",
              "    const char *d, *f;\n    if (strncmp(nom_glade, \"WC_\", 3) == 0) nom_glade += 3;     /* initiales WC_ : on les saute */\n    d = strchr(nom_glade, '_');\n",
              'nom_glade, "WC_", 3')
remplacer_une("src/vue_shell.c",
              "    const char *id = gtk_widget_get_name(w);\n    const char *role = NULL;\n",
              "    const char *nom_complet = gtk_widget_get_name(w);\n"
              "    const char *id = g_str_has_prefix(nom_complet, \"WC_\") ? nom_complet + 3 : nom_complet;   /* sans les initiales */\n"
              "    const char *role = NULL;\n", "nom_complet + 3")
for avant in ("role_bouton(id)", "role_texte(id)"):
    if os.path.exists("src/vue_shell.c"):
        s = lire("src/vue_shell.c"); ecrire("src/vue_shell.c", s.replace(avant, avant.replace("(id)", "(nom_complet)")))

# ------------------------------------------------------------------ 3. contenu des fichiers C
for f in fichiers_c:
    morceaux = []
    for k, s in segments(lire(f)):
        if k == "code":
            lignes = s.split("\n")
            for n, l in enumerate(lignes):
                if l.lstrip().startswith("#include"): continue
                lignes[n] = re.sub(r"\b[A-Za-z_]\w*\b", lambda m: IDENT.get(m.group(0), m.group(0)), l)
            s = "\n".join(lignes)
        elif k == "chaine":
            s = chaine(s)
        morceaux.append(s)
    ecrire(f, "".join(morceaux))

# ------------------------------------------------------------------ 4. fichiers Glade
for f in fichiers_glade:
    s = lire(f)
    s = re.sub(r'(<widget\b[^>]*\bid=")([^"]+)(")', lambda m: m.group(1) + (P + m.group(2) if m.group(2) in ids else m.group(2)) + m.group(3), s)
    s = re.sub(r'(<property name="(?:mnemonic_widget|group)"[^>]*>)([^<]+)(</property>)',
               lambda m: m.group(1) + (P + m.group(2) if m.group(2) in ids else m.group(2)) + m.group(3), s)
    s = re.sub(r'(<signal\b[^>]*\bhandler=")([^"]+)(")', lambda m: m.group(1) + IDENT.get(m.group(2), m.group(2)) + m.group(3), s)
    ecrire(f, s)

# ------------------------------------------------------------------ 5. Makefile
if os.path.exists("Makefile"):
    ecrire("Makefile", regle_fichiers(lire("Makefile"), bases + bases_o))

# ------------------------------------------------------------------ 6. renommage des fichiers (git mv pour garder l'historique)
for f in renommes:
    neuf = os.path.join(os.path.dirname(f), P + os.path.basename(f))
    if subprocess.call(["git", "mv", "-k", f, neuf], stderr=subprocess.DEVNULL) != 0 or os.path.exists(f):
        os.rename(f, neuf)
for o in glob.glob("src/*.o") + glob.glob("tests/*.o"): os.remove(o)

# ------------------------------------------------------------------ 7. rapport + controle des noms de widgets oublies
print("Fichiers renommes : %d" % len(renommes))
print("Fonctions         : %d   (ex. %s)" % (len(fonctions), ", ".join(sorted(fonctions)[:4])))
print("Types             : %d   (ex. %s)" % (len(types), ", ".join(sorted(types)[:4])))
print("Widgets Glade     : %d   (ex. %s)" % (len(ids), ", ".join(sorted(ids)[:4])))
tous_ids = set()
for f in glob.glob("interface/*.glade"): tous_ids |= set(re.findall(r'<widget\b[^>]*\bid="([^"]+)"', lire(f)))
suspects = set()
for f in glob.glob("src/*.c") + glob.glob("tests/*.c"):
    for k, s in segments(lire(f)):
        if k == "chaine":
            v = s[1:-1]
            if re.match(r"^(btn|entry|label|lbl|tree|check|spin|combo|rech|zone|fenetre|window|vbox|hbox|radio|text)_\w+$", v) and v not in tous_ids:
                suspects.add("%s : \"%s\"" % (os.path.basename(f), v))
if suspects:
    print("A verifier (ressemblent a des widgets mais ne sont pas dans les .glade) :")
    for x in sorted(suspects)[:30]: print("   ", x)
print("RENOMMAGE_WC TERMINE")
