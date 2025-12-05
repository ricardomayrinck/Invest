"""
Importador de arquivos TXT com dados de investimentos
Suporta formatos simples com corretora, ativo e valor investido
"""

import re
from typing import Dict, List, Tuple

class ImportadorTXT:
    """Importa dados de arquivo TXT com investimentos"""
    
    def __init__(self):
        self.padroes = [
            # Padrão 1: "Corretora,Ativo,Valor" (CSV-style)
            r'^([^,]+),\s*([^,]+),\s*([\d.,]+)$',
            # Padrão 2: "Corretora | Ativo | Valor" (pipe-separated)
            r'^([^|]+)\|\s*([^|]+)\|\s*([\d.,]+)$',
            # Padrão 3: "Corretora - Ativo: 1000" (natural language)
            r'^([^-]+)-\s*([^:]+):\s*([\d.,]+)$',
            # Padrão 4: "VALE3 @ Corretora A: R$ 5000"
            r'^([^\s]+)\s+@\s+([^:]+):\s*(?:R\$\s*)?([\d.,]+)$',
            # Padrão 5: "Corretora A: VALE3 = 5000"
            r'^([^:]+):\s*([^\s=]+)\s*=\s*([\d.,]+)$',
        ]
    
    def importar_carteira(self, caminho_arquivo: str) -> Dict[str, List[Dict]]:
        """
        Importa carteira de investimentos a partir de arquivo TXT
        
        Retorna:
            Dict com estrutura {corretora: [investimentos]}
        """
        corretoras = {}
        
        try:
            with open(caminho_arquivo, 'r', encoding='utf-8') as f:
                linhas = f.readlines()
        except UnicodeDecodeError:
            # Tentar com outro encoding
            with open(caminho_arquivo, 'r', encoding='latin-1') as f:
                linhas = f.readlines()
        
        linha_numero = 0
        for linha in linhas:
            linha_numero += 1
            linha = linha.strip()
            
            # Ignorar linhas vazias e comentários
            if not linha or linha.startswith('#') or linha.startswith('//'):
                continue
            
            # Tentar cada padrão
            dados = self._extrair_dados(linha)
            if dados:
                corretora, ativo, valor = dados
                
                # Inicializar corretora se não existir
                if corretora not in corretoras:
                    corretoras[corretora] = []
                
                # Adicionar investimento
                investimento = {
                    'ativo': ativo,
                    'valor_investido': valor,
                    'valor_atual': valor,  # Assumir igual ao investido inicialmente
                    'preco_medio': valor,
                    'quantidade': 1,
                    'moeda': self._detectar_moeda(ativo),
                    'tipo': self._classificar_tipo(ativo),
                    'data_compra': '',
                    'corretora': corretora,
                    'observacoes': f'Importado de TXT - linha {linha_numero}'
                }
                
                corretoras[corretora].append(investimento)
        
        if not corretoras:
            raise ValueError("Nenhum investimento encontrado no arquivo TXT")
        
        return corretoras
    
    def _extrair_dados(self, linha: str) -> Tuple[str, str, float] | None:
        """Extrai corretora, ativo e valor usando os padrões"""
        for padrao in self.padroes:
            match = re.match(padrao, linha, re.IGNORECASE)
            if match:
                grupos = match.groups()
                corretora = grupos[0].strip()
                ativo = grupos[1].strip()
                valor_str = grupos[2].strip()
                
                # Converter valor
                try:
                    valor = self._converter_valor(valor_str)
                    return (corretora, ativo, valor)
                except ValueError:
                    continue
        
        return None
    
    def _converter_valor(self, valor_str: str) -> float:
        """Converte string de valor para float, tratando . e , como separadores"""
        valor_str = valor_str.strip()
        
        # Remover R$, US$, etc
        valor_str = re.sub(r'[R\$US]+', '', valor_str).strip()
        
        # Detectar se usa , ou . como decimal
        if ',' in valor_str and '.' in valor_str:
            # Tem ambos: provavelmente . é milhares e , é decimal
            valor_str = valor_str.replace('.', '').replace(',', '.')
        elif ',' in valor_str:
            # Só tem vírgula: pode ser decimal
            # Se há mais de um, é separador de milhares
            if valor_str.count(',') > 1:
                valor_str = valor_str.replace(',', '')
            else:
                valor_str = valor_str.replace(',', '.')
        
        return float(valor_str)
    
    def _detectar_moeda(self, ativo: str) -> str:
        """Detecta a moeda baseado no nome do ativo"""
        ativo_upper = ativo.upper()
        
        # Ações brasileiras geralmente têm números no final (VALE3, PETR4, etc)
        if any(char.isdigit() for char in ativo_upper[-2:]):
            return 'BRL'
        
        # Criptomoedas
        if ativo_upper in ['BTC', 'ETH', 'BNB', 'ADA', 'XRP']:
            return 'BRL'  # Assumir em reais, mas pode ser USD
        
        # Fundos brasileiros
        if 'FUNDO' in ativo_upper or 'FII' in ativo_upper:
            return 'BRL'
        
        # Tesouro
        if 'TESOURO' in ativo_upper or 'SELIC' in ativo_upper:
            return 'BRL'
        
        # Padrão: se tem 4+ letras, provavelmente é ação estrangeira
        letras = sum(1 for c in ativo if c.isalpha())
        if letras >= 4:
            return 'USD'
        
        return 'BRL'
    
    def _classificar_tipo(self, ativo: str) -> str:
        """Classifica o tipo de ativo"""
        ativo_upper = ativo.upper()
        
        if any(palavra in ativo_upper for palavra in ['TESOURO', 'SELIC', 'IPCA']):
            return 'Tesouro Direto'
        elif any(palavra in ativo_upper for palavra in ['CDB', 'LCI', 'LCA']):
            return 'CDB'
        elif 'FII' in ativo_upper:
            return 'FII'
        elif any(palavra in ativo_upper for palavra in ['FUNDO', 'FUNDO RF']):
            return 'Fundo RF'
        elif any(palavra in ativo_upper for palavra in ['CRIPTO', 'BTC', 'ETH']):
            return 'Criptomoedas'
        elif any(char.isdigit() for char in ativo_upper[-2:]):
            # Ação brasileira
            return 'Ações'
        elif any(palavra in ativo_upper for palavra in ['ETF']):
            return 'ETF'
        elif len(ativo) <= 5 and ativo.isupper():
            # Ticker internacional curto
            return 'Ações'
        else:
            return 'Outros'


# Exemplo de uso e formatos aceitos:
"""
Formato 1 (CSV):
Corretora A, VALE3, 5000
Corretora A, PETR4, 3000
Corretora B, AAPL, 2500

Formato 2 (Pipe-separated):
Corretora A | VALE3 | 5000
Corretora A | PETR4 | 3000
Corretora B | AAPL | 2500

Formato 3 (Natural language):
Corretora A - VALE3: 5000
Corretora A - PETR4: 3000
Corretora B - AAPL: 2500

Formato 4 (Ticker-first):
VALE3 @ Corretora A: 5000
PETR4 @ Corretora A: 3000
AAPL @ Corretora B: 2500

Formato 5 (Equals-separated):
Corretora A: VALE3 = 5000
Corretora A: PETR4 = 3000
Corretora B: AAPL = 2500
"""
