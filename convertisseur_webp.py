#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Batch WebP converter — for the web.  /  Convertisseur WebP par lots.

- Converts a folder of photos (JPEG, PNG, TIFF…) to WebP.
- Adaptive resolution: you give a "box" (e.g. 1200 x 800). The app detects each
  photo's orientation and orients the box automatically (landscape -> 1200x800,
  portrait -> 800x1200), always keeping the original aspect ratio.
- Optional SEO naming: one random keyword picked from each category
  (Activity + Specialty + Location), combined with a unique number.

Bilingual interface (FR/EN toggle). Tkinter GUI, only dependency is Pillow.
Folder drag-and-drop is enabled if tkinterdnd2 is installed (optional).
"""

from __future__ import annotations

import os
import re
import sys
import random
import threading
import unicodedata
from pathlib import Path

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    from PIL import Image, ImageOps
except ImportError:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "Pillow missing / Pillow manquant",
        "The Pillow library is not installed.\n"
        "La bibliothèque Pillow n'est pas installée.\n\n"
        "Relaunch with « Launch the converter.command » / "
        "« Lancer le convertisseur.command », which installs it automatically.",
    )
    sys.exit(1)

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    DND_AVAILABLE = True
except Exception:
    DND_AVAILABLE = False


INPUT_EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp", ".heic"}


# --- Traductions / Translations -----------------------------------------
STR = {
    "title":        {"fr": "Convertisseur WebP — par lots", "en": "Batch WebP Converter"},
    "folder_head":  {"fr": "Dossier des photos",            "en": "Photos folder"},
    "drop_dnd":     {"fr": "Glisse un dossier ici",         "en": "Drag a folder here"},
    "drop_none":    {"fr": "Aucun dossier sélectionné",     "en": "No folder selected"},
    "choose":       {"fr": "Choisir…",                      "en": "Choose…"},
    "subfolder":    {"fr": "Sous-dossier de sortie",        "en": "Output subfolder"},
    "res_head":     {"fr": "Résolution (boîte adaptative)", "en": "Resolution (adaptive box)"},
    "res_hint":     {"fr": "  px   (l'orientation s'adapte automatiquement)",
                     "en": "  px   (orientation adapts automatically)"},
    "no_upscale":   {"fr": "Ne pas agrandir les photos plus petites",
                     "en": "Don't upscale smaller photos"},
    "quality":      {"fr": "Qualité WebP",                  "en": "WebP quality"},
    "seo_check":    {"fr": "Renommer pour le SEO (un mot-clé par catégorie)",
                     "en": "Rename for SEO (one keyword per category)"},
    "cat_activity": {"fr": "Activité",   "en": "Activity"},
    "cat_specialty":{"fr": "Spécialité", "en": "Specialty"},
    "cat_location": {"fr": "Lieu",       "en": "Location"},
    "seo_hint":     {"fr": "Mots séparés par des virgules. L'app pioche un mot dans chaque\n"
                           "catégorie remplie.  ex : photographe-mariage-limoges-001.webp",
                     "en": "Comma-separated words. The app picks one word from each filled\n"
                           "category.  e.g. photographer-wedding-limoges-001.webp"},
    "convert":      {"fr": "Convertir",  "en": "Convert"},
    "ready":        {"fr": "Prêt.",      "en": "Ready."},
    "done_status":  {"fr": "Terminé : {n} photo(s) converties.",
                     "en": "Done: {n} photo(s) converted."},
    # Boîtes de dialogue
    "no_folder_t":  {"fr": "Dossier manquant",     "en": "Missing folder"},
    "no_folder_m":  {"fr": "Choisis d'abord un dossier de photos.",
                     "en": "Choose a photos folder first."},
    "bad_res_t":    {"fr": "Résolution invalide",  "en": "Invalid resolution"},
    "bad_res_m":    {"fr": "Indique deux nombres, ex. 1200 et 800.",
                     "en": "Enter two numbers, e.g. 1200 and 800."},
    "no_kw_t":      {"fr": "Mots-clés manquants",  "en": "Missing keywords"},
    "no_kw_m":      {"fr": "Remplis au moins une catégorie (Activité, Spécialité ou Lieu).",
                     "en": "Fill at least one category (Activity, Specialty or Location)."},
    "no_photo_t":   {"fr": "Aucune photo",         "en": "No photos"},
    "no_photo_m":   {"fr": "Aucune image reconnue dans ce dossier.",
                     "en": "No supported image found in this folder."},
    "bad_drop_t":   {"fr": "Dossier invalide",     "en": "Invalid folder"},
    "bad_drop_m":   {"fr": "Dépose un dossier, pas un fichier isolé.",
                     "en": "Drop a folder, not a single file."},
    "done_t":       {"fr": "Conversion terminée",  "en": "Conversion complete"},
    "done_m":       {"fr": "{n} photo(s) converties dans :\n{path}",
                     "en": "{n} photo(s) converted to:\n{path}"},
    "errors_m":     {"fr": "\n\n⚠️ {n} erreur(s) :\n", "en": "\n\n⚠️ {n} error(s):\n"},
    "errors_more":  {"fr": "\n… et {n} autre(s).",     "en": "\n… and {n} more."},
}


# --- Utilitaires SEO -----------------------------------------------------
def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def parse_keywords(raw: str) -> list[str]:
    parts = re.split(r"[,;\n]+", raw)
    seen: list[str] = []
    for p in parts:
        s = slugify(p)
        if s and s not in seen:
            seen.append(s)
    return seen


def seo_name(categories: list[list[str]]) -> str:
    """Picks one random keyword from each non-empty category and joins them."""
    chosen = [random.choice(cat) for cat in categories if cat]
    return "-".join(chosen)


# --- Conversion ----------------------------------------------------------
def convert_one(src: Path, dst_dir: Path, box_long: int, box_short: int,
                quality: int, no_upscale: bool, name_base, counter: int) -> Path:
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            bg.paste(im, mask=im.split()[-1])
            im = bg.convert("RGB")
        else:
            im = im.convert("RGB")

        w, h = im.size
        long_side, short_side = max(w, h), min(w, h)
        scale = min(box_long / long_side, box_short / short_side)
        if no_upscale:
            scale = min(scale, 1.0)
        new_w = max(1, round(w * scale))
        new_h = max(1, round(h * scale))
        if (new_w, new_h) != (w, h):
            im = im.resize((new_w, new_h), Image.LANCZOS)

    stem = f"{name_base}-{counter:03d}" if name_base else src.stem
    dst = dst_dir / f"{stem}.webp"
    n = 1
    while dst.exists():
        dst = dst_dir / f"{stem}-{n}.webp"
        n += 1
    im.save(dst, "WEBP", quality=quality, method=6)
    return dst


# --- Interface -----------------------------------------------------------
class App:
    def __init__(self, root):
        self.root = root
        self.lang = tk.StringVar(value="fr")
        self.folder = tk.StringVar()
        self._has_folder = False
        self.subfolder = tk.StringVar(value="web")
        self.box_a = tk.StringVar(value="1200")
        self.box_b = tk.StringVar(value="800")
        self.quality = tk.IntVar(value=82)
        self.no_upscale = tk.BooleanVar(value=True)
        self.seo_on = tk.BooleanVar(value=False)
        self.kw_activite = tk.StringVar(value="photographe, photographie, shooting")
        self.kw_specialite = tk.StringVar(value="mariage, portrait, grossesse, famille")
        self.kw_lieu = tk.StringVar(value="Limoges, Haute-Vienne, Limousin")
        self._build()
        self.retranslate()

    def t(self, key: str) -> str:
        return STR[key][self.lang.get()]

    def _build(self):
        pad = {"padx": 12, "pady": 6}
        frm = ttk.Frame(self.root, padding=16)
        frm.grid(sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        frm.columnconfigure(1, weight=1)

        # --- Barre du haut : titre section + sélecteur de langue
        top = ttk.Frame(frm)
        top.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 4))
        top.columnconfigure(0, weight=1)
        self.lbl_folder_head = ttk.Label(top, font=("", 13, "bold"))
        self.lbl_folder_head.grid(row=0, column=0, sticky="w")
        langbox = ttk.Frame(top)
        langbox.grid(row=0, column=1, sticky="e")
        ttk.Radiobutton(langbox, text="FR", value="fr", variable=self.lang,
                        command=self.retranslate).pack(side="left")
        ttk.Radiobutton(langbox, text="EN", value="en", variable=self.lang,
                        command=self.retranslate).pack(side="left")

        row = 1
        self.drop = tk.Label(frm, relief="groove", height=2, anchor="center",
                             bg="#f0f0f0", fg="#555")
        self.drop.grid(row=row, column=0, columnspan=2, sticky="ew", **pad)
        self.btn_choose = ttk.Button(frm, command=self.pick_folder)
        self.btn_choose.grid(row=row, column=2, sticky="ew", **pad)
        if DND_AVAILABLE:
            try:
                self.drop.drop_target_register(DND_FILES)
                self.drop.dnd_bind("<<Drop>>", self.on_drop)
            except tk.TclError:
                pass
        row += 1

        self.lbl_subfolder = ttk.Label(frm)
        self.lbl_subfolder.grid(row=row, column=0, sticky="w", **pad)
        ttk.Entry(frm, textvariable=self.subfolder, width=16).grid(
            row=row, column=1, sticky="w", **pad)
        row += 1

        ttk.Separator(frm).grid(row=row, column=0, columnspan=3, sticky="ew", pady=8)
        row += 1
        self.lbl_res_head = ttk.Label(frm, font=("", 13, "bold"))
        self.lbl_res_head.grid(row=row, column=0, columnspan=3, sticky="w")
        row += 1
        box = ttk.Frame(frm)
        box.grid(row=row, column=0, columnspan=3, sticky="w", **pad)
        ttk.Entry(box, textvariable=self.box_a, width=7).pack(side="left")
        ttk.Label(box, text=" × ").pack(side="left")
        ttk.Entry(box, textvariable=self.box_b, width=7).pack(side="left")
        self.lbl_res_hint = ttk.Label(box)
        self.lbl_res_hint.pack(side="left")
        row += 1
        self.chk_noupscale = ttk.Checkbutton(frm, variable=self.no_upscale)
        self.chk_noupscale.grid(row=row, column=0, columnspan=3, sticky="w", **pad)
        row += 1

        qf = ttk.Frame(frm)
        qf.grid(row=row, column=0, columnspan=3, sticky="ew", **pad)
        self.lbl_quality = ttk.Label(qf)
        self.lbl_quality.pack(side="left")
        self.qlabel = ttk.Label(qf, text="82", width=4)
        ttk.Scale(qf, from_=40, to=100, variable=self.quality, orient="horizontal",
                  command=self._on_quality).pack(side="left", fill="x", expand=True, padx=8)
        self.qlabel.pack(side="left")
        row += 1

        ttk.Separator(frm).grid(row=row, column=0, columnspan=3, sticky="ew", pady=8)
        row += 1
        self.chk_seo = ttk.Checkbutton(frm, variable=self.seo_on, command=self._toggle_seo)
        self.chk_seo.grid(row=row, column=0, columnspan=3, sticky="w")
        row += 1
        self.seo_frame = ttk.Frame(frm)
        self.seo_frame.grid(row=row, column=0, columnspan=3, sticky="ew", **pad)
        self.seo_frame.columnconfigure(1, weight=1)
        self.cat_labels = []
        cat_vars = [self.kw_activite, self.kw_specialite, self.kw_lieu]
        for i, var in enumerate(cat_vars):
            lbl = ttk.Label(self.seo_frame, width=11)
            lbl.grid(row=i, column=0, sticky="w", pady=2)
            self.cat_labels.append(lbl)
            ttk.Entry(self.seo_frame, textvariable=var).grid(
                row=i, column=1, sticky="ew", pady=2)
        self.lbl_seo_hint = ttk.Label(self.seo_frame, foreground="#888", justify="left")
        self.lbl_seo_hint.grid(row=len(cat_vars), column=0, columnspan=2,
                               sticky="w", pady=(6, 0))
        row += 1
        self._toggle_seo()

        ttk.Separator(frm).grid(row=row, column=0, columnspan=3, sticky="ew", pady=8)
        row += 1
        self.progress = ttk.Progressbar(frm, mode="determinate")
        self.progress.grid(row=row, column=0, columnspan=3, sticky="ew", **pad)
        row += 1
        self.status = ttk.Label(frm, foreground="#555")
        self.status.grid(row=row, column=0, columnspan=2, sticky="w", **pad)
        self.go_btn = ttk.Button(frm, command=self.start)
        self.go_btn.grid(row=row, column=2, sticky="ew", **pad)

    # --- Traduction dynamique
    def retranslate(self):
        self.root.title(self.t("title"))
        self.lbl_folder_head.config(text=self.t("folder_head"))
        if not self._has_folder:
            self.drop.config(text=self.t("drop_dnd") if DND_AVAILABLE else self.t("drop_none"))
        self.btn_choose.config(text=self.t("choose"))
        self.lbl_subfolder.config(text=self.t("subfolder"))
        self.lbl_res_head.config(text=self.t("res_head"))
        self.lbl_res_hint.config(text=self.t("res_hint"))
        self.chk_noupscale.config(text=self.t("no_upscale"))
        self.lbl_quality.config(text=self.t("quality"))
        self.chk_seo.config(text=self.t("seo_check"))
        for lbl, key in zip(self.cat_labels,
                            ("cat_activity", "cat_specialty", "cat_location")):
            lbl.config(text=self.t(key))
        self.lbl_seo_hint.config(text=self.t("seo_hint"))
        self.go_btn.config(text=self.t("convert"))
        self.status.config(text=self.t("ready"))

    # --- Callbacks
    def _on_quality(self, _=None):
        self.qlabel.config(text=str(self.quality.get()))

    def _toggle_seo(self):
        state = "normal" if self.seo_on.get() else "disabled"
        for child in self.seo_frame.winfo_children():
            try:
                child.configure(state=state)
            except tk.TclError:
                pass

    def pick_folder(self):
        d = filedialog.askdirectory(title=self.t("folder_head"))
        if d:
            self.set_folder(d)

    def on_drop(self, event):
        path = event.data.strip()
        if path.startswith("{") and path.endswith("}"):
            path = path[1:-1]
        path = path.split("} {")[0].strip("{}")
        if os.path.isfile(path):
            path = os.path.dirname(path)
        if os.path.isdir(path):
            self.set_folder(path)
        else:
            messagebox.showwarning(self.t("bad_drop_t"), self.t("bad_drop_m"))

    def set_folder(self, d):
        self.folder.set(d)
        self._has_folder = True
        self.drop.config(text=d, fg="#000")

    # --- Traitement
    def start(self):
        folder = self.folder.get()
        if not folder or not os.path.isdir(folder):
            messagebox.showwarning(self.t("no_folder_t"), self.t("no_folder_m"))
            return
        try:
            a, b = int(self.box_a.get()), int(self.box_b.get())
            if a <= 0 or b <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning(self.t("bad_res_t"), self.t("bad_res_m"))
            return
        box_long, box_short = max(a, b), min(a, b)

        categories: list[list[str]] = []
        if self.seo_on.get():
            categories = [
                c for c in (
                    parse_keywords(self.kw_activite.get()),
                    parse_keywords(self.kw_specialite.get()),
                    parse_keywords(self.kw_lieu.get()),
                ) if c
            ]
            if not categories:
                messagebox.showwarning(self.t("no_kw_t"), self.t("no_kw_m"))
                return

        src_dir = Path(folder)
        files = sorted(
            p for p in src_dir.iterdir()
            if p.is_file() and p.suffix.lower() in INPUT_EXTS
        )
        if not files:
            messagebox.showinfo(self.t("no_photo_t"), self.t("no_photo_m"))
            return

        self.go_btn.config(state="disabled")
        self.progress.config(maximum=len(files), value=0)
        params = dict(
            files=files, dst_dir=src_dir / (self.subfolder.get().strip() or "web"),
            box_long=box_long, box_short=box_short, quality=self.quality.get(),
            no_upscale=self.no_upscale.get(), categories=categories,
        )
        threading.Thread(target=self._run, kwargs=params, daemon=True).start()

    def _run(self, files, dst_dir, box_long, box_short, quality, no_upscale, categories):
        dst_dir = Path(dst_dir)
        dst_dir.mkdir(parents=True, exist_ok=True)
        ok, errors = 0, []
        for i, src in enumerate(files, 1):
            try:
                name_base = seo_name(categories) if categories else None
                convert_one(src, dst_dir, box_long, box_short, quality,
                            no_upscale, name_base, i)
                ok += 1
            except Exception as e:  # noqa: BLE001
                errors.append(f"{src.name} : {e}")
            self.root.after(0, self._tick, i, len(files), src.name)
        self.root.after(0, self._done, ok, errors, dst_dir)

    def _tick(self, i, total, name):
        self.progress.config(value=i)
        self.status.config(text=f"{i}/{total} — {name}")

    def _done(self, ok, errors, dst_dir):
        self.go_btn.config(state="normal")
        self.status.config(text=self.t("done_status").format(n=ok))
        msg = self.t("done_m").format(n=ok, path=dst_dir)
        if errors:
            msg += self.t("errors_m").format(n=len(errors)) + "\n".join(errors[:8])
            if len(errors) > 8:
                msg += self.t("errors_more").format(n=len(errors) - 8)
        messagebox.showinfo(self.t("done_t"), msg)
        try:
            os.system(f'open "{dst_dir}"')
        except Exception:
            pass


def main():
    root = TkinterDnD.Tk() if DND_AVAILABLE else tk.Tk()
    root.minsize(560, 660)
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
