"""Compte la fréquence des formes de mots somalies dans le corpus nettoyé de Somali GPT.

Lit les fichiers ``*.jsonl.zst`` de ``recherche/somali-gpt/corpus/propre/mono`` en flux et
écrit ``frequences.tsv`` (forme<TAB>occurrences<TAB>part en minuscules<TAB>nombre de sources).

La mémoire du Mac (8 Go) impose un comptage approché : quand le dictionnaire dépasse
``--max-formes`` entrées, les formes vues une seule fois sont éliminées (élagage à la Misra-Gries
simplifié). Les formes fréquentes, les seules utiles au dictionnaire, ne sont pas touchées.

Usage :
    ~/somali-gpt-env/bin/python -I frequences.py [--exclure wikipedia] [--limite N]
"""

import argparse
import io
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import zstandard

ICI = Path(__file__).resolve().parent
MONO = ICI.parents[1] / "somali-gpt" / "corpus" / "propre" / "mono"

# Alphabet somali officiel (1972) : pas de p, v, z ; l'apostrophe note le coup de glotte (su'aal).
MOT = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*")
ETRANGER = re.compile(r"[pvzPVZ]")


def lire(fichier):
    with open(fichier, "rb") as f:
        flux = io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(f), encoding="utf-8")
        for ligne in flux:
            try:
                yield json.loads(ligne)["text"]
            except (ValueError, KeyError):
                continue


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--exclure", nargs="*", default=["wikipedia"],
                   help="sources gardées hors comptage (jeu de contrôle)")
    p.add_argument("--limite", type=int, default=0, help="documents maximum par fichier (essai)")
    p.add_argument("--max-formes", type=int, default=4_000_000)
    p.add_argument("--sortie", default=str(ICI / "frequences.tsv"))
    args = p.parse_args()

    fichiers = sorted(f for f in MONO.glob("*.jsonl.zst")
                      if f.name.split("-0")[0] not in args.exclure)
    compte = Counter()
    sources = Counter()   # forme -> masque binaire des sources, pour écarter les tics d'un seul site
    noms = sorted({f.name.split("-0")[0] for f in fichiers})
    total = elagages = 0
    debut = time.time()
    for fichier in fichiers:
        source = fichier.name.split("-0")[0]
        local = Counter()                         # comptes du seul fichier courant
        for n, texte in enumerate(lire(fichier)):
            if args.limite and n >= args.limite:
                break
            for m in MOT.findall(texte):
                m = m.replace("’", "'")
                if ETRANGER.search(m) or len(m) > 30 or (m.isupper() and len(m) > 1):
                    continue
                local[m] += 1
                total += 1
            if len(local) > args.max_formes // 2:
                for forme in [f for f, c in local.items() if c <= 1]:
                    del local[forme]
                elagages += 1
        bit = 1 << noms.index(source)
        for forme, c in local.items():
            compte[forme] += c
            sources[forme] |= bit
        del local
        if len(compte) > args.max_formes:
            for forme in [f for f, c in compte.items() if c <= 1]:
                del compte[forme]
                del sources[forme]
            elagages += 1
        print(f"{fichier.name}: {total:,} mots, {len(compte):,} formes, "
              f"{elagages} élagages, {time.time() - debut:.0f} s", file=sys.stderr, flush=True)

    # Regroupe la forme minuscule et la forme à majuscule initiale (début de phrase, noms propres).
    regroupe = {}
    for forme, c in compte.items():
        cle = forme.lower()
        tot, mins, src = regroupe.get(cle, (0, 0, 0))
        regroupe[cle] = (tot + c, mins + (c if forme == cle else 0), src | sources[forme])
    with open(args.sortie, "w", encoding="utf-8") as s:
        for cle, (tot, mins, src) in sorted(regroupe.items(), key=lambda x: -x[1][0]):
            if tot >= 2:
                s.write(f"{cle}\t{tot}\t{mins / tot:.3f}\t{bin(src).count("1")}\n")
    print(f"Écrit {args.sortie} ({total:,} mots lus)", file=sys.stderr)


if __name__ == "__main__":
    main()
