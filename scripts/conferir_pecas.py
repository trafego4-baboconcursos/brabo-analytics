"""Confere nomes e dimensões de peças locais de pré-qualificação sem renomear arquivos."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import shutil
import subprocess

FORMATOS = {(1080, 1080): "Feed", (1080, 1350): "Feed",
            (1080, 1920): "Story", (1920, 1080): "YouTube"}
IMAGENS = {".png", ".jpg", ".jpeg", ".webp"}
VIDEOS = {".mp4", ".mov", ".m4v"}
NOME = re.compile(r"(AD[0-9]{3}) - PQ - (.+) - ([A-Z]+-[A-Z]{3}-\d{2}) \((Feed|Story|YouTube)\)")


def dimensoes(arquivo):
    if arquivo.suffix.lower() in IMAGENS:
        from PIL import Image
        with Image.open(arquivo) as img:
            largura, altura = img.size
            if img.getexif().get(274) in (5, 6, 7, 8):
                return altura, largura
            return largura, altura
    exe = shutil.which("ffprobe")
    if exe:
        proc = subprocess.run([exe, "-v", "error", "-protocol_whitelist", "file", "-select_streams", "v:0",
                               "-show_entries", "stream=width,height:stream_side_data=rotation",
                               "-of", "json", str(arquivo.resolve())], check=True, capture_output=True, timeout=20)
        info = json.loads(proc.stdout)["streams"][0]
        tamanho = info["width"], info["height"]
        if any(int(d.get("rotation", 0)) % 180 for d in info.get("side_data_list", [])):
            return tamanho[::-1]
        return tamanho
    try:
        import cv2
    except ImportError:
        raise RuntimeError("Instale ffprobe para medir os vídeos") from None
    captura = cv2.VideoCapture(str(arquivo.resolve()))
    try:
        if not captura.isOpened():
            raise ValueError("Vídeo ilegível")
        return int(captura.get(cv2.CAP_PROP_FRAME_WIDTH)), int(captura.get(cv2.CAP_PROP_FRAME_HEIGHT))
    finally:
        captura.release()


def conferir(pasta, codigo):
    if not pasta.is_dir() or not re.fullmatch(r"(PI|PES|PBB|PBC)-(JAN|FEV|MAR|ABR|MAI|JUN|JUL|AGO|SET|OUT|NOV|DEZ)-[0-9]{2}", codigo):
        raise ValueError("Confira pasta e código de lançamento")
    problemas = defaultdict(list)
    vistos = {}
    arquivos = [f for f in sorted(pasta.iterdir()) if f.is_file() and not f.is_symlink()
                and f.suffix.lower() in IMAGENS | VIDEOS]
    if not arquivos:
        raise ValueError("Nenhuma peça compatível no primeiro nível da pasta")
    for f in arquivos:
        partes = NOME.fullmatch(f.stem)
        if not partes or partes[2] != partes[2].strip():
            problemas[f.name].append("esperado ADxxx - PQ - descrição - lançamento (formato)")
        else:
            if partes[3] != codigo:
                problemas[f.name].append("lançamento divergente")
            if partes[3] == codigo:
                card = re.search(r"\bcard\s*0*(\d+)\b", partes[2], re.I)
                chave = partes[1], partes[4], card[1] if card else None
                if chave in vistos:
                    problemas[f.name].append("mesmo AD, formato e card de " + vistos[chave])
                else:
                    vistos[chave] = f.name
        try:
            medida = dimensoes(f)
        except (RuntimeError, ImportError):
            problemas[f.name].append("medida pendente, confira Pillow ou ffprobe")
            continue
        except (OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError):
            problemas[f.name].append("mídia ilegível ou medida indisponível")
            continue
        esperado = FORMATOS.get(medida)
        if not esperado:
            problemas[f.name].append(f"revisar dimensão {medida[0]}x{medida[1]}")
        elif not partes or partes[4] != esperado:
            problemas[f.name].append("formato esperado " + esperado)
    return len(arquivos), dict(problemas)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("lancamento")
    ap.add_argument("pasta", type=Path)
    args = ap.parse_args()
    try:
        total, problemas = conferir(args.pasta, args.lancamento.upper())
    except (OSError, ValueError) as exc:
        print("Conferência incompleta", exc)
        return 1
    print(total, "peças,", len(problemas), "com pendência")
    for arquivo, motivos in problemas.items():
        print(arquivo, " | ".join(motivos))
    return 2 if problemas else 0


if __name__ == "__main__":
    raise SystemExit(main())
