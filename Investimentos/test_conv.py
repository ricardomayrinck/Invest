#!/usr/bin/env python

valor_str = "19,76"
print(f"Valor original: {valor_str}")

valor_float = float(valor_str.replace('.', '').replace(',', '.'))
print(f"Convertido: {valor_float}")
print(f"Tipo: {type(valor_float)}")
print(f"Teste > 0: {valor_float > 0}")
