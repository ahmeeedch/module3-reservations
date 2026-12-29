#!/usr/bin/env python3
# generer_donnees_test.py : ajoute des donnees de TEST dans data/ (vols FUTURS, passagers, reservations)
#   python3 outils/generer_donnees_test.py          -> 150 vols (par defaut)
#   python3 outils/generer_donnees_test.py 300      -> 300 vols
# Les lignes existantes sont gardees ; une copie de data/ est faite avant.
import os, sys, random, shutil
from datetime import datetime, timedelta

random.seed(2026)
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(RACINE, "data")
F = "%Y-%m-%d %H:%M"
NB_VOLS = int(sys.argv[1]) if len(sys.argv) > 1 else 150
NB_PASSAGERS = 250
COEF = {"Economique": 1.0, "Affaires": 1.8, "Premiere": 2.7}
RANGS = {"Premiere": range(1, 4), "Affaires": range(4, 9), "Economique": range(9, 21)}   # 20 rangs x 6 = 120
# destination : (prix de base, duree en h, escales possibles)
DEST = {"Paris": (450, 2.0, (0,)), "Lyon": (380, 2.3, (0,)), "Marseille": (400, 1.9, (0,)), "Rome": (320, 1.7, (0,)),
        "Milan": (350, 2.0, (0,)), "Madrid": (420, 2.7, (0, 1)), "Istanbul": (520, 3.2, (0, 1)),
        "Londres": (560, 3.3, (0, 1)), "Francfort": (540, 2.9, (0, 1)), "Le Caire": (480, 2.6, (0, 1)),
        "Dubai": (1100, 6.0, (1,)), "New York": (1900, 11.5, (1, 2))}
DEPARTS = ["Tunis"] * 5 + ["Monastir"] * 2 + ["Djerba"] * 2 + ["Sfax", "Tozeur"]
NOMS = ["Ben Ali", "Trabelsi", "Mansour", "Gharbi", "Jlassi", "Haddad", "Mejri", "Bouazizi", "Chaabane", "Dridi",
        "Ferchichi", "Karoui", "Maaloul", "Nasri", "Sassi", "Zouari", "Belhassen", "Ayari", "Khelifi", "Slimani"]
PRENOMS = ["Ahmed", "Sarra", "Youssef", "Nizar", "Ines", "Mehdi", "Amira", "Walid", "Rim", "Karim", "Hela", "Omar",
           "Salma", "Fares", "Yasmine", "Aymen", "Mariem", "Bilel", "Nour", "Slim"]

def lire(nom):
    ch = os.path.join(DATA, nom)
    if not os.path.exists(ch): return []
    with open(ch) as f: return [l.rstrip("\r\n").split(";") for l in f if l.strip()]

def ajouter(nom, lignes):
    ch = os.path.join(DATA, nom)
    fin = ""
    if os.path.exists(ch) and os.path.getsize(ch) > 0:
        with open(ch, "rb") as f:
            f.seek(-1, 2)
            if f.read(1) != b"\n": fin = "\n"
    with open(ch, "a") as f: f.write(fin + "".join(l + "\n" for l in lignes))

def max_id(lignes, defaut):
    ids = [int(l[0]) for l in lignes if l and l[0].strip().isdigit()]
    return max(ids) if ids else defaut

if not os.path.isdir(DATA): sys.exit("Dossier data/ introuvable : lance la commande depuis ~/CarthageAirways")

# ---------------------------------------------------------------- copie de securite
maintenant = datetime.now().replace(second=0, microsecond=0)
copie = os.path.join(RACINE, "data_avant_test_" + maintenant.strftime("%Y%m%d_%H%M"))
shutil.copytree(DATA, copie)

anciens_p, anciens_v, anciennes_r = lire("passagers.txt"), lire("vols.txt"), lire("reservations.txt")

# ---------------------------------------------------------------- passagers
pid0 = max_id(anciens_p, 1000)
emails = set(l[3] for l in anciens_p if len(l) > 3)
nouveaux_p = []
for i in range(NB_PASSAGERS):
    nom, prenom = random.choice(NOMS), random.choice(PRENOMS)
    email = "%s.%s%d@example.com" % (prenom.lower(), nom.lower().replace(" ", ""), pid0 + 1 + i)
    if email in emails: continue
    emails.add(email)
    nouveaux_p.append([str(pid0 + 1 + i), nom, prenom, email])
tous_p = [int(l[0]) for l in anciens_p if l[0].isdigit()] + [int(l[0]) for l in nouveaux_p]
mes_p = [int(l[0]) for l in anciens_p if l[0].isdigit()][:3]      # tes passagers actuels (ex. 1001-1003)

# ---------------------------------------------------------------- vols (tous dans le futur)
vid0 = max_id(anciens_v, 2000)
proches = [6, 20, 30, 40, 60, 100]          # heures : pour tester remboursement 0 % / 50 % / 100 %
vols = []
for i in range(NB_VOLS):
    if i < len(proches):
        d = maintenant + timedelta(hours=proches[i])
        d = d.replace(minute=0 if d.minute < 30 else 30)
    else:
        d = maintenant.replace(hour=0, minute=0) + timedelta(days=random.randint(1, 180),
                                                             hours=random.choice([6, 8, 10, 13, 15, 18, 21]),
                                                             minutes=random.choice([0, 30]))
    ville = random.choice(list(DEST)); tn = random.choice(DEPARTS)
    base, duree, escs = DEST[ville]
    dep, arr = (tn, ville) if random.random() < 0.65 else (ville, tn)
    esc = random.choice(escs)
    prix = int(round(base * random.uniform(0.9, 1.15) / 5.0)) * 5
    a = d + timedelta(minutes=int((duree + 2.5 * esc) * 60))
    vols.append(dict(id=vid0 + 1 + i, dep=dep, arr=arr, d=d, a=a, prix=prix, esc=esc, proche=i < len(proches)))
