# Batch WebP Converter

A small macOS app to batch-convert a folder of photos (JPEG, PNG, TIFF…) to
**WebP** for the web, with **adaptive resolution** and optional **SEO renaming**.
Bilingual interface (English / French, toggle in the top-right corner).

## Features

- **Adaptive resolution.** You give a box (e.g. `1200 × 800`). The app detects
  each photo's orientation and orients the box automatically — landscape fits in
  `1200×800`, portrait in `800×1200` — always keeping the original aspect ratio.
- **Batch.** Point it at a folder; it writes the converted files into a `web`
  subfolder and never touches your originals.
- **Adjustable WebP quality** (82 is a good default for the web).
- **Optional SEO renaming** by keyword categories. Fill *Activity*, *Specialty*
  and *Location*; the app picks one keyword from each and adds a unique number:
  `photographer-wedding-limoges-001.webp`. Empty categories are skipped.
- **EXIF orientation** respected; **drag-and-drop** a folder (if `tkinterdnd2`
  is available, installed automatically), or use the **Choose…** button.

## Requirements

- macOS with its built-in system Python (`/usr/bin/python3`, ships Tkinter).
- Everything else (Pillow, drag-and-drop) is installed automatically on first
  launch into a local `.venv` — no terminal needed.

## Usage

1. Double-click **`Launch the converter.command`**.
   - First time only: macOS may block an "unidentified" file. Right-click the
     file → **Open** → **Open**.
   - First launch installs what it needs (a few seconds, once).
2. Choose the photos folder (button or drag-and-drop).
3. Set the box (e.g. `1200 × 800`), quality, and — optionally — the SEO keywords.
4. Click **Convert**. The output folder opens automatically when it's done.

Supported inputs: JPG, JPEG, PNG, TIFF, BMP, WEBP, HEIC.

## License

MIT — see [LICENSE](LICENSE).

---

# Convertisseur WebP par lots (Français)

Petite app macOS pour convertir par lots un dossier de photos (JPEG, PNG, TIFF…)
en **WebP** pour le web, avec **résolution adaptative** et **renommage SEO**
optionnel. Interface bilingue (bouton FR/EN en haut à droite).

## Fonctions

- **Résolution adaptative.** Tu donnes une boîte (ex. `1200 × 800`). L'app
  détecte l'orientation de chaque photo et oriente la boîte automatiquement —
  paysage dans `1200×800`, portrait dans `800×1200` — en conservant toujours le
  ratio d'origine.
- **Par lots.** Tu indiques un dossier ; les WebP sont créés dans un sous-dossier
  `web` et tes originaux ne sont jamais modifiés.
- **Qualité WebP réglable** (82 = bon compromis web).
- **Renommage SEO** par catégories. Remplis *Activité*, *Spécialité* et *Lieu* ;
  l'app pioche un mot dans chacune et ajoute un numéro unique :
  `photographe-mariage-limoges-001.webp`. Les catégories vides sont ignorées.
- **Orientation EXIF** respectée ; **glisser-déposer** d'un dossier ou bouton
  **Choisir…**.

## Utilisation

1. Double-clique sur **`Lancer le convertisseur.command`**.
   - La première fois, macOS peut bloquer un fichier « inconnu » : clic droit →
     **Ouvrir** → **Ouvrir**. La première configuration prend quelques secondes.
2. Choisis le dossier des photos (bouton ou glisser-déposer).
3. Règle la boîte, la qualité, et — au choix — les mots-clés SEO.
4. Clique sur **Convertir**. Le dossier de sortie s'ouvre tout seul à la fin.
