"""
Módulo de Cotações de Moedas
Busca cotações atualizadas do dólar e outras moedas
"""

import requests
import json
from datetime import datetime, timedelta
import os


class CotacaoService:
    """Serviço para buscar e cachear cotações de moedas"""
    
    def __init__(self, cache_file='cotacoes_cache.json'):
        self.cache_file = cache_file
        self.cache = self._carregar_cache()
    
    def _carregar_cache(self):
        """Carrega cache de cotações do arquivo"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def _salvar_cache(self):
        """Salva cache de cotações no arquivo"""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, indent=2)
        except Exception as e:
            print(f"Erro ao salvar cache de cotações: {e}")
    
    def _cache_valido(self, moeda):
        """Verifica se o cache da moeda ainda é válido (mesmo dia)"""
        if moeda not in self.cache:
            return False
        
        data_cache = datetime.fromisoformat(self.cache[moeda]['data'])
        hoje = datetime.now().date()
        
        return data_cache.date() == hoje
    
    def obter_cotacao_usd_brl(self):
        """Obtém cotação atual do USD para BRL"""
        if self._cache_valido('USD-BRL'):
            return self.cache['USD-BRL']['valor']
        
        try:
            # API do Banco Central do Brasil (AwesomeAPI)
            url = "https://economia.awesomeapi.com.br/json/last/USD-BRL"
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                cotacao = float(data['USDBRL']['bid'])
                
                # Atualizar cache
                self.cache['USD-BRL'] = {
                    'valor': cotacao,
                    'data': datetime.now().isoformat(),
                    'fonte': 'AwesomeAPI'
                }
                self._salvar_cache()
                
                return cotacao
            else:
                # Retornar último valor em cache se disponível
                if 'USD-BRL' in self.cache:
                    return self.cache['USD-BRL']['valor']
                return 5.50  # Valor padrão se nada mais funcionar
                
        except Exception as e:
            print(f"Erro ao buscar cotação USD-BRL: {e}")
            # Retornar último valor em cache se disponível
            if 'USD-BRL' in self.cache:
                return self.cache['USD-BRL']['valor']
            return 5.50  # Valor padrão
    
    def obter_cotacao_eur_brl(self):
        """Obtém cotação atual do EUR para BRL"""
        if self._cache_valido('EUR-BRL'):
            return self.cache['EUR-BRL']['valor']
        
        try:
            url = "https://economia.awesomeapi.com.br/json/last/EUR-BRL"
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                cotacao = float(data['EURBRL']['bid'])
                
                self.cache['EUR-BRL'] = {
                    'valor': cotacao,
                    'data': datetime.now().isoformat(),
                    'fonte': 'AwesomeAPI'
                }
                self._salvar_cache()
                
                return cotacao
            else:
                if 'EUR-BRL' in self.cache:
                    return self.cache['EUR-BRL']['valor']
                return 6.00
                
        except Exception as e:
            print(f"Erro ao buscar cotação EUR-BRL: {e}")
            if 'EUR-BRL' in self.cache:
                return self.cache['EUR-BRL']['valor']
            return 6.00
    
    def converter_moeda(self, valor, moeda_origem, moeda_destino='BRL'):
        """Converte valor entre moedas"""
        if moeda_origem == moeda_destino:
            return valor
        
        # Conversões suportadas
        if moeda_origem == 'USD' and moeda_destino == 'BRL':
            return valor * self.obter_cotacao_usd_brl()
        
        elif moeda_origem == 'EUR' and moeda_destino == 'BRL':
            return valor * self.obter_cotacao_eur_brl()
        
        elif moeda_origem == 'BRL' and moeda_destino == 'USD':
            return valor / self.obter_cotacao_usd_brl()
        
        elif moeda_origem == 'BRL' and moeda_destino == 'EUR':
            return valor / self.obter_cotacao_eur_brl()
        
        else:
            # Para outras conversões, converter através do BRL
            valor_brl = self.converter_moeda(valor, moeda_origem, 'BRL')
            return self.converter_moeda(valor_brl, 'BRL', moeda_destino)
    
    def obter_cotacao(self, moeda_origem, moeda_destino):
        """
        Obtém a taxa de câmbio entre duas moedas
        Retorna: valor que representa quanto de moeda_destino = 1 de moeda_origem
        Exemplo: obter_cotacao('USD', 'BRL') retorna algo como 5.25 (1 USD = 5.25 BRL)
        """
        if moeda_origem == moeda_destino:
            return 1.0
        
        # USD/BRL
        if moeda_origem == 'USD' and moeda_destino == 'BRL':
            return self.obter_cotacao_usd_brl()
        
        # BRL/USD
        elif moeda_origem == 'BRL' and moeda_destino == 'USD':
            return 1 / self.obter_cotacao_usd_brl()
        
        # EUR/BRL
        elif moeda_origem == 'EUR' and moeda_destino == 'BRL':
            return self.obter_cotacao_eur_brl()
        
        # BRL/EUR
        elif moeda_origem == 'BRL' and moeda_destino == 'EUR':
            return 1 / self.obter_cotacao_eur_brl()
        
        # USD/EUR (através de BRL)
        elif moeda_origem == 'USD' and moeda_destino == 'EUR':
            usd_brl = self.obter_cotacao_usd_brl()
            eur_brl = self.obter_cotacao_eur_brl()
            return usd_brl / eur_brl
        
        # EUR/USD (através de BRL)
        elif moeda_origem == 'EUR' and moeda_destino == 'USD':
            usd_brl = self.obter_cotacao_usd_brl()
            eur_brl = self.obter_cotacao_eur_brl()
            return eur_brl / usd_brl
        
        else:
            raise ValueError(f"Conversão não suportada: {moeda_origem} para {moeda_destino}")
    
    def forcar_atualizacao(self):
        """Força atualização de todas as cotações, ignorando cache"""
        # Limpar cache para forçar busca nova
        self.cache = {}
        
        # Buscar novos valores
        self.obter_cotacao_usd_brl()
        self.obter_cotacao_eur_brl()
        
        return self.obter_info_cache()
    
    def formatar_numero(self, valor):
        """Formata número em padrão brasileiro (ponto para milhares, vírgula para centavos)"""
        return f"{valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    
    def formatar_valor(self, valor, moeda='BRL'):
        """Formata valor com símbolo da moeda usando padrão brasileiro (ponto para milhares, vírgula para centavos)"""
        # Formata sempre em padrão brasileiro: 1.234,56
        valor_formatado = f"{valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
        
        if moeda == 'BRL':
            return f"R$ {valor_formatado}"
        elif moeda == 'USD':
            return f"US$ {valor_formatado}"
        elif moeda == 'EUR':
            return f"€ {valor_formatado}"
        else:
            return f"{moeda} {valor_formatado}"
    
    def obter_info_cache(self):
        """Retorna informações sobre o cache"""
        info = {}
        for moeda, dados in self.cache.items():
            data_cache = datetime.fromisoformat(dados['data'])
            info[moeda] = {
                'valor': dados['valor'],
                'data': data_cache.strftime('%d/%m/%Y %H:%M'),
                'valido': self._cache_valido(moeda)
            }
        return info


# Instância global
cotacao_service = CotacaoService()


if __name__ == '__main__':
    # Teste
    service = CotacaoService()
    
    print("=== Teste de Cotações ===")
    print(f"USD/BRL: {service.obter_cotacao_usd_brl():.4f}")
    print(f"EUR/BRL: {service.obter_cotacao_eur_brl():.4f}")
    print()
    
    print("=== Conversões ===")
    print(f"USD 1000 = {service.formatar_valor(service.converter_moeda(1000, 'USD', 'BRL'))}")
    print(f"EUR 500 = {service.formatar_valor(service.converter_moeda(500, 'EUR', 'BRL'))}")
    print()
    
    print("=== Cache ===")
    for moeda, info in service.obter_info_cache().items():
        print(f"{moeda}: {info['valor']:.4f} - {info['data']} (válido: {info['valido']})")
