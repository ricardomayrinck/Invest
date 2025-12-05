from importador_imagem import ImportadorImagem

importador = ImportadorImagem()
for nome in ['Nomade1.jfif', 'Nomade2.jfif']:
    print('\n==', nome)
    try:
        resultado = importador.importar_carteira(nome)
        print('matches:', importador._last_ocr_matches)
        for corretora, ativos in resultado.items():
            for ativo in ativos:
                print(f"  {ativo['ativo']}: {ativo['valor_investido']} {ativo['moeda']}")
    except Exception as err:
        print('erro', err)
