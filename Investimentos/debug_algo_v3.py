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
print("DEBUG: New Algorithm")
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
        print(f"TICKER: '{ticker}' at line {i}")

print()

# For each ticker, find its value
for idx_ticker, (linha_ticker, ticker) in enumerate(tickers_encontrados):
    print(f"\n{ticker} (line {linha_ticker}):")
    
    # Determine search range
    if idx_ticker + 1 < len(tickers_encontrados):
        linha_proximo_ticker = tickers_encontrados[idx_ticker + 1][0]
        busca_ate = linha_proximo_ticker - 1
        print(f"  Search range: {linha_ticker + 1} to {busca_ate} (before next ticker at {linha_proximo_ticker})")
    else:
        busca_ate = len(linhas)
        print(f"  Search range: {linha_ticker + 1} to {busca_ate} (no next ticker)")
    
    # Find FIRST value >= 1.0
    valor_encontrado = None
    for i in range(linha_ticker + 1, min(busca_ate + 1, len(linhas))):
        linha_check = linhas[i].strip()
        match_valor = pattern_valor.search(linha_check)
        if match_valor:
            valor_str = match_valor.group(1)
            try:
                valor_float = float(valor_str.replace('.', '').replace(',', '.'))
                print(f"  Line {i}: Found '{valor_str}' = {valor_float}", end="")
                if valor_float >= 1.0:
                    valor_encontrado = valor_float
                    print(f" ✓ SELECTED (>= 1.0)")
                    break
                else:
                    print(f" ✗ SKIPPED (< 1.0)")
            except Exception as e:
                print(f"  Line {i}: Error parsing: {e}")
    
    if valor_encontrado:
        print(f"  RESULT: {ticker} = {valor_encontrado}")
    else:
        print(f"  RESULT: NO VALUE FOUND")

# Clean up
import os
if os.path.exists(temp_jpg):
    os.remove(temp_jpg)
