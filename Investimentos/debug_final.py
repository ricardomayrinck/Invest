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

print("="*80)
print("DEBUG: Algorithm with >= 1.0 filter")
print("="*80)

pattern_ticker = re.compile(r'^([A-Z]{2,6})$')
pattern_valor = re.compile(r'USS\s+([\d.,]+)', re.IGNORECASE)

# Find all tickers
tickers_encontrados = []
for i, linha in enumerate(linhas):
    match_ticker = pattern_ticker.match(linha.strip())
    if match_ticker:
        ticker = match_ticker.group(1)
        tickers_encontrados.append((i, ticker))
        print(f"✓ TICKER: '{ticker}' at line {i}")

print()

# Find all values >= 1.0
valores_encontrados = []
for i, linha in enumerate(linhas):
    match_valor = pattern_valor.search(linha)
    if match_valor:
        valor_str = match_valor.group(1)
        try:
            valor_float = float(valor_str.replace('.', '').replace(',', '.'))
            if valor_float >= 1.0:
                valores_encontrados.append((i, valor_float))
                print(f"✓ VALUE: USS {valor_float:.2f} at line {i}")
        except:
            pass

print()

# Associate
valores_usados = set()

for linha_ticker, ticker in tickers_encontrados:
    print(f"\n{ticker} (line {linha_ticker}):")
    valor_mais_proximo = None
    distancia_minima = float('inf')
    idx_valor_escolhido = None
    
    for idx, (linha_valor, valor) in enumerate(valores_encontrados):
        if linha_valor > linha_ticker and idx not in valores_usados:
            distancia = linha_valor - linha_ticker
            print(f"  - USS {valor:.2f} at line {linha_valor}: distance = {distancia}", end="")
            
            if distancia < distancia_minima:
                distancia_minima = distancia
                valor_mais_proximo = valor
                idx_valor_escolhido = idx
                print(f"  ← NEW BEST")
            else:
                print()
    
    if valor_mais_proximo is not None:
        valores_usados.add(idx_valor_escolhido)
        print(f"  ✓ SELECTED: USS {valor_mais_proximo:.2f}")
    else:
        print(f"  ✗ NO VALUE")

# Clean up
import os
if os.path.exists(temp_jpg):
    os.remove(temp_jpg)
