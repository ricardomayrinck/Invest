import sys
sys.path.insert(0, str("C:/Jr/Investimentos"))
from pathlib import Path
import re
from importador_imagem import ImportadorImagem
from PIL import Image
import pytesseract

jfif_path = Path("C:/Jr/Investimentos/Nomade1.jfif")

importador = ImportadorImagem()
temp_jpg, _ = importador._converter_jiff_para_jpg(str(jfif_path))

imagem = Image.open(temp_jpg)
texto = pytesseract.image_to_string(imagem, lang='por+eng')

linhas = texto.split('\n')

pattern_ticker = re.compile(r'^([A-Z]{2,6})$')

print("OCR OUTPUT (Nomade1):")
for i, linha in enumerate(linhas):
    print(f"{i:2d}: {linha}")

print("\n\nTICKERS FOUND:")
for i, linha in enumerate(linhas):
    match = pattern_ticker.match(linha.strip())
    if match:
        print(f"  Line {i}: '{match.group(1)}' from '{linha}'")

import os
if os.path.exists(temp_jpg):
    os.remove(temp_jpg)
