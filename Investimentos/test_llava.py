#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Test LLaVA vision-based extraction"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from importador_visao_ia import ImportadorVisaoIA

def testar_arquivo(caminho):
    """Test importing a single image file with LLaVA"""
    print(f"\n{'='*70}")
    print(f"Testando com Visão IA: {Path(caminho).name}")
    print('='*70)
    
    try:
        importador = ImportadorVisaoIA()
        
        print("Iniciando análise com LLaVA...")
        resultado = importador.importar_carteira(caminho)
        
        total = sum(len(v) for v in resultado.values())
        print(f"✅ OK - {total} ativo(s) encontrado(s)")
        
        for corretora, investimentos in resultado.items():
            print(f"\n   {corretora}:")
            for inv in investimentos:
                print(f"      - {inv['ativo']}: {inv['valor_investido']:.2f} {inv['moeda']}")
        
        return True
    except Exception as e:
        print(f"❌ ERRO: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    base_path = Path("C:/Jr/Investimentos")
    
    # Testar arquivos de interesse
    arquivos = [
        "XP1.jfif",      # XP com 2 ativos (LLY, LMT)
        "XP2.jfif",      # XP com 1 ativo (ADR)
        "Nomade1.jfif",  # Nomade com SCHD
        "XP3.jfif",      # XP com LFT e ITUB3
    ]
    
    resultados = {}
    for arquivo in arquivos:
        caminho_completo = base_path / arquivo
        if caminho_completo.exists():
            resultados[arquivo] = testar_arquivo(str(caminho_completo))
        else:
            print(f"Arquivo não encontrado: {arquivo}")
            resultados[arquivo] = False
    
    print(f"\n{'='*70}")
    print("RESUMO DOS TESTES COM VISÃO IA")
    print('='*70)
    
    sucesso = sum(1 for v in resultados.values() if v)
    total = len(resultados)
    
    for arquivo, ok in resultados.items():
        status = "✅" if ok else "❌"
        print(f"{status} {arquivo}")
    
    print(f"\n{sucesso}/{total} arquivos processados com sucesso")
