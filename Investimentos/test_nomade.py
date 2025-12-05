from importador_imagem import ImportadorImagem

importador = ImportadorImagem()
for nome in ['Nomade1.jfif', 'Nomade2.jfif']:
    print(f'Testando {nome}...')
    try:
        resultado = importador.importar_carteira(nome)
        total = sum(len(v) for v in resultado.values())
        print(f'  Encontrou {total} ativos')
        for corretora, ativos in resultado.items():
            print(f'  {corretora}:')
            for ativo in ativos:
                print(f'    - {ativo["ativo"]}: {ativo["valor_investido"]:.2f} ({ativo["moeda"]})')
    except Exception as err:
        print(f'  Falha: {err}')
