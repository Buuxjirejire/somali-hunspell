"""Règles d'affixes Hunspell du somali, induites du corpus à partir de gabarits linguistiques.

Chaque drapeau Hunspell correspond à une classe de flexion (article masculin en -ka, -ga, -ha ;
féminin en -ta, -da, -sha ; conjugaisons verbales…). Les gabarits ci-dessous sont volontairement
larges (variantes d'écriture comprises) : le corpus décide.

1. Pour chaque base du dictionnaire et chaque drapeau, on compte les formes du gabarit attestées
   dans le corpus (au moins 2 occurrences).
2. Une base reçoit le drapeau si elle atteste assez de formes (nombre et proportion minimaux).
3. Les terminaisons rarement attestées chez les bases retenues sont retirées du gabarit, puis on
   recommence (deux passes).

Les formes engendrées que le corpus n'atteste pas sont les gains de couverture (formes rares mais
régulières) ; elles sont aussi le risque principal (formes fautives acceptées) et sont listées pour
relecture.
"""

import re
from collections import Counter, defaultdict

# Déterminants suffixés après la consonne de l'article (k/g/h/∅ au masculin, t/d/sh/∅ au féminin) :
# défini, nominatif, passé, démonstratifs, interrogatif, possessifs (et leurs formes passées et
# nominatives). Union masculin + féminin : l'élagage garde ce que chaque classe atteste.
DET = """a u ii an aan aas aasi ani aa ee asta iisa iisii iisu eeda eedii eedu ooda oodii oodu
ayga aygii aygu eyga eygii aaga aagii aagu ayda aydii aydu eyda eydii aada aadii aadu
eena eenii eenu eenna eennii ayaga ayagii ayada ayadii iina iinii iinna""".split()

# Conjugaison 1 (racine à consonne finale : keen, dil). T et N : consonnes d'accord, qui
# s'assimilent selon la racine (keentay, qaadday, dishay ; keennay, dillay).
V1 = """ay Tay Nay Teen een aa Taa Naa Taan aan o To No i in a id idda iddii iddu ista istii is
aya aysa ayo ayso ayno ayaa aysaa aynaa aysaan ayaan ayay ayey aysay aynay ayseen ayeen
eya eysa eyo eyso eyno eyaa eysaa eynaa eysaan eyaan eyey eysay eynay eyseen eyeen
ey Tey Ney ayn aynin Tid Tiin Teen""".split()

# Conjugaison 2 (moyenne, impératif en -o : iibso, qaado), après retrait du -o final.
V2 = """aday atay anay ateen adeen adaa ataa annaa ataan adaan ado ato anno an anin ada
anaya anaysa anayo anayso anayno anayaa anaysaa anaynaa anaysaan anayaan
anayay anayey anaysay anaynay anayseen anayeen asho ashada ashadii ashadu adey atey""".split()

# Conjugaison 3 (impératif en -ee : samee), après retrait du -ee final ; graphies ay/ey.
V3 = """eeyay eeyey eeyeen eeyaa eeyaan eeyo eeya ee
aysay eysay aynay eynay ayseen eyseen aysaa eysaa aynaa eynaa aysaan eysaan ayso eyso ayno eyno
ayn eyn aynin eynin aynta eynta ayntii eyntii
aynaya eynaya aynayo eynayo aynaysa eynaysa aynayaa eynayaa aynaysaa eynaysaa aynaynaa
eynaynaa aynayaan eynayaan aynaysaan eynaysaan aynayay eynayay aynayey eynayey
aynaysay eynaysay aynayeen eynayeen""".split()


V1_COMMUNES = [("", f) for f in V1 if f[0] not in "TN"]

