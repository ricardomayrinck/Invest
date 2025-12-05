import sys
sys.path.insert(0, str("C:/Jr/Investimentos"))
from pathlib import Path
from importador_imagem import ImportadorImagem
import pytesseract
from PIL import Image

jfif_path = Path("C:/Jr/Investimentos/XP1.jfif")

importador = ImportadorImagem()
temp_jpg, _ = importador._converter_jiff_para_jpg(str(jfif_path))
imagem = Image.open(temp_jpg)
texto = pytesseract.image_to_string(imagem, lang='por+eng')

print("FULL OCR TEXT:")
print("="*80)
for idx, linha in enumerate(texto.split('\n')):
    print(f"{idx:2d}: {linha}")

import os
if os.path.exists(temp_jpg):
    os.remove(temp_jpg)
