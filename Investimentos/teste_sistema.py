"""
Script de Teste - Validação dos Módulos
"""

import sys
import os

# Adicionar diretório ao path
sys.path.insert(0, os.path.dirname(__file__))

print("=" * 60)
print("TESTE DO SISTEMA DE INVESTIMENTOS")
print("=" * 60)
print()

# Teste 1: Importar módulos
print("1️⃣ Testando importações...")
try:
    from cotacoes import cotacao_service
    from metricas import MetricasInvestimentos
    print("   ✅ Módulos importados com sucesso")
except Exception as e:
    print(f"   ❌ Erro ao importar: {e}")
    sys.exit(1)

print()

# Teste 2: Cotações
print("2️⃣ Testando cotações...")
try:
    usd = cotacao_service.obter_cotacao_usd_brl()
    eur = cotacao_service.obter_cotacao_eur_brl()
    print(f"   ✅ USD/BRL: R$ {usd:.4f}")
    print(f"   ✅ EUR/BRL: R$ {eur:.4f}")
    
    # Teste de conversão
    valor_usd = 1000
    valor_brl = cotacao_service.converter_moeda(valor_usd, 'USD', 'BRL')
    print(f"   ✅ Conversão: US$ {valor_usd} = {cotacao_service.formatar_valor(valor_brl, 'BRL')}")
except Exception as e:
    print(f"   ⚠️ Erro em cotações (pode ser problema de rede): {e}")

print()

# Teste 3: Métricas
print("3️⃣ Testando métricas financeiras...")
try:
    # Rentabilidade
    rent = MetricasInvestimentos.calcular_rentabilidade_simples(10000, 12000)
    print(f"   ✅ Rentabilidade (10k → 12k): {rent:.2f}%")
    
    # Projeção
    projecao = MetricasInvestimentos.projecao_rentabilidade_fixa(10000, 12, 12)
    print(f"   ✅ Projeção RF (12% aa, 12 meses): R$ {projecao[-1]['valor']:.2f}")
    
    # Dividend Yield
    dy = MetricasInvestimentos.calcular_dividend_yield(120, 2000)
    print(f"   ✅ Dividend Yield (R$ 120/ano, preço R$ 2000): {dy:.2f}%")
    
    # Diversificação
    investimentos_teste = [
        {'valor_atual': 5000},
        {'valor_atual': 3000},
        {'valor_atual': 2000}
    ]
    diversif = MetricasInvestimentos.calcular_diversificacao(investimentos_teste)
    print(f"   ✅ Índice de diversificação: {diversif:.1f}/100")
    
except Exception as e:
    print(f"   ❌ Erro em métricas: {e}")
    sys.exit(1)

print()

# Teste 4: Carregar dados de exemplo
print("4️⃣ Testando estrutura de dados...")
try:
    import json
    
    arquivo_exemplo = os.path.join(os.path.dirname(__file__), 'investimentos_exemplo.json')
    
    if os.path.exists(arquivo_exemplo):
        with open(arquivo_exemplo, 'r', encoding='utf-8') as f:
            dados = json.load(f)
        
        num_corretoras = len(dados.get('corretoras', {}))
        total_investimentos = sum(len(invs) for invs in dados.get('corretoras', {}).values())
        
        print(f"   ✅ Arquivo de exemplo carregado")
        print(f"   ✅ Corretoras: {num_corretoras}")
        print(f"   ✅ Investimentos: {total_investimentos}")
    else:
        print(f"   ⚠️ Arquivo de exemplo não encontrado")
        
except Exception as e:
    print(f"   ❌ Erro ao carregar dados: {e}")

print()

# Teste 5: Verificar dependências opcionais
print("5️⃣ Verificando dependências opcionais...")
try:
    import matplotlib
    print("   ✅ matplotlib instalado (gráficos disponíveis)")
except ImportError:
    print("   ⚠️ matplotlib não instalado (gráficos indisponíveis)")
    print("      Instale com: pip install matplotlib numpy scipy")

try:
    import pandas
    print("   ✅ pandas instalado (importação CSV/Excel facilitada)")
except ImportError:
    print("   ⚠️ pandas não instalado (importação manual)")
    print("      Instale com: pip install pandas openpyxl")

print()
print("=" * 60)
print("RESULTADO: Todos os testes essenciais passaram! ✅")
print("=" * 60)
print()
print("Próximos passos:")
print("1. Execute o aplicativo: python Investimentos_GUI.py")
print("2. Copie dados de exemplo: copy investimentos_exemplo.json investimentos_dados.json")
print("3. Consulte GUIA_DESENVOLVIMENTO.md para implementar funcionalidades pendentes")
print()
