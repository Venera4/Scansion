"""Extension autonome de Diorisis : classification et motifs entre vers.

Utilisation Colab, après création de `poem` :
    from motifs_hexametres import exporter_analyse
    chemins = exporter_analyse(poem, dossier='/content')

Les numéros par défaut sont des indices de résultats Diorisis, PAS des numéros
de lignes sources. Fournir numeros=[...] pour des références philologiques.
Les césures et les répétitions lexicales ne sont pas analysées.
"""
import csv
import json
import re
from itertools import product
from pathlib import Path


def classer_scansion(scansion, analyse):
    r = dict(scansion_par_pieds='', signature='', categories='',
             longues_initiales='', statut='À vérifier')
    r.update({f'pied_{i}': '' for i in range(1, 7)})
    s = re.sub(r'\s+', '', scansion).translate(str.maketrans({'–':'—', '-':'—', '˘':'⏑'}))
    if str(analyse).strip().lower() != 'hexameter':
        r['statut'] = 'À vérifier : hexamètre non reconnu ou incomplet'
        return r
    if not s or any(c not in '—⏑⏓⏒xX' for c in s):
        r['statut'] = 'À vérifier : quantité inconnue ou notation complexe'
        return r
    if any(c not in '—⏑' for c in s[:-1]):
        r['statut'] = 'À vérifier : quantité interne ambiguë'
        return r
    solutions = []
    for types in product('DS', repeat=5):
        pieds = ['—⏑⏑' if t == 'D' else '——' for t in types]
        debut = ''.join(pieds)
        if s.startswith(debut) and len(s) == len(debut)+2 and s[len(debut)] == '—':
            solutions.append((''.join(types), pieds+[s[-2:]]))
    if len(solutions) != 1:
        r['statut'] = 'À vérifier : découpage non unique ou impossible'
        return r
    signature, pieds = solutions[0]
    categories = []
    if signature[-1] == 'S': categories.append('spondaïque')
    if signature == 'DDDDD': categories.append('holodactylique')
    if signature == 'SSSSS': categories.append('holospondaïque')
    r.update(scansion_par_pieds=' | '.join(pieds), signature=signature,
             categories=' ; '.join(categories),
             longues_initiales=len(s)-len(s.lstrip('—')), statut='Classé')
    r.update({f'pied_{i}': p for i,p in enumerate(pieds,1)})
    return r


def preparer_vers(poem, numeros=None):
    donnees = list(poem.scannedDocument)
    if numeros is None: numeros = list(range(1, len(donnees)+1))
    else: numeros = list(numeros)
    if len(numeros) != len(donnees):
        raise ValueError('Un numéro est nécessaire pour chaque résultat Diorisis.')
    if any(type(n) is not int for n in numeros) or any(b <= a for a,b in zip(numeros,numeros[1:])):
        raise ValueError('Les numéros doivent être des entiers strictement croissants.')
    return [dict(numero=n, texte=texte, scansion_diorisis=d.get('scansion',''),
                 analyse_diorisis=d.get('analysis',''),
                 **classer_scansion(d.get('scansion',''), d.get('analysis','')))
            for n,(texte,d) in zip(numeros,donnees)]


