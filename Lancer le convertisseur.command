#!/bin/bash
# Double-clique ce fichier pour lancer le Convertisseur WebP.
# Au premier lancement, il crée un petit environnement isolé et installe Pillow.
# (Nécessite le Python système de macOS, qui contient l'interface graphique.)

cd "$(dirname "$0")" || exit 1

PYSYS="/usr/bin/python3"
VENV=".venv"

# 1) Crée l'environnement isolé s'il n'existe pas encore.
if [ ! -d "$VENV" ]; then
    echo "Première configuration : création de l'environnement…"
    "$PYSYS" -m venv "$VENV" || {
        echo "Échec de la création de l'environnement."; read -r; exit 1;
    }
fi

PY="$VENV/bin/python3"

# 2) Installe Pillow si absent.
if ! "$PY" -c "import PIL" 2>/dev/null; then
    echo "Installation de Pillow (une seule fois)…"
    "$PY" -m pip install --upgrade pip >/dev/null 2>&1
    "$PY" -m pip install Pillow || {
        echo "Échec de l'installation de Pillow."; read -r; exit 1;
    }
fi

# 3) Glisser-déposer facultatif (n'échoue pas si indisponible).
if ! "$PY" -c "import tkinterdnd2" 2>/dev/null; then
    "$PY" -m pip install tkinterdnd2 >/dev/null 2>&1 || true
fi

# 4) Lance l'app.
exec "$PY" convertisseur_webp.py
