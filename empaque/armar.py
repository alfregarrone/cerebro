"""Arma el paquete de Cerebro para distribuir: un ZIP limpio con la skill, el agente, el panel y el orbe.

  python empaque/armar.py                    -> dist/cerebro-<versión>.zip (verificado y con las pruebas pasando)
  python empaque/armar.py --version 1.2.0
  python empaque/armar.py --sin-probar       no corre las pruebas adentro del paquete (más rápido)

Sale de lo que está commiteado (git archive HEAD), nunca de la carpeta de trabajo: así no se puede colar un
config.py con tu clave ni el estado de tu PC. Antes de cerrar el ZIP verifica que no haya secretos, que las
plantillas de configuración estén vacías, que los íconos sean los del producto (empaque/icono.*), que los
enlaces de la documentación existan y que la suite de pruebas pase desde el paquete mismo.

Solo usa la biblioteca estándar y git.
"""
import argparse
import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
EMPAQUE = RAIZ / "empaque"

INCLUIR = ("lambda", "skill-package", "pc", "docs", "tests", "pruebas", "README.md", "LICENSE", "SECURITY.md",
           "CONTRIBUTING.md", "pytest.ini", "pyproject.toml")
QUITAR = ("docs/social.png",)                 # la imagen para redes del repositorio: no es parte del producto
PROHIBIDOS = {"config.py", "config_pc.json", "estado.json", "memoria.json", "programados.json", "aprendido.json",
              "panel_escritorio.json", "gemini_key.txt", "latido.txt", "casa_dispositivos.json", "casa_apodos.json",
              "frases.json", ".env"}
SECRETOS = re.compile(
    r"AIza[0-9A-Za-z_-]{20,}|AQ\.[0-9A-Za-z_-]{30,}|cerebro-[0-9a-f]{20}:[0-9a-f]{48}|[0-9]{8,10}:AA[0-9A-Za-z_-]{33}"
    r"|calendar\.google\.com/calendar/ical/[^\"' ]+/private-[0-9a-f]{16,}|sk-ant-[0-9A-Za-z_-]{20,}")
MARCAS_AJENAS = re.compile(r"j\W?a\W?r\W?v\W?i\W?s", re.I)      # nombres de terceros que no van en el producto
TEXTO = {".py", ".md", ".json", ".txt", ".bat", ".ps1", ".html", ".toml", ".ini"}
ENLACE = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")


class Falla(Exception):
    pass


def git(*args, binario=False):
    r = subprocess.run(["git", "-C", str(RAIZ), *args], capture_output=True, check=True)
    return r.stdout if binario else r.stdout.decode().strip()


def extraer(destino):
    """Lo commiteado en HEAD, con los fines de línea que pide .gitattributes."""
    with tarfile.open(fileobj=io.BytesIO(git("archive", "--format=tar", "HEAD", *INCLUIR, binario=True))) as tar:
        try:
            tar.extractall(destino, filter="data")
        except TypeError:                         # Python < 3.12
            tar.extractall(destino)


def preparar(carpeta, version, commit):
    for ruta in QUITAR:
        (carpeta / ruta).unlink(missing_ok=True)
    # README: sin la imagen para redes ni la insignia del CI del repositorio
    readme = carpeta / "README.md"
    lineas = [x for x in readme.read_text(encoding="utf-8").splitlines(keepends=True)
              if "docs/social.png" not in x and not x.startswith("[![CI]")]
    readme.write_text("".join(lineas).lstrip("\n"), encoding="utf-8")
    # íconos del producto
    shutil.copy(EMPAQUE / "icono.ico", carpeta / "pc" / "panel.ico")
    shutil.copy(EMPAQUE / "icono.png", carpeta / "pc" / "panel.png")
    favicon = base64.b64encode((EMPAQUE / "icono-64.png").read_bytes()).decode()
    panel = carpeta / "pc" / "panel.html"
    html, cambios = re.subn(r'<link rel="icon"[^>]*>',
                            '<link rel="icon" type="image/png" href="data:image/png;base64,' + favicon + '">',
                            panel.read_text(encoding="utf-8"), count=1)
    if cambios != 1:
        raise Falla("no encontré el favicon de pc/panel.html para reemplazarlo")
    panel.write_text(html, encoding="utf-8")
    shutil.copy(EMPAQUE / "EMPEZA-ACA.md", carpeta / "EMPEZA-ACA.md")
    (carpeta / "VERSION.txt").write_text(f"Cerebro {version}\ncommit {commit}\narmado {date.today().isoformat()}\n",
                                         encoding="utf-8")
    for archivo in list(carpeta.rglob("*.bat")) + list(carpeta.rglob("*.ps1")):     # Windows los quiere con CRLF
        crudo = archivo.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        archivo.write_bytes(crudo)


