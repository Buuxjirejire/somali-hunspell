"""Construit le dictionnaire Hunspell somali (so_SO.aff / so_SO.dic) à partir de frequences.tsv,
puis l'extension LibreOffice (.oxt) qui l'embarque.

Version 0.1 : liste de formes fléchies, filtrée par fréquence, par diversité des sources et par la
phonotaxe du somali standard (orthographe de 1972) ; les noms propres (forme presque toujours écrite
avec une majuscule) échappent au filtre phonotaxique.
Version 0.2 : règles d'affixes induites du corpus (morphologie.py) ; elles font accepter les formes
régulières rares absentes de la liste.

Usage :
    python3 construire.py [--seuil 10] [--sources 2] [--sans-affixes]
"""

import argparse
import re
import zipfile
from pathlib import Path

import morphologie

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
DIST = RACINE / "dist"
VERSION = "0.2.0"

VOYELLES = set("aeiou")
# Les digrammes sh, dh, kh notent une seule consonne.
GRAPHEMES = re.compile(r"sh|dh|kh|[a-z']")


def phonotaxe(mot):
    """Renvoie None si la forme est compatible avec la phonotaxe somalie, sinon la raison du rejet."""
    g = GRAPHEMES.findall(mot.lower())
    if "".join(g) != mot.lower():
        return "caractère hors alphabet"
    cv = ""
    for i, x in enumerate(g):
        if x in VOYELLES:
            cv += "V"
        elif x == "'":
            cv += "G"
        elif x in "yw" and i and g[i - 1] in VOYELLES and (i + 1 == len(g) or g[i + 1] not in VOYELLES):
            cv += "D"                                   # second élément de diphtongue (ay, ow, ey…)
        else:
            cv += "C"
    if len(g) > 1 and cv.startswith("CC"):
        return "groupe consonantique initial"
    if "CCC" in cv:
        return "trois consonnes de suite"
    if len(g) > 2 and cv.endswith("CC"):
        return "groupe consonantique final"
    for a, b in zip(g, g[1:]):
        if a in VOYELLES and b in VOYELLES and a != b:
            return "deux voyelles différentes contiguës"
    if re.search(r"([aeiou])\1\1", mot):
        return "voyelle triple"
    if re.search(r"([^aeiou'])\1\1", mot):
        return "consonne triple"
    if mot.startswith("'"):
        return "coup de glotte mal placé"
    return None


AFF = """# Dictionnaire orthographique somali (af-Soomaali), version {version}
# InnoVAI Djibouti — https://innovaidj.ai — licence MPL 2.0 / LGPL 3.0 / GPL 3.0 (au choix)
SET UTF-8
LANG so_SO
FLAG UTF-8

# Lettres essayées pour les suggestions, des plus fréquentes aux plus rares en somali.
TRY aoiuernldyhskgbmwtcxqfjeAOIUERNLDYHSKGBMWTCXQFJ'
WORDCHARS '’
ICONV 1
ICONV ’ '

# Disposition QWERTY (claviers somalis courants).
KEY qwertyuiop|asdfghjkl|zxcvbnm|qaw|wse|edr|rft|tgy|yhu|uji|iko|olp|azs|sxd|dcf|fvg|gbh|hnj|jmk

MAXDIFF 4
ONLYMAXDIFF
MAXNGRAMSUGS 4
# Ne pas proposer de couper un mot en deux (ya agoona) : les mots soudés sont traités par la grammaire.
NOSPLITSUGS

# Confusions fréquentes à l'écrit : longueur des voyelles, gémination, digrammes, consonnes
# pharyngales et coup de glotte.
REP {nrep}
{rep}
"""

REMPLACEMENTS = [
    # voyelles longues / brèves
    ("a", "aa"), ("aa", "a"), ("e", "ee"), ("ee", "e"), ("i", "ii"), ("ii", "i"),
    ("o", "oo"), ("oo", "o"), ("u", "uu"), ("uu", "u"),
    # consonnes géminées / simples
    ("b", "bb"), ("bb", "b"), ("d", "dd"), ("dd", "d"), ("g", "gg"), ("gg", "g"),
    ("l", "ll"), ("ll", "l"), ("m", "mm"), ("mm", "m"), ("n", "nn"), ("nn", "n"),
    ("r", "rr"), ("rr", "r"),
    # digrammes et consonnes proches
    ("d", "dh"), ("dh", "d"), ("k", "kh"), ("kh", "k"), ("h", "kh"), ("s", "sh"), ("sh", "s"),
    ("h", "x"), ("x", "h"), ("k", "q"), ("q", "k"), ("g", "q"), ("q", "g"),
    # pharyngale c et coup de glotte
    ("c", "'"), ("'", "c"), ("a", "ca"), ("ca", "a"), ("'", ""),
    # diphtongues
    ("ey", "ay"), ("ay", "ey"), ("ow", "aw"), ("aw", "ow"), ("ei", "ey"), ("ai", "ay"),
    # orthographes étrangères ou anciennes
    ("ch", "j"), ("th", "t"), ("ph", "f"), ("p", "b"), ("v", "f"), ("z", "s"),
]

