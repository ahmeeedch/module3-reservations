#!/usr/bin/env python3
# fusionner_wc.py : reunit tout le code C du projet en 3 fichiers dans src/ :
#   src/WC_reservation.c   (tout le code, dans l'ordre du Makefile)
#   src/WC_reservation.h   (tous les types, constantes et prototypes)
#   src/Makefile           (compile l'application ../reservation_app et les tests)
# Les noms "locaux" definis dans plusieurs fichiers (fonctions static, variables static, macros,
# types, constantes d'enum) sont differencies avec le nom du fichier d'origine : WC_contient -> WC_filtres_contient.
# Les anciens fichiers sont deplaces (pas supprimes) dans ancien_src/.
# Lancer depuis ~/CarthageAirways :  python3 outils/fusionner_wc.py
import os, re, sys, glob, shutil, time

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(RACINE)
NOM = "WC_reservation"


def lire(f): return open(f, encoding="utf-8", errors="surrogateescape").read()
def ecrire(f, s): open(f, "w", encoding="utf-8", errors="surrogateescape").write(s)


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


def blanc(s): return re.sub(r"[^\n]", " ", s)


def code_seul(src):
    """meme longueur que src : chaines/commentaires/preprocesseur remplaces par des espaces"""
    t = "".join(s if k == "code" else (s[0] + blanc(s[1:-1]) + s[-1] if k in ("chaine", "car") else blanc(s)) for k, s in segments(src))
    return re.sub(r"(?m)^[ \t]*#.*(?:\\\n.*)*$", lambda m: blanc(m.group(0)), t)


def renommer(src, table):
    if not table: return src
    out = []
    for k, s in segments(src):
        if k == "code": s = re.sub(r"\b[A-Za-z_]\w*\b", lambda m: table.get(m.group(0), m.group(0)), s)
        out.append(s)
    return "".join(out)


def noms_locaux(src):
    """noms definis au niveau du fichier qui ne sont pas des fonctions globales :
       static (fonctions, variables), macros, typedef, struct/enum, constantes d'enum"""
    t = code_seul(src)
    noms = set(re.findall(r"(?m)^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w*)", src))
    prof, debut, i = 0, 0, 0
    stmt = []
    while i < len(t):
        c = t[i]
        if c == "{":
            if prof == 0:
                entete = "".join(stmt)
                m = re.search(r"\benum\b[^{]*$", entete)
                if m:                                                  # constantes d'enum
                    j, p = i + 1, 1
                    while j < len(t) and p: p += (t[j] == "{") - (t[j] == "}"); j += 1
                    for part in t[i + 1:j - 1].split(","):
                        x = re.match(r"\s*([A-Za-z_]\w*)", part)
                        if x: noms.add(x.group(1))
                m = re.search(r"\b(?:struct|enum|union)\s+([A-Za-z_]\w*)\s*$", entete)
                if m: noms.add(m.group(1))
            prof += 1; stmt.append(c if prof == 1 else ""); i += 1; continue
        if c == "}":
            prof -= 1
            if prof == 0:
                entete = "".join(stmt)
                if re.search(r"\)\s*\{$", entete.rstrip()) and "=" not in entete.split("(")[0]:   # fin d'une fonction
                    m = re.search(r"\b([A-Za-z_]\w*)\s*\([^()]*(?:\([^()]*\)[^()]*)*\)\s*\{$", entete.rstrip())
                    if m and re.match(r"\s*static\b", entete): noms.add(m.group(1))
                    stmt = []
                else: stmt.append(c)
            i += 1; continue
        if prof == 0:
            if c == ";":
                s = "".join(stmt).strip()
                if s.startswith("typedef"):
                    fp = re.search(r"\(\s*\*\s*([A-Za-z_]\w*)\s*\)", s)
                    if fp: noms.add(fp.group(1))
                    else:
                        x = re.findall(r"[A-Za-z_]\w*", re.sub(r"\{.*\}", " ", s, flags=re.S))
                        if x: noms.add(x[-1])
                elif re.match(r"static\b", s) and not re.search(r"^[^=]*\)\s*$", s):    # variable static
                    tete = re.sub(r"\{.*\}", "", s, flags=re.S)
                    for part in re.split(r",(?![^()]*\))", tete):
                        part = re.sub(r"\[[^\]]*\]", "", part.split("=")[0])
                        x = re.findall(r"[A-Za-z_]\w*", part)
                        if x: noms.add(x[-1])
                stmt = []
            else: stmt.append(c)
        i += 1
    return noms - {"main"}