# drapeau : (description, condition Python sur la base, condition Hunspell, [(retrait, ajout)])
GABARITS = {
    "K": ("masculin en -ka (dalka, ninkii)", r"[^aeiou']$", "[^aeiou']",
          [("", "k" + d) for d in DET]),
    "G": ("masculin en -ga (guriga, buugga)", r"[a-z]$", ".", [("", "g" + d) for d in DET]),
    "H": ("masculin en -ha après voyelle", r"[aeiou]$", "[aeiou]", [("", "h" + d) for d in DET]),
    "Z": ("article élidé après c, x, q, h, ' (magaca, gabadha)", r"[cxqh']$", "[cxqh']",
          [("", d) for d in DET]),
    "A": ("pluriel en -o : naago → naagaha, naagihii", r"o$", "o",
          [("o", p + d) for p in ("ah", "ih", "uh") for d in DET]),
    "B": ("nom en -e : aabbe → aabbaha, aabbihii", r"e$", "e",
          [("e", p + d) for p in ("ah", "ih", "eh") for d in DET]),
    "T": ("féminin en -ta (naagta)", r"[^aeiou']$", "[^aeiou']", [("", "t" + d) for d in DET]),
    "D": ("féminin en -da (bisadda, hooyada)", r"[a-z]$", ".", [("", "d" + d) for d in DET]),
    "O": ("féminin en -o : magaalo → magaalada", r"o$", "o", [("o", "ad" + d) for d in DET]),
    "S": ("féminin en -l : hal → hasha", r"l$", "l", [("l", "sh" + d) for d in DET]),
    "V": ("verbe, conjugaison 1, formes communes (keen → keenay, keenayaa)", r"[^aeiou']$",
          "[^aeiou']", V1_COMMUNES + [("", "n" + f[1:]) for f in V1 if f[0] == "N"]),
    "Q": ("verbe, conjugaison 1, accord en t (keentay)", r"[^aeiou']$", "[^aeiou']",
          [("", "t" + f[1:]) for f in V1 if f[0] == "T"]),
    "R": ("verbe, conjugaison 1, accord en d (qaadday)", r"[^aeiou']$", "[^aeiou']",
          [("", "d" + f[1:]) for f in V1 if f[0] == "T"]),
    "X": ("verbe, conjugaison 1 en -l (dil → dishay, dillay)", r"l$", "l",
          [("l", "sh" + f[1:]) for f in V1 if f[0] == "T"] + [("", "l" + f[1:]) for f in V1 if f[0] == "N"]),
    "Y": ("verbe, conjugaison 2 (iibso → iibsaday)", r"o$", "o", [("o", f) for f in V2]),
    "U": ("verbe, conjugaison 3 (samee → sameeyay, samaysay)", r"ee$", "ee", [("ee", f) for f in V3]),
}

# Clitiques de coordination : -na « et », -se « mais » (dalkana, isagase).
CLITIQUES = {"N": "na", "E": "se"}

MIN_FORMES = 4        # formes « longues » attestées minimales pour attribuer un drapeau
MIN_PART = 0.20       # part minimale des terminaisons longues (gardées) du gabarit attestées
LONGUE = 3            # les terminaisons de moins de 3 lettres (-ka, -ay) coïncident trop souvent
                      # avec d'autres mots : elles sont engendrées mais ne comptent pas comme preuve
MIN_TAUX_FIN = 0.08   # une terminaison est gardée si au moins 8 % des bases retenues l'attestent
TAUX_FAMILLE = 3e-4   # une forme ne compte comme preuve que si sa fréquence atteint cette part de
                      # la forme la plus fréquente de la famille (ninteen : 8 contre 415 000 pour nin)
NOMINALES = "KGHZABTDOS"
VERBALES_LIEES = "QRX"   # accords t, d, sh : seulement pour une base déjà reconnue comme verbe (V)


def former(base, retrait, ajout):
    if retrait and not base.endswith(retrait):
        return None
    return (base[:-len(retrait)] if retrait else base) + ajout