DESCRIPTION = """<?xml version="1.0" encoding="UTF-8"?>
<description xmlns="http://openoffice.org/extensions/description/2006"
             xmlns:d="http://openoffice.org/extensions/description/2006"
             xmlns:xlink="http://www.w3.org/1999/xlink">
  <identifier value="ai.innovaidj.dict-so"/>
  <version value="{version}"/>
  <display-name>
    <name lang="so">Saxe higaadda af-Soomaaliga (InnoVAI)</name>
    <name lang="fr">Correcteur orthographique somali (InnoVAI)</name>
    <name lang="en">Somali spelling dictionary (InnoVAI)</name>
  </display-name>
  <publisher>
    <name xlink:href="https://innovaidj.ai" lang="en">InnoVAI Djibouti</name>
  </publisher>
  <dependencies>
    <OpenOffice.org-minimal-version value="3.0" d:name="OpenOffice.org 3.0"/>
  </dependencies>
</description>
"""

XCU = """<?xml version="1.0" encoding="UTF-8"?>
<oor:component-data xmlns:oor="http://openoffice.org/2001/registry"
    xmlns:xs="http://www.w3.org/2001/XMLSchema" oor:name="Linguistic" oor:package="org.openoffice.Office">
  <node oor:name="ServiceManager">
    <node oor:name="Dictionaries">
      <node oor:name="HunSpellDic_so" oor:op="fuse">
        <prop oor:name="Locations" oor:type="oor:string-list">
          <value>%origin%/so_SO.aff %origin%/so_SO.dic</value>
        </prop>
        <prop oor:name="Format" oor:type="xs:string"><value>DICT_SPELL</value></prop>
        <prop oor:name="Locales" oor:type="oor:string-list">
          <value>so-SO so-DJ so-ET so-KE</value>
        </prop>
      </node>
    </node>
  </node>
</oor:component-data>
"""

MANIFESTE = """<?xml version="1.0" encoding="UTF-8"?>
<manifest:manifest xmlns:manifest="http://openoffice.org/2001/manifest">
  <manifest:file-entry manifest:media-type="application/vnd.sun.star.configuration-data"
                       manifest:full-path="dictionaries.xcu"/>
</manifest:manifest>
"""


# Mots anglais courants qui passent le filtre phonotaxique (is, in, had, u sont aussi somalis).
ANGLAIS = set("""the of and to it for on are was were he she we they you this that with by from at
as be or not have has more new all can will my your our his her its an if but so do no up out about
who what which when there been would one two also news home video data game music online read share
post like just get see top best more most time year day men man women page site web free full
sex hot girl girls love life live big old car cars real team club music radio""".split())

# Abréviations somalies usuelles et symboles d'unités.
ABREVIATIONS = ["scw", "csw", "sxb", "km", "kg", "cm", "mm", "gr", "lr", "lkn", "iwm", "Dr", "Mr",
                "Prof", "Eng", "Gen", "Jen", "Sh", "Xaj"]

# Variantes d'écriture qu'une faute produit couramment : une forme rare dont une de ces variantes
# est au moins RATIO fois plus fréquente est presque toujours une faute (qoof / qof). La longueur
# de la voyelle finale est grammaticale (ninka / ninkaa, iyada / iyadaa) : elle n'est pas touchée.
RATIO = 50


