"""Évalue le dictionnaire Hunspell somali sur Wikipédia somalie (gardée hors du comptage).

1. Couverture : part des mots du texte de contrôle reconnus par le dictionnaire.
2. Fautes simulées : des mots corrects reçoivent une faute typique (voyelle longue/brève,
   gémination, digramme, lettre omise, ajoutée ou inversée) ; on mesure la détection et le rang
   de la bonne forme parmi les suggestions de Hunspell. Le jeu est figé dans jeu-fautes.tsv pour
   comparer les versions : mots de départ fréquents (au moins 1 000 occurrences dans le corpus),
   fautes absentes du corpus (de vrais non-mots, indépendamment du dictionnaire testé).

Écrit les résultats dans evaluation.json (ou le fichier donné par --sortie).

Usage :
    ~/somali-gpt-env/bin/python evaluer.py [--fautes 1000] [--dic ../dist/so_SO]
"""

import argparse
import json
import random
import subprocess
from collections import Counter
from pathlib import Path

from frequences import ETRANGER, MONO, MOT, lire

ICI = Path(__file__).resolve().parent
DIC = ICI.parent / "dist" / "so_SO"


def hunspell_inconnus(mots, dic=DIC):
    sortie = subprocess.run(["hunspell", "-d", str(dic), "-l"], input="\n".join(mots),
                            capture_output=True, text=True, check=True).stdout
    return set(sortie.split())


def hunspell_suggestions(mots, dic=DIC):
    """Renvoie {mot: None si reconnu, sinon liste des suggestions}."""
    sortie = subprocess.run(["hunspell", "-d", str(dic), "-a"],
                            input="\n".join("^" + m for m in mots),
                            capture_output=True, text=True, check=True).stdout
    # Hunspell répond à chaque ligne lue par un bloc terminé par une ligne vide.
    blocs = sortie.split("\n", 1)[1].split("\n\n")
    res = {}
    for mot, bloc in zip(mots, blocs):
        l = bloc.strip().splitlines()[0] if bloc.strip() else "*"
        if l[0] in "*+-":
            res[mot] = None
        elif l[0] == "&":
            res[mot] = [s.strip() for s in l.split(":", 1)[1].split(",")]
        else:                                           # « # » : aucune suggestion
            res[mot] = []
    return res


def fauter(mot, rng):
    """Applique une faute typique de l'écrit somali ; None si aucune n'est possible."""
    essais = []
    for i, ch in enumerate(mot):
        if ch in "aeiou":
            if mot[i:i + 2] == ch * 2:
                essais.append(mot[:i] + mot[i + 1:])            # voyelle longue → brève
            elif mot[i - 1:i] != ch:
                essais.append(mot[:i] + ch + mot[i:])           # brève → longue
        if ch in "bdglmnr" and mot[i:i + 2] == ch * 2:
            essais.append(mot[:i] + mot[i + 1:])                # géminée → simple
    for a, b in [("dh", "d"), ("kh", "k"), ("x", "h"), ("c", ""), ("q", "k"), ("sh", "s")]:
        if a in mot:
            essais.append(mot.replace(a, b, 1))
    i = rng.randrange(len(mot))
    essais.append(mot[:i] + mot[i + 1:])                        # lettre omise
    if len(mot) > 3:
        j = rng.randrange(len(mot) - 1)
        essais.append(mot[:j] + mot[j + 1] + mot[j] + mot[j + 2:])  # inversion
    essais = [e for e in essais if e and e != mot]
    return rng.choice(essais) if essais else None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--fautes", type=int, default=1000)
    p.add_argument("--graine", type=int, default=2026)
    p.add_argument("--dic", default=str(DIC), help="dictionnaire testé (sans extension)")
    p.add_argument("--sortie", default=str(ICI / "evaluation.json"))
    args = p.parse_args()
    rng = random.Random(args.graine)

    mots = Counter()
    for f in sorted(MONO.glob("wikipedia-*.jsonl.zst")):
        for texte in lire(f):
            for m in MOT.findall(texte):
                m = m.replace("’", "'")
                if not (m.isupper() and len(m) > 1):
                    mots[m] += 1
    total = sum(mots.values())
    inconnus = hunspell_inconnus(list(mots), args.dic)
    connus = total - sum(mots[m] for m in inconnus)
    somalis = {m: c for m, c in mots.items() if not ETRANGER.search(m)}
    connus_so = sum(c for m, c in somalis.items() if m not in inconnus)
    frequents_inconnus = sorted(((mots[m], m) for m in inconnus), reverse=True)[:60]

    jeu = ICI / "jeu-fautes.tsv"
    if jeu.exists():
        paires = dict(l.rstrip("\n").split("\t") for l in jeu.open(encoding="utf-8"))
    else:
        corpus = {}
        with open(ICI / "frequences.tsv", encoding="utf-8") as f:
            for l in f:
                forme, tot = l.split("\t", 2)[:2]
                corpus[forme] = int(tot)
        # Mots de départ tirés selon leur fréquence dans le texte de contrôle.
        candidats = [m for m in mots if m.islower() and len(m) >= 4 and corpus.get(m, 0) >= 1000]
        poids = [mots[m] for m in candidats]
        paires = {}
        while len(paires) < args.fautes:
            bon = rng.choices(candidats, poids)[0]
            faux = fauter(bon, rng)
            if faux and faux not in paires and faux not in corpus:
                paires[faux] = bon
        jeu.write_text("".join(f"{f}\t{b}\n" for f, b in paires.items()), encoding="utf-8")
    sugg = hunspell_suggestions(list(paires), args.dic)
    detectees = [f for f in paires if sugg[f] is not None]
    top1 = sum(1 for f in detectees if sugg[f][:1] == [paires[f]])
    top5 = sum(1 for f in detectees if paires[f] in sugg[f][:5])

    resultats = {
        "mots_controle": total, "taux_connu": connus / total, "taux_connu_somali": connus_so /
        sum(somalis.values()), "fautes": len(paires), "detection": len(detectees) / len(paires),
        "top1": top1 / len(detectees), "top5": top5 / len(detectees),
        "inconnus_frequents": [m for _, m in frequents_inconnus],
        "exemples": [(f, paires[f], (sugg[f] or [])[:5]) for f in list(paires)[:25]],
    }
    Path(args.sortie).write_text(json.dumps(resultats, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in resultats.items() if k != "exemples"}, ensure_ascii=False,
                     indent=1))


if __name__ == "__main__":
    main()