def detecter_motifs(vers, min_serie=2, max_interruption=3,
                    min_flanc=2, seuil_longues=3, max_bloc=4,
                    distances=(2,), tailles_partielles=(1,2,3)):
    """Motifs exacts uniquement ; sous-séries d'une même série supprimées.

    distances=(2,) cherche A-B-A ; (2,3,4) autorise des encadrements plus longs.
    Séries partielles : préfixes et suffixes de 1, 2 ou 3 pieds par défaut.
    Les plages maximales qui satisfont un critère sont conservées ; les motifs
    de familles différentes peuvent se chevaucher.
    """
    if min_serie < 2 or min_flanc < 1 or max_interruption < 1 or max_bloc < 2:
        raise ValueError('Paramètres de longueur invalides.')
    if seuil_longues < 1 or any(d < 2 for d in distances):
        raise ValueError('Seuil ou distances invalides.')
    if any(k not in range(1,6) for k in tailles_partielles):
        raise ValueError('Comparer de 1 à 5 pieds.')
    motifs, vus = [], set()

    def ajouter(type_, groupe, detail, motif='', repetitions='', centre=None):
        refs = [v['numero'] for v in groupe]
        cle = (type_, tuple(refs), motif)
        if cle in vus: return
        vus.add(cle)
        motifs.append(dict(type=type_, debut=refs[0], fin=refs[-1],
            vers_concernes=' ; '.join(map(str,refs)),
            signatures=' / '.join(v['signature'] for v in groupe),
            motif=motif, repetitions=repetitions,
            vers_centraux=' ; '.join(str(v['numero']) for v in (centre or [])),
            description=detail, statut='Détecté sur les scansions Diorisis'))

    # Les inconnus ET les sauts de numérotation coupent les séquences.
    segments, courant = [], []
    for v in vers:
        if v['statut'] != 'Classé':
            if courant: segments.append(courant)
            courant = []
            continue
        if courant and v['numero'] != courant[-1]['numero']+1:
            segments.append(courant)
            courant = []
        courant.append(v)
    if courant: segments.append(courant)

    def series(segment, valeurs, type_, description):
        i = 0
        while i < len(valeurs):
            j = i+1
            while j < len(valeurs) and valeurs[j] == valeurs[i]: j += 1
            if j-i >= min_serie:
                ajouter(type_, segment[i:j], description, valeurs[i], j-i)
            i = j

    for seg in segments:
        sig = [v['signature'] for v in seg]
        n = len(seg)
        series(seg, sig, 'signatures_identiques', 'Même succession des cinq premiers pieds.')
        for k in tailles_partielles:
            series(seg, [s[:k] for s in sig], 'debuts_communs',
                   f'Mêmes {k} premiers pieds ; césures non comparées.')
            series(seg, [s[-k:] for s in sig], 'fins_communes',
                   f'Mêmes {k} pieds à la fin des cinq premiers pieds ; pied final exclu.')

        for distance in sorted(set(distances)):
            for i in range(n-distance):
                j = i+distance
                if sig[i] != sig[j] or all(s == sig[i] for s in sig[i+1:j]): continue
                inverse = sig[i].translate(str.maketrans('DS','SD'))
                complement = all(s == inverse for s in sig[i+1:j])
                ajouter('encadrement_complementaire' if complement else 'encadrement',
                    seg[i:j+1],
                    'Extrêmes identiques ; centre complémentaire D↔S pied par pied.' if complement
                    else 'Extrêmes identiques ; au moins une signature centrale différente.',
                    sig[i]+' / centre / '+sig[j], centre=seg[i+1:j])

        # Blocs périodiques maximaux, de période minimale (pas AA comme AB).
        for p in range(2,max_bloc+1):
            for i in range(n-2*p+1):
                bloc = sig[i:i+p]
                if any(p%q == 0 and all(bloc[t] == bloc[t%q] for t in range(p))
                       for q in range(1,p)): continue
                if sig[i+p:i+2*p] != bloc: continue
                if i > 0 and sig[i-1] == bloc[-1]: continue
                j = i+2*p
                while j < n and sig[j] == bloc[(j-i)%p]: j += 1
                ajouter('alternance' if p == 2 else 'bloc_repete', seg[i:j],
                    f'Période de {p} vers ; {(j-i)//p} blocs complets et {(j-i)%p} vers supplémentaires.',
                    ' / '.join(bloc), (j-i)//p)

        # Regrouper les plages vrai/faux de la propriété « longues initiales ».
        valeurs = [v['longues_initiales'] >= seuil_longues for v in seg]
        plages = []
        i = 0
        while i < n:
            j = i+1
            while j < n and valeurs[j] == valeurs[i]: j += 1
            plages.append((i,j,valeurs[i]))
            if valeurs[i] and j-i >= min_serie:
                ajouter('serie_longues_initiales', seg[i:j],
                        f'Au moins {seuil_longues} syllabes longues initiales par vers.',
                        f'longues_initiales >= {seuil_longues}', j-i)
            i = j
        for gauche,centre,droite in zip(plages,plages[1:],plages[2:]):
            a,b,vg = gauche
            c,d,vc = centre
            e,f,vd = droite
            if vg and not vc and vd and b-a >= min_flanc and f-e >= min_flanc and d-c <= max_interruption:
                identiques = len(set(sig[c:d])) == 1
                ajouter('serie_interrompue', seg[a:f],
                    f'Débuts avec au moins {seuil_longues} longues : {b-a} vers, '
                    f'interruption de {d-c} vers, reprise sur {f-e} vers. '
                    + ('Signatures centrales identiques.' if identiques and d-c > 1
                       else 'Un seul vers central.' if d-c == 1 else 'Signatures centrales différentes.'),
                    f'longues_initiales >= {seuil_longues}', centre=seg[c:d])

    motifs.sort(key=lambda m:(m['debut'],m['fin'],m['type'],m['motif']))
    for i,m in enumerate(motifs,1): m['id_motif'] = f'M{i:04d}'
    return motifs


def exporter_analyse(poem, dossier='/content', numeros=None, **parametres):
    vers = preparer_vers(poem, numeros=numeros)
    motifs = detecter_motifs(vers, **parametres)
    for v in vers:
        v['motifs'] = ' ; '.join(m['id_motif'] for m in motifs if m['debut'] <= v['numero'] <= m['fin'])
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    champs_vers = ['numero','texte','scansion_diorisis','analyse_diorisis',
        'scansion_par_pieds','signature','categories','longues_initiales',
        *[f'pied_{i}' for i in range(1,7)],'statut','motifs']
    champs_motifs = ['id_motif','type','debut','fin','vers_concernes','signatures',
                     'motif','repetitions','vers_centraux','description','statut']
    chemins = []
    for nom,lignes,champs in [('vers_analyses.csv',vers,champs_vers),
                              ('motifs_metriques.csv',motifs,champs_motifs)]:
        chemin = dossier/nom
        with chemin.open('w',encoding='utf-8-sig',newline='') as f:
            w = csv.DictWriter(f,fieldnames=champs,delimiter=';')
            w.writeheader()
            w.writerows(lignes)
        chemins.append(str(chemin))
    # Provenance des paramètres, sans prétendre connaître la version de Diorisis.
    (dossier/'parametres_motifs.json').write_text(json.dumps({
        'module_version':'1.0', 'parametres_personnalises':parametres,
        'numerotation':'fournie par utilisateur' if numeros is not None else 'ordre des résultats Diorisis',
        'limites':'Césures, répétitions lexicales et interprétation littéraire non analysées.'
    },ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{len(vers)} vers ; {sum(v["statut"] != "Classé" for v in vers)} à vérifier ; {len(motifs)} motifs.')
    if numeros is None:
        print('Attention : numéros = ordre des résultats Diorisis, pas numéros de lignes sources.')
    return chemins
