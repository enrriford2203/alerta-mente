"""Lanzador de escritorio de ALERTA-MENTE usando Python y pywebview.

Uso:
    python -m pip install -r requirements-desktop.txt
    python alerta_mente.py

Guarda este archivo en la misma carpeta que index.html.
"""
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent
INDEX_FILE = BASE_DIR / "index.html"

REQUIRED_FILES = [
    INDEX_FILE,
    BASE_DIR / "app.js",
    BASE_DIR / "styles.css",
    BASE_DIR / "assets" / "config.js",
]


def show_error(title: str, message: str) -> None:
    print(f"{title}: {message}", file=sys.stderr)
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(title, message)
        root.destroy()
    except Exception:
        pass


def main() -> int:
    missing = [str(path.relative_to(BASE_DIR)) for path in REQUIRED_FILES if not path.is_file()]
    if missing:
        show_error(
            "No se encontraron los archivos de ALERTA-MENTE",
            "Coloca alerta_mente.py en la carpeta principal del proyecto. "
            "Faltan estos archivos:\n\n" + "\n".join(missing),
        )
        return 1

    try:
        import webview
    except ImportError:
        show_error(
            "Falta instalar pywebview",
            "Abre CMD o la terminal y ejecuta:\n\n"
            "python -m pip install -r requirements-desktop.txt\n\n"
            "Después vuelve a ejecutar alerta_mente.py.",
        )
        return 1

    try:
        webview.create_window(
            "ALERTA-MENTE",
            INDEX_FILE.as_uri(),
            width=1180,
            height=820,
            min_size=(820, 620),
            text_select=True,
        )
        webview.start()
        return 0
    except Exception as exc:
        show_error(
            "No se pudo iniciar ALERTA-MENTE",
            "Ocurrió un problema al abrir la ventana integrada. "
            "En Windows puede ser necesario instalar Microsoft Edge WebView2 Runtime.\n\n"
            f"Detalle: {exc}",
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
