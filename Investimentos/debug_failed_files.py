#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Debug OCR output for failed files"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from importador_imagem import ImportadorImagem

def debug_arquivo(caminho, max_linhas=100):
    """Show OCR output for debugging"""
    print(f"\n{'='*70}")
    print(f"DEBUG: {Path(caminho).name}")
    print('='*70)
    
    try:
        importador = ImportadorImagem()
        
        # Convert if JFIF
        if caminho.lower().endswith(('.jiff', '.jfif')):
            temp_jpg, _ = importador._converter_jiff_para_jpg(caminho)
        else:
            temp_jpg = caminho
        
        # Extract OCR
        imagem = importador.Image.open(temp_jpg)
        texto = importador.pytesseract.image_to_string(imagem, lang='por+eng')
        
        linhas = texto.split('\n')
        
        print(f"\nTotal de linhas: {len(linhas)}")
        print("\nPrimeiras 50 linhas com conteúdo:")
        print('-'*70)
        
        count = 0
        for idx, linha in enumerate(linhas):
            if linha.strip() and count < 50:
                print(f"Line {idx:2d}: {linha[:65]}")
                count += 1
        
        # Search for patterns
        import re
        pattern_ticker = re.compile(r'^([A-Z]{2,6})$')
        pattern_valor = re.compile(r'USS\s+([\d.,]+)', re.IGNORECASE)
        
        print("\n" + "-"*70)
        print("TICKERS ENCONTRADOS:")
        for idx, linha in enumerate(linhas):
            if pattern_ticker.match(linha.strip()):
                print(f"  Line {idx}: '{linha.strip()}'")
        
        print("\nVALORES USS ENCONTRADOS:")
        for idx, linha in enumerate(linhas):
            match = pattern_valor.search(linha)
            if match:
                print(f"  Line {idx}: '{linha.strip()}'")
        
        # Cleanup
        import os
        if temp_jpg != caminho and os.path.exists(temp_jpg):
            os.remove(temp_jpg)
    
    except Exception as e:
        print(f"ERRO: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    base_path = Path("C:/Jr/Investimentos")
    
    # Test files that failed
    failed_files = ["Nomade1.jfif", "XP3.jfif"]
    
    for fname in failed_files:
        fpath = base_path / fname
        if fpath.exists():
            debug_arquivo(str(fpath))
