import sys
sys.path.insert(0, str("C:/Jr/Investimentos"))
from pathlib import Path
from importador_imagem import ImportadorImagem
import pytesseract
from PIL import Image

for filename in ["Nomade1.jfif", "XP3.jfif"]:
    print(f"\n{'='*80}")
    print(f"OCR OUTPUT: {filename}")
    print('='*80)
    
    jfif_path = Path(f"C:/Jr/Investimentos/{filename}")
    
    importador = ImportadorImagem()
    temp_jpg, _ = importador._converter_jiff_para_jpg(str(jfif_path))
    imagem = Image.open(temp_jpg)
    texto = pytesseract.image_to_string(imagem, lang='por+eng')

    for idx, linha in enumerate(texto.split('\n')[:60]):
        if linha.strip():
            print(f"{idx:2d}: {linha}")
    
    import os
    if os.path.exists(temp_jpg):
        os.remove(temp_jpg)