def verificar(carpeta):
    problemas = []
    archivos = sorted(p for p in carpeta.rglob("*") if p.is_file())
    for p in archivos:
        rel = p.relative_to(carpeta).as_posix()
        if p.name in PROHIBIDOS or p.suffix in (".log", ".pem", ".pyc"):
            problemas.append(f"archivo que no puede ir en el paquete: {rel}")
        if MARCAS_AJENAS.search(rel):
            problemas.append(f"nombre de archivo con una marca ajena: {rel}")
        if p.suffix not in TEXTO:
            continue
        texto = p.read_text(encoding="utf-8", errors="replace")
        if SECRETOS.search(texto):
            problemas.append(f"parece haber una clave real en {rel}")
        if MARCAS_AJENAS.search(texto):
            problemas.append(f"texto con una marca ajena en {rel}")
        if p.suffix == ".md":
            for destino in ENLACE.findall(texto):
                if not re.match(r"[a-z]+:", destino) and not (p.parent / destino).exists():
                    problemas.append(f"enlace roto en {rel}: {destino}")
        if p.suffix in (".bat", ".ps1") and b"\n" in p.read_bytes().replace(b"\r\n", b""):
            problemas.append(f"fines de línea sin CRLF en {rel}")
    # plantillas de configuración vacías
    cfg = json.loads((carpeta / "pc" / "config.example.json").read_text(encoding="utf-8"))
    for clave in ("cerebro_link", "gemini_api_key", "telegram_token", "panel_token", "gmail_clave_app", "tplink_clave"):
        if cfg.get(clave):
            problemas.append(f"pc/config.example.json trae un valor en {clave}")
    plantilla = (carpeta / "lambda" / "config.example.py").read_text(encoding="utf-8")
    for clave in ("GEMINI_API_KEY", "CEREBRO_LINK"):
        if not re.search(rf'^{clave}\s*=\s*""\s*$', plantilla, re.M):
            problemas.append(f"lambda/config.example.py trae un valor en {clave}")
    # los íconos son los del producto, no los del repositorio
    for nombre, origen in (("panel.ico", "icono.ico"), ("panel.png", "icono.png")):
        if (carpeta / "pc" / nombre).read_bytes() != (EMPAQUE / origen).read_bytes():
            problemas.append(f"pc/{nombre} no es el ícono del producto")
    if (carpeta / "pc" / "panel.ico").read_bytes()[:4] != b"\x00\x00\x01\x00":
        problemas.append("pc/panel.ico no es un .ico válido")
    for obligatorio in ("EMPEZA-ACA.md", "LICENSE", "VERSION.txt", "lambda/lambda_function.py", "pc/cerebro_pc.py",
                        "pc/panel.py", "pc/panel.html", "pc/panel_escritorio.py", "pc/orbe.py", "pc/instalar.bat",
                        "skill-package/interactionModels/custom/es-US.json", "docs/INSTALACION.md"):
        if not (carpeta / obligatorio).is_file():
            problemas.append(f"falta {obligatorio}")
    return problemas, archivos


def probar(carpeta):
    """Compila y corre la suite desde el paquete mismo: lo que recibe el comprador tiene que andar."""
    entorno = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    for comando in ([sys.executable, "-m", "compileall", "-q", "lambda", "pc", "tests"],
                    [sys.executable, "-m", "pytest", "-q"]):
        r = subprocess.run(comando, cwd=carpeta, env=entorno, capture_output=True, text=True)
        if r.returncode != 0:
            raise Falla("falló `" + " ".join(comando[1:]) + "` adentro del paquete:\n" + (r.stdout + r.stderr)[-2500:])
        ultimo = (r.stdout.strip().splitlines() or [""])[-1]
    for basura in list(carpeta.rglob("__pycache__")) + list(carpeta.rglob(".pytest_cache")):
        shutil.rmtree(basura, ignore_errors=True)
    return ultimo


def main(argv=None):
    ap = argparse.ArgumentParser(description="Arma el ZIP de Cerebro para distribuir.")
    ap.add_argument("--version", default="1.0.0")
    ap.add_argument("--sin-probar", action="store_true", help="no correr las pruebas adentro del paquete")
    ap.add_argument("--salida", default=str(RAIZ / "dist"))
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z._-]*", a.version):
        print("Versión inválida.")
        return 2
    if git("status", "--porcelain"):
        print("Hay cambios sin commitear: el paquete sale de HEAD, así que commiteá primero (o descartalos).")
        return 2
    commit = git("rev-parse", "--short", "HEAD")
    nombre = f"cerebro-{a.version}"
    salida = Path(a.salida)
    salida.mkdir(parents=True, exist_ok=True)
    destino = salida / (nombre + ".zip")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp) / nombre
            carpeta.mkdir()
            extraer(carpeta)
            preparar(carpeta, a.version, commit)
            problemas, _ = verificar(carpeta)
            if problemas:
                raise Falla("el paquete no pasó la verificación:\n  - " + "\n  - ".join(problemas))
            pruebas = "sin correr" if a.sin_probar else probar(carpeta)
            problemas, archivos = verificar(carpeta)          # de nuevo: las pruebas no tienen que dejar nada
            if problemas:
                raise Falla("las pruebas dejaron archivos de más:\n  - " + "\n  - ".join(problemas))
            with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
                for p in archivos:
                    z.write(p, (Path(nombre) / p.relative_to(carpeta)).as_posix())
    except Falla as e:
        destino.unlink(missing_ok=True)
        print("NO SE ARMÓ:", e)
        return 1
    huella = hashlib.sha256(destino.read_bytes()).hexdigest()
    print(f"Listo: {destino}")
    print(f"  {len(archivos)} archivos, {destino.stat().st_size / 1024:.0f} KB, commit {commit}, pruebas: {pruebas}")
    print(f"  sha256 {huella}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
