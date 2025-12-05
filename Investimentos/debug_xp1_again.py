import sys
sys.path.insert(0, str("C:/Jr/Investimentos"))
from pathlib import Path
from importador_imagem import ImportadorImagem

jfif_path = Path("C:/Jr/Investimentos/XP1.jfif")

importador = ImportadorImagem()
temp_jpg, _ = importador._converter_jiff_para_jpg(str(jfif_path))

from PIL import Image
import pytesseract
import re

imagem = Image.open(temp_jpg)
texto = pytesseract.image_to_string(imagem, lang='por+eng')

linhas = texto.split('\n')

pattern_ticker = re.compile(r'^([A-Z]{2,6})$')
pattern_valor = re.compile(r'(?:USS|US\$|R\$)\s+([\d.,]+)', re.IGNORECASE)

print("TICKERS:")
for i, linha in enumerate(linhas):
    if pattern_ticker.match(linha.strip()):
        print(f"  Line {i}: {linha.strip()}")

print("\nVALOES (all found):")
for i, linha in enumerate(linhas):
    match = pattern_valor.search(linha)
    if match:
        valor_str = match.group(1)
        print(f"  Line {i}: {match.group(0)} -> {valor_str}")

import os
if os.path.exists(temp_jpg):
    os.remove(temp_jpg)
