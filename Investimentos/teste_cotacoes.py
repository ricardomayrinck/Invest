#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Teste de Cotações e Conversor
Verifica se as cotações estão funcionando corretamente
"""

from cotacoes import CotacaoService

def teste_cotacoes():
    """Testa o sistema de cotações"""
    print("=" * 60)
    print("TESTE DE COTAÇÕES E CONVERSOR")
    print("=" * 60)
    
    service = CotacaoService()
    
    # Teste 1: Obter cotações individuais
    print("\n1. COTAÇÕES INDIVIDUAIS:")
    try:
        usd_brl = service.obter_cotacao_usd_brl()
        print(f"   ✓ USD/BRL: {usd_brl:.4f}")
    except Exception as e:
        print(f"   ✗ Erro USD/BRL: {e}")
    
    try:
        eur_brl = service.obter_cotacao_eur_brl()
        print(f"   ✓ EUR/BRL: {eur_brl:.4f}")
    except Exception as e:
        print(f"   ✗ Erro EUR/BRL: {e}")
    
    # Teste 2: Método genérico obter_cotacao()
    print("\n2. MÉTODO GENÉRICO obter_cotacao():")
    pares = [
        ("USD", "BRL"),
        ("BRL", "USD"),
        ("EUR", "BRL"),
        ("BRL", "EUR"),
        ("USD", "EUR"),
        ("EUR", "USD"),
    ]
    
    for de, para in pares:
        try:
            taxa = service.obter_cotacao(de, para)
            print(f"   ✓ {de}/{para}: {taxa:.4f}")
        except Exception as e:
            print(f"   ✗ {de}/{para}: {e}")
    
    # Teste 3: Conversões
    print("\n3. CONVERSÕES:")
    conversoes = [
        (1000, "USD", "BRL"),
        (5000, "BRL", "USD"),
        (500, "EUR", "BRL"),
        (1000, "BRL", "EUR"),
    ]
    
    for valor, de, para in conversoes:
        try:
            resultado = service.converter_moeda(valor, de, para)
            print(f"   ✓ {valor} {de} = {resultado:.2f} {para}")
        except Exception as e:
            print(f"   ✗ {valor} {de} -> {para}: {e}")
    
    # Teste 4: Cache
    print("\n4. INFORMAÇÕES DE CACHE:")
    try:
        info = service.obter_info_cache()
        if info:
            for moeda, dados in info.items():
                print(f"   {moeda}:")
                print(f"      Valor: {dados['valor']:.4f}")
                print(f"      Data: {dados['data']}")
                print(f"      Válido: {'✓' if dados['valido'] else '✗'}")
        else:
            print("   Cache vazio")
    except Exception as e:
        print(f"   Erro: {e}")
    
    # Teste 5: Forçar atualização
    print("\n5. FORÇAR ATUALIZAÇÃO:")
    try:
        info_atualizado = service.forcar_atualizacao()
        print("   ✓ Cotações atualizadas com sucesso!")
        for moeda, dados in info_atualizado.items():
            print(f"      {moeda}: {dados['valor']:.4f} (atualizado: {dados['data']})")
    except Exception as e:
        print(f"   ✗ Erro ao atualizar: {e}")
    
    # Teste 6: Formatação
    print("\n6. FORMATAÇÃO BRASILEIRA:")
    valores = [1234.56, 5000, 100.1, 10000000.99]
    for valor in valores:
        formatado = service.formatar_numero(valor)
        formatado_valor = service.formatar_valor(valor, "BRL")
        print(f"   {valor} -> {formatado} (com símbolo: {formatado_valor})")
    
    print("\n" + "=" * 60)
    print("TESTE CONCLUÍDO COM SUCESSO!")
    print("=" * 60)

if __name__ == "__main__":
    teste_cotacoes()