vols.sort(key=lambda v: v["d"])
for i, v in enumerate(vols): v["id"] = vid0 + 1 + i
complets = set(v["id"] for v in random.sample([v for v in vols if not v["proche"]], 3))   # 3 vols pleins (liste d'attente)

# ---------------------------------------------------------------- reservations
rid = max_id(anciennes_r, 0)
resas = []
def date_resa(v):
    delai = min(120, random.expovariate(1 / 25.0))
    dr = v["d"] - timedelta(days=delai, minutes=random.randint(0, 1439))
    if dr > maintenant - timedelta(minutes=10):
        dr = maintenant - timedelta(minutes=random.randint(10, 60 * 24 * 20))
    return dr

for v in vols:
    plein = v["id"] in complets
    libres = {c: ["%d%s" % (r, s) for r in RANGS[c] for s in "ABCDEF"] for c in RANGS}
    for c in libres: random.shuffle(libres[c])
    n = 120 if plein else int(120 * random.uniform(0.10, 0.70))
    if v["d"] - maintenant < timedelta(hours=101):        # vols proches : tes passagers y sont
        passagers_vol = list(mes_p)
    else:
        passagers_vol = []
    while len(passagers_vol) < n:
        p = random.choice(tous_p)
        if p not in passagers_vol: passagers_vol.append(p)
    for p in passagers_vol[:n]:
        r = random.random()
        classe = "Premiere" if r < 0.06 else ("Affaires" if r < 0.22 else "Economique")
        for c in (classe, "Economique", "Affaires", "Premiere"):
            if libres[c]: classe = c; break
        else: break
        siege = libres[classe].pop()
        repas = 1 if random.random() < (0.3 + 0.3 * (classe != "Economique")) else 0
        pmr = 1 if random.random() < 0.03 else 0
        bag = min(4, int(random.expovariate(1 / 0.8)))
        prix = v["prix"] * COEF[classe] + 25.0 * repas + 30.0 * bag
        statut = "CONFIRMEE" if plein or random.random() > 0.15 else "ANNULEE"
        resas.append(dict(p=p, v=v["id"], classe=classe, siege=siege, repas=repas, pmr=pmr, bag=bag,
                          prix=prix, statut=statut, dr=date_resa(v)))

# quelques reservations SUSPECTES pour tester la detection de fraude
suspectes = random.sample([r for r in resas if r["statut"] == "CONFIRMEE" and r["v"] not in complets], 10)
for k, r in enumerate(suspectes):
    if k < 5: r["prix"] = round(r["prix"] * random.choice([0.2, 0.3, 2.5, 3.0]), 2)
    else:
        v = next(x for x in vols if x["id"] == r["v"])
        r["bag"] = random.randint(8, 12)
        r["prix"] = v["prix"] * COEF[r["classe"]] + 25.0 * r["repas"] + 30.0 * r["bag"]
        r["dr"] = min(maintenant - timedelta(minutes=random.randint(15, 900)), v["d"] - timedelta(hours=random.randint(2, 20)))

resas.sort(key=lambda r: r["dr"])
lignes_r = []
for r in resas:
    rid += 1; r["id"] = rid
    lignes_r.append("%d;%d;%d;%s;%s;%d;%d;%d;%.2f;%s;%s" % (rid, r["p"], r["v"], r["classe"], r["siege"], r["repas"],
                    r["pmr"], r["bag"], r["prix"], r["statut"], r["dr"].strftime(F)))

ajouter("passagers.txt", [";".join(l) for l in nouveaux_p])
ajouter("vols.txt", ["%d;%s;%s;%s;%s;%d;%d" % (v["id"], v["dep"], v["arr"], v["d"].strftime(F), v["a"].strftime(F), v["prix"], v["esc"]) for v in vols])
ajouter("reservations.txt", lignes_r)

# ---------------------------------------------------------------- resume
print("Copie de securite      : %s" % os.path.basename(copie))
print("Passagers ajoutes      : %d" % len(nouveaux_p))
print("Vols ajoutes (futurs)  : %d  (du %s au %s)" % (len(vols), vols[0]["d"].strftime(F), vols[-1]["d"].strftime(F)))
print("Reservations ajoutees  : %d  (%d annulees)" % (len(resas), sum(r["statut"] == "ANNULEE" for r in resas)))
print("Vols complets (120)    : %s" % ", ".join(str(i) for i in sorted(complets)))
print("Vols proches (tests remboursement) :")
for v in [x for x in vols if x["proche"]]:
    h = (v["d"] - maintenant).total_seconds() / 3600
    print("   vol %d  %s -> %s  depart %s  (dans %.0f h)" % (v["id"], v["dep"], v["arr"], v["d"].strftime(F), h))
print("Reservations suspectes (fraude) : %s" % ", ".join(str(r["id"]) for r in sorted(suspectes, key=lambda r: r["id"])))
