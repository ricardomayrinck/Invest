import re
from pathlib import Path

# Simular o processo
jfif_path = Path("C:/Jr/Investimentos/XP1.jfif")

# Importar e converter
import sys
sys.path.insert(0, str(Path("C:/Jr/Investimentos")))
from importador_imagem import ImportadorImagem

importador = ImportadorImagem()

# Get pytesseract for direct access
pytesseract = importador.pytesseract
pil_image = importador.Image

# Convert JIFF
temp_jpg, _ = importador._converter_jiff_para_jpg(str(jfif_path))

# Extract OCR text
imagem = pil_image.open(temp_jpg)
texto = pytesseract.image_to_string(imagem, lang='por+eng')

linhas = texto.split('\n')

print("="*60)
print("OCR EXTRACTED TEXT WITH LINE NUMBERS:")
print("="*60)
for idx, linha in enumerate(linhas):
    if linha.strip():
        print(f"Line {idx:2d}: {repr(linha[:70])}")

print("\n" + "="*60)
print("DEBUG: Ticker and Value Search (Current Algorithm)")
print("="*60)

pattern_ticker = re.compile(r'^([A-Z]{2,6})$')
pattern_valor = re.compile(r'USS\s+([\d.,]+)', re.IGNORECASE)

i = 0
while i < len(linhas):
    linha_strip = linhas[i].strip()
    
    match_ticker = pattern_ticker.match(linha_strip)
    if match_ticker:
        ticker = match_ticker.group(1)
        print(f"\n✓ TICKER FOUND: '{ticker}' at line {i}")
        
        # Search window
        search_start = i + 1
        search_end = min(i + 40, len(linhas))
        print(f"  Searching from line {search_start} to {search_end}...")
        
        valor_encontrado = None
        for j in range(search_start, search_end):
            linha_seguinte = linhas[j].strip()
            
            # Check for next ticker
            if pattern_ticker.match(linha_seguinte) and j > i + 1:
                print(f"  Line {j}: STOP - Found next ticker '{linha_seguinte}'")
                break
            
            # Check for value
            match_valor = pattern_valor.search(linha_seguinte)
            if match_valor:
                valor_str = match_valor.group(1)
                try:
                    valor_float = float(valor_str.replace('.', '').replace(',', '.'))
                    if valor_float > 0:
                        valor_encontrado = valor_float
                        print(f"  Line {j}: ✓ FOUND VALUE = {valor_float}")
                        break
                except:
                    pass
        
        if not valor_encontrado:
            print(f"  ✗ NO VALUE FOUND")
    
    i += 1

# Clean up
import os
if os.path.exists(temp_jpg):
    os.remove(temp_jpg)