def variantes(mot):
    for i, ch in enumerate(mot):
        if ch in "aeiou" and i >= len(mot) - 2:
            continue
        if ch in "aeioubdglmnr":
            if mot[i + 1:i + 2] == ch:
                yield mot[:i] + mot[i + 1:]
            else:
                yield mot[:i] + ch + mot[i:]
    for a, b in [("dh", "d"), ("kh", "k"), ("x", "h"), ("sh", "s"), ("q", "k"), ("c", "")]:
        for i in range(len(mot)):
            if mot.startswith(a, i):
                yield mot[:i] + b + mot[i + len(a):]
            if b and mot.startswith(b, i) and not mot.startswith(a, i):
                yield mot[:i] + a + mot[i + len(b):]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seuil", type=int, default=10, help="occurrences minimales")
    p.add_argument("--sources", type=int, default=2, help="familles de sources minimales")
    p.add_argument("--sans-affixes", action="store_true", help="liste de formes seule (v0.1)")
    args = p.parse_args()

    freq = {}
    with open(ICI / "frequences.tsv", encoding="utf-8") as f:
        for ligne in f:
            forme, tot, part_min, nsrc = ligne.rstrip("\n").split("\t")
            freq[forme] = (int(tot), float(part_min), int(nsrc))

    # Lettres isolées (initiales, énumérations) et abréviations.
    gardes = [c for c in "abcdefghijklmnoqrstuwxy"] + [c.upper() for c in "abcdefghijklmnopqrstuvwxyz"]
    gardes += ABREVIATIONS
    rejets = []
    for forme, (tot, part_min, nsrc) in freq.items():
        if tot < args.seuil:
            break                                       # le fichier est trié par fréquence
        if len(forme) == 1:
            continue
        # Nom propre : surtout écrit avec majuscule initiale. Les mots rares sont plus bruités
        # (titres d'articles en majuscules initiales), d'où un seuil plus strict.
        propre = part_min < (0.10 if tot >= 1000 else 0.02)
        if propre:
            # Les noms propres étrangers (Manchester, Nairobi) sont admis s'ils sont répandus.
            raison = None if nsrc >= 3 else "nom propre d'une ou deux sources"
        elif forme in ANGLAIS:
            raison = "mot anglais"
        else:
            raison = phonotaxe(forme)
            if raison is None and tot < 5000:
                for v in variantes(forme):
                    if v in freq and freq[v][0] >= RATIO * tot:
                        raison = f"variante fautive probable de {v}"
                        break
        if raison is None and nsrc < args.sources:
            raison = "une seule source"
        if raison:
            rejets.append((forme, tot, raison))
            continue
        # Forme surtout en majuscule initiale : nom propre, à écrire tel quel.
        gardes.append(forme.capitalize() if propre else forme)

    DIST.mkdir(exist_ok=True)
    gardes = sorted(set(gardes))
    regles, entrees, nouvelles = "", gardes, []
    if not args.sans_affixes:
        atteste = {f: v[0] for f, v in freq.items()}
        drapeaux, fins, _ = morphologie.induire(gardes, atteste)
        regles = morphologie.regles_aff(fins)
        # Les formes engendrées par une base n'ont plus besoin d'être listées.
        engendrees = {}
        for base, dr in drapeaux.items():
            for forme in morphologie.engendrer(base, dr, fins):
                if forme != base:
                    engendrees.setdefault(forme, (base, dr))
        clit = "".join(morphologie.CLITIQUES)
        entrees = [f"{g}/{drapeaux.get(g, '')}{clit}" for g in gardes
                   if g in drapeaux or g not in engendrees]
        # Une forme rejetée (variante fautive, phonotaxe…) que les affixes recréent est interdite
        # explicitement : magaallo/O engendrerait magaallada, rejetée au profit de magaalada.
        interdits = sorted({f for f, _, _ in rejets if f in engendrees})
        entrees += [f"{f}/!" for f in interdits]
        regles = "\n# Formes rejetées que les affixes recréeraient\nFORBIDDENWORD !\n" + regles
        nouvelles = sorted((f, b, dr) for f, (b, dr) in engendrees.items()
                           if f.lower() not in atteste)
        with open(ICI / "formes-engendrees-non-attestees.tsv", "w", encoding="utf-8") as s:
            for forme, base, dr in nouvelles:
                s.write(f"{forme}\t{base}\t{dr}\n")
        print(f"{len(drapeaux):,} bases avec drapeaux ; {len(engendrees):,} formes engendrées, "
              f"dont {len(nouvelles):,} absentes du corpus ; {len(interdits):,} formes interdites")
    rep = "\n".join(f"REP {a} {b}" for a, b in REMPLACEMENTS)
    (DIST / "so_SO.aff").write_text(
        AFF.format(version=VERSION, nrep=len(REMPLACEMENTS), rep=rep) + regles, encoding="utf-8")
    (DIST / "so_SO.dic").write_text(f"{len(entrees)}\n" + "\n".join(entrees) + "\n",
                                    encoding="utf-8")
    with open(ICI / "rejets.tsv", "w", encoding="utf-8") as s:
        for forme, tot, raison in rejets:
            s.write(f"{forme}\t{tot}\t{raison}\n")

    oxt = DIST / f"dict-so-innovai-{VERSION}.oxt"
    with zipfile.ZipFile(oxt, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("META-INF/manifest.xml", MANIFESTE)
        z.writestr("description.xml", DESCRIPTION.format(version=VERSION))
        z.writestr("dictionaries.xcu", XCU)
        z.write(DIST / "so_SO.aff", "so_SO.aff")
        z.write(DIST / "so_SO.dic", "so_SO.dic")
        z.write(RACINE / "LICENCE.md", "LICENCE.md")
    noms_propres = sum(1 for g in gardes if g[0].isupper())
    print(f"{len(gardes):,} formes gardées (dont {noms_propres:,} noms propres), "
          f"{len(rejets):,} rejetées ; {len(entrees):,} entrées dans le .dic → {oxt.name}")


if __name__ == "__main__":
    main()