# ------------------------------------------------------------------ 1. liste des fichiers compiles (SRC du Makefile)
if os.path.exists("src/Makefile") and not os.path.exists("Makefile"):
    sys.exit("Deja fusionne (src/Makefile existe).")
mk = lire("Makefile").replace("\\\n", " ")
m = re.search(r"(?m)^SRC\s*=(.*)$", mk)
if not m: sys.exit("Ligne SRC introuvable dans le Makefile")
sources = [f for f in m.group(1).split() if f.endswith(".c")]
manquants = [f for f in sources if not os.path.exists(f)]
if manquants: sys.exit("Fichiers du Makefile introuvables : " + " ".join(manquants))
CFLAGS = (re.search(r"(?m)^CFLAGS\s*=(.*)$", mk) or [None, " -Wall -std=c99 $(shell pkg-config --cflags gtk+-2.0 libglade-2.0)"])[1].strip()
LIBS = (re.search(r"(?m)^LIBS\s*=(.*)$", mk) or [None, " $(shell pkg-config --libs gtk+-2.0 libglade-2.0) -lm"])[1].strip()

# en-tetes du projet utilises (recursivement), dans l'ordre des dependances
def inclus(f): return re.findall(r'(?m)^[ \t]*#[ \t]*include[ \t]+"([^"]+)"', lire(f))
ordre, vus = [], set()
def visiter(h, pile=()):
    if h in vus or h in pile: return
    for x in inclus(h):
        p = os.path.normpath(os.path.join(os.path.dirname(h), x))
        if os.path.exists(p) and p.startswith("src"): visiter(p, pile + (h,))
    if h not in vus: vus.add(h); ordre.append(h)
for f in sources:
    for x in inclus(f):
        p = os.path.normpath(os.path.join("src", x))
        if os.path.exists(p): visiter(p)

# ------------------------------------------------------------------ 2. noms locaux en double -> differencies par fichier
locaux = {f: noms_locaux(lire(f)) for f in sources}
noms_entetes = set()
for h in ordre: noms_entetes |= noms_locaux(lire(h)) | set(re.findall(r"\b([A-Za-z_]\w*)\s*\(", code_seul(lire(h))))
compte = {}
for f in sources:
    for x in locaux[f]: compte[x] = compte.get(x, 0) + 1
tables, nb = {}, 0
for f in sources:
    tag = os.path.basename(f)[:-2]
    tag = tag[3:] if tag.startswith("WC_") else tag
    t = {}
    for x in locaux[f]:
        if compte[x] > 1 or x in noms_entetes:
            if x.startswith("WC_"): t[x] = "WC_" + tag + "_" + x[3:]
            elif x.isupper(): t[x] = x + "_" + tag.upper()
            else: t[x] = x + "_" + tag
    tables[f] = t; nb += len(t)

# ------------------------------------------------------------------ 3. construction des 2 fichiers
INC = re.compile(r'(?m)^[ \t]*#[ \t]*include[ \t]+"[^"]+"[^\n]*\n?')
SRCDEF = re.compile(r"(?m)^[ \t]*#[ \t]*define[ \t]+_(?:DEFAULT|GNU|POSIX_C|XOPEN|BSD)_SOURCE\b[^\n]*\n?")
defines_source = set()
for f in sources + ordre: defines_source |= {l.strip() for l in SRCDEF.findall(lire(f))}

h = ["/*", " * " + NOM + ".h - module 3 Reservations (Carthage Airways), auteur : Wissam Chatti (WC_)",
     " * Fichier unique d'en-tete : reunit les anciens fichiers " + ", ".join(os.path.basename(x) for x in ordre), " */",
     "#ifndef WC_RESERVATION_UNIQUE_H", "#define WC_RESERVATION_UNIQUE_H", ""]
