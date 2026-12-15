# Scansion du grec ancien

La page analyse les hexamètres avec Diorisis Scan. Collez un vers par ligne. La page affiche la syllabification, la scansion et le résultat de la vérification métrique pour chaque vers.

## Essayer en local

Depuis la racine du dépôt, avec Python 3.13 ou une version compatible.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r web/requirements.txt
.venv/bin/python -m flask --app web.app run
```

Ouvrez [la page locale](http://127.0.0.1:5000).

## Mettre en ligne

Choisissez un hébergement qui exécute des conteneurs Docker. Configurez la racine du dépôt comme contexte de compilation et `web/Dockerfile` comme Dockerfile. Le service écoute sur le port fourni dans `PORT`, ou sur le port 8000 par défaut. Une fois le service publié, partagez l’URL HTTPS fournie par l’hébergeur.

Pour essayer l’image en local depuis la racine du dépôt.

```sh
docker build -f web/Dockerfile -t scansion-web .
docker run --rm -p 8000:8000 scansion-web
```

Ouvrez [la page servie par le conteneur](http://127.0.0.1:8000).
