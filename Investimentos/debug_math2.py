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
print("DEBUG: Mathematical Validation")
print("="*80)

pattern_ticker = re.compile(r'^([A-Z]{2,6})$')
pattern_valor = re.compile(r'(?:USS|US\$|R\$)\s+([\d.,]+)', re.IGNORECASE)

# Find all tickers
tickers_encontrados = []
for i, linha in enumerate(linhas):
    match_ticker = pattern_ticker.match(linha.strip())
    if match_ticker:
        ticker = match_ticker.group(1)
        tickers_encontrados.append((i, ticker))
        print(f"OK TICKER: '{ticker}' at line {i}")

print()

# Find all values (no filter)
valores_encontrados = []
for i, linha in enumerate(linhas):
    match_valor = pattern_valor.search(linha)
    if match_valor:
        valor_str = match_valor.group(1)
        try:
            if ',' in valor_str and '.' in valor_str:
                valor_normalizado = valor_str.replace('.', '').replace(',', '.')
            else:
                valor_normalizado = valor_str.replace(',', '.')
            
            valor_float = float(valor_normalizado)
            if 0.001 <= valor_float <= 100000:
                valores_encontrados.append((i, valor_float, valor_str))
                print(f"OK VALUE: {valor_float:8.2f} at line {i} (original: {valor_str})")
        except:
            pass

print("\n" + "="*80)
print("ASSOCIATIONS WITH MATH VALIDATION:")
print("="*80)

valores_usados = set()

for linha_ticker, ticker in tickers_encontrados:
    print(f"\n{ticker} (line {linha_ticker}):")
    
    # Collect candidates
    candidatos = []
    for idx, (linha_valor, valor, valor_str) in enumerate(valores_encontrados):
        if linha_valor > linha_ticker and idx not in valores_usados:
            distancia = linha_valor - linha_ticker
            candidatos.append((distancia, idx, linha_valor, valor, valor_str))
    
    candidatos.sort(key=lambda x: x[0])
    
    print(f"  Candidates (sorted by distance):")
    for i, (dist, idx, linha, valor, valor_str) in enumerate(candidatos[:5]):
        print(f"    {i+1}. {valor:8.2f} at line {linha}, distance={dist}")
    
    if len(candidatos) < 3:
        print(f"  Not enough candidates for math validation (need >= 3)")
        if candidatos:
            dist, idx, linha, valor, valor_str = candidatos[0]
            print(f"  Using closest: {valor:.2f}")
            valores_usados.add(idx)
        continue
    
    # Try math validation
    valor_escolhido = None
    idx_valor_escolhido = None
    
    print(f"\n  Testing mathematical relationships (V1 x V2 ~= V3):")
    for i, (dist1, idx1, linha1, valor1, str1) in enumerate(candidatos[:5]):
        for j, (dist2, idx2, linha2, valor2, str2) in enumerate(candidatos[i+1:5], start=i+1):
            for k, (dist3, idx3, linha3, valor3, str3) in enumerate(candidatos[j+1:6], start=j+1):
                if valor3 > 0:
                    produto = valor1 * valor2
                    erro = abs(produto - valor3) / valor3
                    print(f"    {valor1:.2f} x {valor2:.2f} = {produto:.2f} vs {valor3:.2f} (error={erro:.1%})", end="")
                    
                    if erro < 0.05:
                        print(f" OK MATCH!")
                        valor_escolhido = valor1
                        idx_valor_escolhido = idx1
                        break
                    else:
                        print()
                
                if valor_escolhido:
                    break
            if valor_escolhido:
                break
        if valor_escolhido:
            break
    
    if not valor_escolhido:
        print(f"  No math validation found, using closest in range 0.5-500:")
        for distancia, idx, linha, valor, valor_str in candidatos:
            if 0.5 <= valor <= 500:
                valor_escolhido = valor
                idx_valor_escolhido = idx
                print(f"    Selected: {valor:.2f}")
                break
        
        if not valor_escolhido:
            distancia, idx_valor_escolhido, linha, valor_escolhido, valor_str = candidatos[0]
            print(f"    Selected (fallback): {valor_escolhido:.2f}")
    
    if valor_escolhido and idx_valor_escolhido is not None:
        valores_usados.add(idx_valor_escolhido)
        print(f"  FINAL: {ticker} = {valor_escolhido:.2f}")

# Clean up
import os
if os.path.exists(temp_jpg):
    os.remove(temp_jpg)
