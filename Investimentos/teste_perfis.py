"""Teste de perfis de corretora"""
from importador_imagem import ImportadorImagem

importador = ImportadorImagem()

# Teste com perfil XP
print('=== Teste com Perfil XP Investimentos ===')
importador.set_perfil_corretora('XP Investimentos')
resultado = importador.importar_carteira('XP1.jfif')
for corr, invs in resultado.items():
    print(f'Corretora: {corr}')
    for inv in invs:
        ativo = inv['ativo']
        valor = inv['valor_investido']
        moeda = inv['moeda']
        print(f'  {ativo}: {valor} {moeda}')

print()
print('=== Teste com Perfil Nomad ===')
importador.set_perfil_corretora('Nomad')
resultado = importador.importar_carteira('Nomade1.jfif')
for corr, invs in resultado.items():
    print(f'Corretora: {corr}')
    for inv in invs:
        ativo = inv['ativo']
        valor = inv['valor_investido']
        moeda = inv['moeda']
        print(f'  {ativo}: {valor} {moeda}')

print()
print('=== Teste Auto-detectar ===')
importador.set_perfil_corretora('Auto-detectar')
resultado = importador.importar_carteira('XP2.jfif')
for corr, invs in resultado.items():
    print(f'Corretora: {corr}')
    for inv in invs:
        ativo = inv['ativo']
        valor = inv['valor_investido']
        moeda = inv['moeda']
        print(f'  {ativo}: {valor} {moeda}')
