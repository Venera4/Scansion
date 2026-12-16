import re
import sys
from pathlib import Path
from threading import Lock

from flask import Flask, render_template, request

from diorisisscan.motifs_hexametres import classer_scansion, detecter_motifs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "diorisisscan"))
try:
    import datrie  # Ensure the scanner never attempts an interactive installation.
    import prosodyScanner3 as scanner
finally:
    sys.path.pop(0)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
scanner_lock = Lock()
EXEMPLE = "Μῆνιν ἄειδε θεὰ Πηληϊάδεω Ἀχιλῆος"
TITRES_REPETITIONS = {
    "signatures_identiques": "Répétition simple",
    "encadrement": "Retour du schéma",
    "encadrement_complementaire": "Encadrement complémentaire",
}


def simplifier_scansion(scansion, metre):
    scansion = scansion.translate(str.maketrans("–—", "--"))
    if metre == "hexameter":
        scansion = re.sub(r"[⏒⏓xX]$", "-", scansion)
    # In a linked group, the final symbol carries the metrical quantity.
    scansion = re.sub(r"(?:[⏑⏒⏓-]͜)+([⏑-])", r"\1", scansion)
    if re.fullmatch(r"[-⏑]+", scansion):
        return scansion
    return "Quantités à vérifier"


@app.route("/", methods=["GET", "POST"])
def index():
    texte = request.form.get("texte", "")
    erreur = None
    resultats = []
    if request.method == "POST":
        lignes = [ligne.strip() for ligne in texte.splitlines() if ligne.strip()]
        if not lignes:
            erreur = "Saisissez au moins un vers."
        elif len(texte) > 10_000 or len(lignes) > 50:
            erreur = "Limitez le texte à 50 vers et 10 000 caractères."
        elif any(len(ligne) > 250 for ligne in lignes):
            erreur = "Limitez chaque vers à 250 caractères."
        else:
            for vers in lignes:
                analyse = None
                if "@" not in vers:  # Diorisis uses this character as a line separator.
                    try:
                        with scanner_lock:
                            document = scanner.doc(form=vers, verse=True, metre="hex", addUnknowns=False)
                        if document.scannedDocument:
                            analyse = document.scannedDocument[0][1]
                    except (IndexError, ValueError):
                        app.logger.warning("Vers impossible à analyser dans Diorisis.")
                classement = None
                scansion_affichee = ""
                if analyse:
                    scansion_affichee = simplifier_scansion(
                        analyse["scansion"], analyse["analysis"]
                    )
                    classement = classer_scansion(scansion_affichee, analyse["analysis"])
                resultats.append((vers, analyse, classement, scansion_affichee))

    vers_classes = [
        {"numero": numero, **classement}
        for numero, (_, analyse, classement, _) in enumerate(resultats, start=1)
        if analyse and analyse["syllables"]
    ]
    repetitions = [
        {**motif, "titre": TITRES_REPETITIONS[motif["type"]]}
        for motif in detecter_motifs(vers_classes, distances=(2,), tailles_partielles=())
        if motif["type"] in TITRES_REPETITIONS
    ]
    return render_template(
        "index.html", texte=texte, exemple=EXEMPLE, erreur=erreur,
        resultats=resultats, repetitions=repetitions,
    ), 400 if erreur else 200


@app.errorhandler(413)
def texte_trop_long(_):
    return render_template(
        "index.html", texte="", exemple=EXEMPLE,
        erreur="Le texte envoyé est trop volumineux.", resultats=[]
    ), 413
