"""
Módulo de Cotações em Tempo Real
Busca preços atualizados de ações, ETFs, FIIs e criptomoedas
"""

import requests
import json
from datetime import datetime, timedelta
from typing import Dict, Optional
import re


class CotacoesTempoReal:
    """Serviço para buscar cotações em tempo real de ativos"""
    
    def __init__(self, cache_file='cotacoes_ativos_cache.json'):
        self.cache_file = cache_file
        self.cache = self._carregar_cache()
        self.cache_duracao = 300  # 5 minutos (tempo real)
    
    def _carregar_cache(self):
        """Carrega cache de cotações"""
        try:
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    
    def _salvar_cache(self):
        """Salva cache"""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, indent=2)
        except Exception as e:
            print(f"Erro ao salvar cache: {e}")
    
    def _cache_valido(self, ativo: str) -> bool:
        """Verifica se cache do ativo é válido (5 minutos)"""
        if ativo not in self.cache:
            return False
        
        try:
            data_cache = datetime.fromisoformat(self.cache[ativo]['timestamp'])
            agora = datetime.now()
            diferenca = (agora - data_cache).total_seconds()
            
            return diferenca < self.cache_duracao
        except:
            return False
    
    def obter_cotacao(self, ativo: str, moeda: str = 'BRL') -> Optional[float]:
        """
        Obtém cotação atual do ativo
        Retorna None se não conseguir
        """
        ativo = ativo.upper().strip()
        
        # Verificar cache primeiro
        if self._cache_valido(ativo):
            return self.cache[ativo].get('preco')
        
        # Tentar diferentes APIs baseado no tipo de ativo
        preco = None
        
        # 1. Ações brasileiras (B3)
        if self._eh_ativo_b3(ativo):
            preco = self._buscar_b3(ativo)
        
        # 2. Ações americanas / ETFs internacionais
        elif self._eh_ativo_internacional(ativo):
            preco = self._buscar_internacional(ativo)
        
        # 3. Criptomoedas
        elif self._eh_cripto(ativo):
            preco = self._buscar_cripto(ativo)
        
        # Salvar no cache se encontrou
        if preco:
            self.cache[ativo] = {
                'preco': preco,
                'moeda': moeda,
                'timestamp': datetime.now().isoformat(),
                'fonte': 'API'
            }
            self._salvar_cache()
        
        return preco
    
    def _eh_ativo_b3(self, ativo: str) -> bool:
        """Verifica se é ativo da B3 (ações brasileiras, FIIs, ETFs BR)"""
        # Padrão: 4 letras + 1-2 dígitos + opcional F
        return bool(re.match(r'^[A-Z]{4}\d{1,2}[fF]?$', ativo))
    
    def _eh_ativo_internacional(self, ativo: str) -> bool:
        """Verifica se é ação/ETF internacional"""
        # Padrão: 1-5 letras maiúsculas (AAPL, MSFT, SCHD, etc)
        return bool(re.match(r'^[A-Z]{1,5}$', ativo)) and not self._eh_cripto(ativo)
    
    def _eh_cripto(self, ativo: str) -> bool:
        """Verifica se é criptomoeda"""
        criptos = ['BTC', 'ETH', 'USDT', 'BNB', 'SOL', 'ADA', 'XRP', 'DOGE', 'DOT', 'MATIC']
        return ativo in criptos
    
    def _buscar_b3(self, ativo: str) -> Optional[float]:
        """Busca cotação de ativo da B3 (Brapi)"""
        try:
            # API Brapi (gratuita, limite: 150 req/min)
            url = f"https://brapi.dev/api/quote/{ativo}"
            
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                
                if 'results' in data and len(data['results']) > 0:
                    resultado = data['results'][0]
                    preco = resultado.get('regularMarketPrice')
                    
                    if preco:
                        return float(preco)
            
            return None
        
        except Exception as e:
            print(f"Erro ao buscar {ativo} na B3: {e}")
            return None
    
    def _buscar_internacional(self, ativo: str) -> Optional[float]:
        """Busca cotação de ação/ETF internacional (Yahoo Finance via Brapi)"""
        try:
            # Brapi também suporta ativos internacionais
            url = f"https://brapi.dev/api/quote/{ativo}"
            
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                
                if 'results' in data and len(data['results']) > 0:
                    resultado = data['results'][0]
                    preco = resultado.get('regularMarketPrice')
                    
                    if preco:
                        return float(preco)
            
            # Fallback: API alternativa (Alpha Vantage free tier)
            # Requer chave API, então desabilitado por padrão
            return None
        
        except Exception as e:
            print(f"Erro ao buscar {ativo} internacional: {e}")
            return None
    
    def _buscar_cripto(self, ativo: str) -> Optional[float]:
        """Busca cotação de criptomoeda (CoinGecko)"""
        try:
            # Mapear símbolos para IDs do CoinGecko
            cripto_ids = {
                'BTC': 'bitcoin',
                'ETH': 'ethereum',
                'USDT': 'tether',
                'BNB': 'binancecoin',
                'SOL': 'solana',
                'ADA': 'cardano',
                'XRP': 'ripple',
                'DOGE': 'dogecoin',
                'DOT': 'polkadot',
                'MATIC': 'matic-network'
            }
            
            cripto_id = cripto_ids.get(ativo)
            if not cripto_id:
                return None
            
            # API CoinGecko (gratuita, sem chave)
            url = f"https://api.coingecko.com/api/v3/simple/price"
            params = {
                'ids': cripto_id,
                'vs_currencies': 'usd'
            }
            
            response = requests.get(url, params=params, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                
                if cripto_id in data and 'usd' in data[cripto_id]:
                    return float(data[cripto_id]['usd'])
            
            return None
        
        except Exception as e:
            print(f"Erro ao buscar cripto {ativo}: {e}")
            return None
    
    def atualizar_investimento(self, investimento: Dict) -> Dict:
        """
        Atualiza valor atual de um investimento baseado na cotação
        Modifica o dicionário in-place e retorna
        """
        ativo = investimento.get('ativo')
        quantidade = investimento.get('quantidade', 1)
        moeda = investimento.get('moeda', 'BRL')
        
        if not ativo:
            return investimento
        
        # Buscar cotação atual
        preco_atual = self.obter_cotacao(ativo, moeda)
        
        if preco_atual:
            # Atualizar valor atual
            investimento['valor_atual'] = preco_atual * quantidade
            investimento['preco_atual'] = preco_atual
            investimento['ultima_atualizacao'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # Calcular rentabilidade
            valor_investido = investimento.get('valor_investido', 0)
            if valor_investido > 0:
                investimento['rentabilidade_percent'] = (
                    (investimento['valor_atual'] - valor_investido) / valor_investido * 100
                )
        
        return investimento
    
    def atualizar_carteira(self, corretoras: Dict) -> Dict:
        """Atualiza cotações de todos os investimentos"""
        total_atualizados = 0
        total_erros = 0
        
        for corretora, investimentos in corretoras.items():
            for inv in investimentos:
                try:
                    inv_atualizado = self.atualizar_investimento(inv)
                    if 'ultima_atualizacao' in inv_atualizado:
                        total_atualizados += 1
                    else:
                        total_erros += 1
                except Exception as e:
                    print(f"Erro ao atualizar {inv.get('ativo')}: {e}")
                    total_erros += 1
        
        return {
            'total_atualizados': total_atualizados,
            'total_erros': total_erros,
            'timestamp': datetime.now().isoformat()
        }
    
    def limpar_cache_antigo(self):
        """Remove entradas antigas do cache (> 1 hora)"""
        agora = datetime.now()
        removidos = 0
        
        for ativo in list(self.cache.keys()):
            try:
                data_cache = datetime.fromisoformat(self.cache[ativo]['timestamp'])
                if (agora - data_cache).total_seconds() > 3600:  # 1 hora
                    del self.cache[ativo]
                    removidos += 1
            except:
                pass
        
        if removidos > 0:
            self._salvar_cache()
        
        return removidos
    
    def obter_info_cache(self) -> Dict:
        """Retorna informações sobre o cache"""
        total = len(self.cache)
        validos = sum(1 for ativo in self.cache.keys() if self._cache_valido(ativo))
        
        return {
            'total_ativos': total,
            'validos': validos,
            'expirados': total - validos
        }


# Instância global
cotacoes_tempo_real = CotacoesTempoReal()


if __name__ == '__main__':
    # Teste
    print("=== Teste de Cotações em Tempo Real ===\n")
    
    service = CotacoesTempoReal()
    
    # Testar diferentes tipos de ativos
    ativos_teste = [
        ('PETR4', 'BRL', 'Ação B3'),
        ('ITUB4', 'BRL', 'Ação B3'),
        ('BOVA11', 'BRL', 'ETF B3'),
        ('AAPL', 'USD', 'Ação US'),
        ('MSFT', 'USD', 'Ação US'),
        ('SCHD', 'USD', 'ETF US'),
        ('BTC', 'USD', 'Cripto'),
        ('ETH', 'USD', 'Cripto'),
    ]
    
    print("Buscando cotações (pode levar alguns segundos)...\n")
    
    for ativo, moeda, tipo in ativos_teste:
        preco = service.obter_cotacao(ativo, moeda)
        
        if preco:
            simbolo = '$' if moeda == 'USD' else 'R$'
            print(f"✅ {ativo:8} ({tipo:10}): {simbolo} {preco:10.2f}")
        else:
            print(f"❌ {ativo:8} ({tipo:10}): Não disponível")
    
    print("\n=== Cache ===")
    info = service.obter_info_cache()
    print(f"Total de ativos em cache: {info['total_ativos']}")
    print(f"Válidos (< 5 min): {info['validos']}")
    print(f"Expirados: {info['expirados']}")