def induire(bases, atteste, journal=print):
    """bases : formes du dictionnaire (casse conservée) ; atteste : {forme du corpus en minuscules:
    occurrences}. Renvoie ({base: drapeaux}, {drapeau: [(retrait, ajout)]}, statistiques)."""
    conds = {f: re.compile(g[1]) for f, g in GABARITS.items()}
    # Index inverse : terminaison ajoutée → [(drapeau, entrée)], pour parcourir le corpus une fois.
    par_ajout = defaultdict(list)
    for f, g in GABARITS.items():
        for e in g[3]:
            par_ajout[e[1]].append((f, e))
    longueurs = sorted({len(a) for a in par_ajout})
    bases_min = {b.lower() for b in bases if len(b) >= 2}
    vues = defaultdict(set)                      # (base minuscule, drapeau) → entrées attestées
    famille = {b: atteste.get(b, 0) for b in bases_min}   # forme la plus fréquente de la famille
    candidates = []
    for w in atteste:
        for n in longueurs:
            if n >= len(w):
                break
            for f, (retrait, ajout) in par_ajout.get(w[-n:], ()):
                base = w[:-n] + retrait
                if base in bases_min:
                    candidates.append((base, f, (retrait, ajout), atteste[w]))
                    famille[base] = max(famille[base], atteste[w])
    for base, f, e, c in candidates:
        if c >= max(2, TAUX_FAMILLE * famille[base]):
            vues[(base, f)].add(e)
    del candidates

    fins = {f: list(g[3]) for f, g in GABARITS.items()}
    pivots = {f: None for f in fins}             # terminaison la plus attestée, exigée ensuite
    for passe in range(2):
        attribution = defaultdict(str)
        usage = {f: Counter() for f in fins}
        retenues = Counter()
        for (b, f), entrees in vues.items():
            if not conds[f].search(b) or (pivots[f] and pivots[f] not in entrees):
                continue
            longues = [e for e in fins[f] if len(e[1]) >= LONGUE]
            preuves = entrees.intersection(longues)
            if len(preuves) >= MIN_FORMES and len(preuves) >= MIN_PART * len(longues):
                attribution[b] += f
                retenues[f] += 1
                usage[f].update(entrees.intersection(fins[f]))
        stats = {}
        for f in fins:
            n = retenues[f]
            gardees = [e for e in fins[f] if n and usage[f][e] / n >= MIN_TAUX_FIN]
            stats[f] = (n, len(GABARITS[f][3]), len(gardees))
            if passe == 0:
                fins[f] = gardees
                if usage[f]:                     # égalités départagées par l'ordre alphabétique
                    pivots[f] = max(usage[f].items(), key=lambda x: (x[1], x[0]))[0]
        journal(f"passe {passe + 1} : " + ", ".join(f"{f}={n} bases/{g} fins" for f, (n, _, g) in
                                                      stats.items()))
    journal("pivots : " + ", ".join(f"{f}=-{e[1]}" for f, e in pivots.items() if e))
    # Les attributions sont faites sur les minuscules ; on les reporte sur la forme du dictionnaire.
    # Noms propres : seulement les classes nominales (Soomaaliyada, Muqdishada…).
    resultat = {}
    for b in bases:
        dr = attribution.get(b.lower(), "")
        if b[:1].isupper():
            dr = "".join(f for f in dr if f in NOMINALES)
        if "V" not in dr:
            dr = "".join(f for f in dr if f not in VERBALES_LIEES)
        if "X" in dr:                            # racine en -l : accord en sh, pas en t ni d
            dr = dr.replace("Q", "").replace("R", "")
        if dr:
            resultat[b] = "".join(sorted(set(dr)))
    return resultat, fins, stats


def regles_aff(fins):
    """Texte des règles SFX ; chaque terminaison accepte ensuite les clitiques -na et -se."""
    lignes = []
    suite = "".join(CLITIQUES)
    for f, entrees in fins.items():
        if not entrees:
            continue
        lignes.append(f"\n# {GABARITS[f][0]}")
        lignes.append(f"SFX {f} Y {len(entrees)}")
        for retrait, ajout in entrees:
            cond = GABARITS[f][2]
            if retrait and not cond.endswith(retrait):
                cond = retrait                   # la condition doit inclure la partie retirée
            lignes.append(f"SFX {f} {retrait or '0'} {ajout}/{suite} {cond}")
    for f, c in CLITIQUES.items():
        lignes.append(f"\n# clitique -{c}")
        lignes.append(f"SFX {f} Y 1")
        lignes.append(f"SFX {f} 0 {c} .")
    return "\n".join(lignes) + "\n"


def engendrer(base, drapeaux, fins):
    """Toutes les formes que Hunspell acceptera pour cette base (sans clitiques)."""
    formes = {base}
    for f in drapeaux:
        for e in fins.get(f, []):
            forme = former(base, *e)
            if forme:
                formes.add(forme)
    return formes