for x in ordre:
    s = SRCDEF.sub("", INC.sub("", lire(x)))
    h.append("/* ======================================================= ancien " + os.path.basename(x) + " */")
    h.append(s.rstrip() + "\n")
h.append("#endif /* WC_RESERVATION_UNIQUE_H */\n")

c = ["/*", " * " + NOM + ".c - module 3 Reservations (Carthage Airways), auteur : Wissam Chatti (WC_)",
     " * Fichier source unique : reunit les anciens fichiers " + ", ".join(os.path.basename(x) for x in sources), " */"]
c += sorted(defines_source) + ['#include "' + NOM + '.h"', ""]
for f in sources:
    s = SRCDEF.sub("", INC.sub("", lire(f)))
    s = renommer(s, tables[f])
    t = code_seul(s)
    mm = re.search(r"(?m)^[ \t]*int\s+main\s*\(", t)
    if mm:                                                          # main exclu des tests (make test)
        j = t.find("{", mm.end()); p, j = 1, j + 1
        while j < len(t) and p: p += (t[j] == "{") - (t[j] == "}"); j += 1
        s = s[:mm.start()] + "#ifndef WC_TESTS\n" + s[mm.start():j] + "\n#endif /* WC_TESTS */" + s[j:]
    macros = re.findall(r"(?m)^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w*)", s)
    fin = "".join("#undef %s\n" % x for x in dict.fromkeys(macros))       # macros locales : pas de debordement
    c.append("/* ======================================================= ancien " + os.path.basename(f) + " */")
    c.append(s.rstrip() + "\n" + fin)

mkf = """# Makefile du module 3 Reservations (Wissam Chatti, WC_)
# depuis ~/CarthageAirways :  make -C src        (compile ../reservation_app)
#                             make -C src test   (51 tests C + 15 tests IA)
#                             make -C src run    (compile puis lance l'application)
.RECIPEPREFIX = >
CC = gcc
CFLAGS = %s
LIBS = %s
PY = $(HOME)/venv_ia/bin/python
EXEC = ../reservation_app

all: $(EXEC)

$(EXEC): %s.c %s.h
> $(CC) $(CFLAGS) %s.c -o $(EXEC) $(LIBS)

../tests/test_module3: ../tests/WC_test_module3.c %s.c %s.h
> $(CC) $(CFLAGS) -DWC_TESTS ../tests/WC_test_module3.c %s.c -o ../tests/test_module3 $(LIBS)

test: ../tests/test_module3
> @echo "=== Tests C (regles metier) ===" && cd .. && ./tests/test_module3
> @echo "=== Tests IA (Python) ===" && cd .. && $(PY) ia/tests_ia.py

run: all
> cd .. && ./reservation_app

clean:
> rm -f $(EXEC) ../tests/test_module3

.PHONY: all test run clean
""" % (CFLAGS, LIBS, NOM, NOM, NOM, NOM, NOM, NOM)

# ------------------------------------------------------------------ 4. ancien code -> ancien_src/, nouveaux fichiers -> src/
archive = "ancien_src" if not os.path.exists("ancien_src") else "ancien_src_" + time.strftime("%Y%m%d_%H%M%S")
os.makedirs(archive)
for f in os.listdir("src"): shutil.move(os.path.join("src", f), os.path.join(archive, f))
shutil.move("Makefile", os.path.join(archive, "Makefile.racine"))
ecrire("src/" + NOM + ".h", "\n".join(h))
ecrire("src/" + NOM + ".c", "\n".join(c))
ecrire("src/Makefile", mkf)
for t in glob.glob("tests/*.c"):
    s = re.sub(r'#include "\.\./src/[^"]+"', '#include "../src/' + NOM + '.h"', lire(t))
    ecrire(t, s)
gi = lire(".gitignore") if os.path.exists(".gitignore") else ""
if "ancien_src" not in gi: ecrire(".gitignore", gi.rstrip("\n") + "\nancien_src*/\n")

print("Fichiers reunis   : %d .c + %d .h" % (len(sources), len(ordre)))
print("Noms differencies : %d (noms locaux presents dans plusieurs fichiers)" % nb)
print("Anciens fichiers  : %s/" % archive)
print("src/ contient     :", " ".join(sorted(os.listdir("src"))))
print("FUSION_WC TERMINEE")
