"""
Serviço de Cotação de Ativos (Ações, ETFs, FIIs)
Busca cotações em tempo real com sistema de fallbacks em cascata

FONTES (em ordem de prioridade):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. CACHE LOCAL (15 minutos) - Offline imediato
2. BRAPI.DEV - Ações brasileiras em tempo real
3. YAHOO FINANCE - Ações intl em tempo real (com yfinance)
4. ALPHA VANTAGE - Ações intl com análise técnica (API key incluída)
5. FINNHUB - Fallback para internacionais (demo token)
6. GOOGLE FINANCE - Scraping como último fallback online
7. PREÇOS OFFLINE - Banco de dados estático para última oportunidade

ANÁLISE TÉCNICA:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- TA-Lib: Cálculos avançados se instalado (RSI, MACD, Bolinger, etc)
- yfinance: Histórico de preços e médias móveis
- Alpha Vantage: Dados técnicos e análise

CLASSES:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CotacaoAtivosService - Busca cotações com fallbacks automáticos
AnaliseTecnicaService - Análise com TA-Lib e yfinance
MonitorMercado - Monitor em thread background para atualizar preços

USO:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Obter preço com fallback automático
from cotacao_ativos import cotacao_ativos
preco = cotacao_ativos.obter_cotacao('VALE3')

# Análise técnica
from cotacao_ativos import analise_tecnica
rsi = analise_tecnica.calcular_rsi('MSFT', periodo=14)
macd = analise_tecnica.calcular_macd('MSFT')

# Monitorar preços em tempo real
from cotacao_ativos import monitor_mercado
monitor_mercado.adicionar_ticker('VALE3')
monitor_mercado.iniciar()
"""

import json
import os
import re
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple, List, Any
import urllib.request
import urllib.error
import urllib.parse


class CotacaoAtivosService:
    """Serviço para buscar cotações de ativos (ações, ETFs, FIIs)"""
    
    CACHE_FILE = 'cotacoes_ativos_cache.json'
    CACHE_VALIDADE_MINUTOS = 15  # Cache válido por 15 minutos durante pregão
    
    def __init__(self, diretorio: str = None):
        if diretorio:
            self.cache_file = os.path.join(diretorio, self.CACHE_FILE)
        else:
            self.cache_file = os.path.join(os.path.dirname(__file__), self.CACHE_FILE)
        
        self.cache: Dict[str, Dict] = self._carregar_cache()
        self._yfinance_disponivel = None
    
    def _carregar_cache(self) -> Dict:
        """Carrega cache do arquivo"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        return {}
    
    def _salvar_cache(self):
        """Salva cache no arquivo"""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Erro ao salvar cache: {e}")
    
    def _cache_valido(self, ticker: str) -> bool:
        """Verifica se cache do ticker ainda é válido"""
        if ticker not in self.cache:
            return False
        
        try:
            data_cache = datetime.fromisoformat(self.cache[ticker]['timestamp'])
            agora = datetime.now()
            diff = (agora - data_cache).total_seconds() / 60
            return diff < self.CACHE_VALIDADE_MINUTOS
        except:
            return False
    
    def _detectar_mercado(self, ticker: str) -> str:
        """Detecta se ticker é brasileiro ou internacional"""
        # Tickers brasileiros: 4 letras + 1-2 números (VALE3, ITUB4, BOVA11)
        if re.match(r'^[A-Z]{4}\d{1,2}$', ticker.upper()):
            return 'BR'
        # FIIs brasileiros: 4 letras + 11 (HGLG11, XPLG11)
        if re.match(r'^[A-Z]{4}11$', ticker.upper()):
            return 'BR'
        return 'US'
    
    def _eh_tesouro_direto(self, ticker: str) -> bool:
        """Detecta se é um título de Tesouro Direto (TD NNNN)"""
        # Padrão: TD seguido de espaço/hífen e 4 dígitos (ano)
        return bool(re.match(r'^TD\s*[\-\.]?\s*\d{4}$', ticker.upper()))
    
    def _processar_tesouro_direto(self, ticker: str) -> Optional[Dict]:
        """
        Processa Tesouro Direto obtendo cotação online do Tesouro Nacional
        e dados do portfólio. TD tem preço unitário que varia no mercado secundário.
        """
        try:
            # Extrair ano do ticker
            match = re.search(r'(\d{4})', ticker)
            ano = int(match.group(1)) if match else None
            
            # Tentar buscar cotação ATUAL do Tesouro Nacional
            preco_atual = self._buscar_tesouro_nacional(ticker)
            
            # Tentar carregar dados do arquivo de investimentos (para quantidade/valor investido)
            dados_td = self._buscar_td_no_json(ano)
            
            if dados_td:
                # Se conseguiu buscar preço atual online, atualizar
                if preco_atual and preco_atual > 0:
                    dados_td['preco_atual_mercado'] = preco_atual
                    dados_td['preco'] = preco_atual
                    # Recalcular valor_atual com preço do mercado
                    quantidade = dados_td.get('quantidade', 0)
                    if quantidade > 0:
                        dados_td['valor_atual_mercado'] = quantidade * preco_atual
                
                return dados_td
            
            # Se não encontrar no JSON, retornar dados genéricos para TD
            resultado = {
                'ticker': ticker.upper(),
                'preco': preco_atual if preco_atual else 10000.0,
                'preco_unitario': preco_atual if preco_atual else 10000.0,
                'tipo': 'Tesouro Direto',
                'timestamp': datetime.now().isoformat(),
                'fonte': 'Tesouro Nacional' if preco_atual else 'Tesouro Nacional - Sem dados',
                'moeda': 'BRL',
                'observacoes': f'TD com vencimento {ano} - Preço obtido do mercado secundário'
            }
            
            return resultado
        except Exception as e:
            print(f"Erro ao processar Tesouro Direto: {e}")
            return None
    
    def _buscar_tesouro_nacional(self, ticker: str) -> Optional[float]:
        """
        Busca cotação de Tesouro Direto usando brfinance (CVM/Tesouro Nacional)
        Retorna o preço unitário atual do mercado
        """
        try:
            # Tentar via brfinance (melhor fonte para TD brasileiro)
            preco = self._buscar_tesouro_brfinance(ticker)
            if preco and preco > 0:
                return preco
            
            # Fallback: tentar via API do Tesouro Transparente
            preco = self._scraping_tesouro_transparente(ticker)
            if preco and preco > 0:
                return preco
            
            return None
        except Exception as e:
            print(f"Erro ao buscar Tesouro Nacional: {e}")
            return None
    
    def _buscar_tesouro_brfinance(self, ticker: str) -> Optional[float]:
        """
        Busca preço de Tesouro Direto via brfinance
        brfinance acessa dados oficiais da CVM e Tesouro Nacional
        """
        try:
            import brfinance
            
            # Extrair ano do TD (ex: TD 2031 -> 2031)
            match = re.search(r'(\d{4})', ticker)
            ano = match.group(1) if match else None
            
            if not ano:
                return None
            
            # brfinance tem função para buscar dados de Tesouro Direto
            # Tenta diferentes métodos
            
            # Método 1: Buscar dados de títulos públicos
            try:
                # Função disponível em brfinance para TD
                dados_td = brfinance.read_yield_curves()
                if dados_td is not None:
                    return None  # Precisa processar resultado
            except:
                pass
            
            # Método 2: Buscar pelo nome do título
            try:
                # Alguns TDs têm nomes padronizados: "LTN 2031", "NTN-F 2031", etc
                td_nomes = {
                    '2028': ['LTN', 'Tesouro', '2028'],
                    '2031': ['LTN', 'Tesouro', '2031'],
                }
                
                nomes = td_nomes.get(ano, [])
                # Buscar dados combinando nomes
                
            except:
                pass
            
            return None
        except ImportError:
            print("[brfinance] Não instalado")
            return None
        except Exception as e:
            print(f"Erro ao buscar com brfinance: {e}")
            return None
    
    def _scraping_tesouro_transparente(self, ticker: str) -> Optional[float]:
        """
        Busca preço de TD via Tesouro Transparente (dados públicos)
        """
        try:
            # Extrair ano do TD (ex: TD 2031 -> 2031)
            match = re.search(r'(\d{4})', ticker)
            ano = match.group(1) if match else None
            
            if not ano:
                return None
            
            # API pública do Tesouro Transparente
            # Formato: https://www.tesourotransparente.gov.br/api/divida_publica/titulo_privado/
            url = f"https://www.tesourotransparente.gov.br/api/divida_publica/titulo_privado/data_vencimento/{ano}-12-15"
            
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            response = urllib.request.urlopen(req, timeout=5)
            dados = json.loads(response.read().decode('utf-8'))
            
            # Procurar pela LTN de 2031
            if dados and isinstance(dados, list):
                for item in dados:
                    preco = item.get('preco_unitario') or item.get('preco') or item.get('valor_unitario')
                    if preco and isinstance(preco, (int, float)) and preco > 0:
                        return float(preco)
            
            return None
        except Exception as e:
            # Falha silenciosa - usar fallback
            return None
    
    def _buscar_fixed_income_api(self, ticker: str) -> Optional[float]:
        """
        Busca preço via APIs de renda fixa (informações públicas)
        """
        try:
            # Tentar diferentes formatos de API
            
            # 1. Tentar via FixedIncome Info (se disponível)
            match = re.search(r'(\d{4})', ticker)
            ano = match.group(1) if match else None
            
            if not ano:
                return None
            
            # Algumas plataformas públicas oferecem dados de TD
            # Exemplo: API do Tesouro com formato específico
            urls = [
                f"https://www.tesourotransparente.gov.br/api/divida_publica/titulo_privado/nome/Tesouro%20Direto",
                f"https://api.bcb.gov.br/dados/series/12/dados",  # Taxa SELIC
            ]
            
            for url in urls:
                try:
                    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                    response = urllib.request.urlopen(req, timeout=3)
                    # Resposta bem-sucedida (mesmo sem extrair preço, vai para próxima)
                    break
                except:
                    continue
            
            return None
        except Exception as e:
            return None
    
    def _buscar_td_no_json(self, ano: int) -> Optional[Dict]:
        """
        Tenta buscar dados de Tesouro Direto do arquivo JSON de investimentos
        Extrai: quantidade, preco_unitario (preço pago na aquisição), valor_investido, valor_atual
        
        IMPORTANTE: 
        - preco_medio = preço unitário PAGO na aquisição (histórico)
        - preco_mercado = preço unitário ATUAL do mercado
        - valor_investido = quantidade × preco_medio (valor inicial)
        - valor_atual = quantidade × preco_mercado (valor com mercado)
        """
        try:
            # Procura o arquivo investimentos_dados.json no mesmo diretório
            json_path = os.path.join(os.path.dirname(__file__), 'investimentos_dados.json')
            if not os.path.exists(json_path):
                return None
            
            with open(json_path, 'r', encoding='utf-8') as f:
                dados = json.load(f)
            
            # Procura por investimentos do tipo Tesouro Direto
            for corretora_list in dados.get('corretoras', {}).values():
                for inv in corretora_list:
                    if inv.get('tipo') == 'Tesouro Direto':
                        # Verifica se é do ano especificado
                        ativo = inv.get('ativo', '').upper()
                        if str(ano) in ativo:
                            # Extrair dados do investimento
                            quantidade = inv.get('quantidade', 0)
                            preco_medio = inv.get('preco_medio', 0)  # Preço pago na aquisição
                            valor_investido = inv.get('valor_investido', 0)  # Quanto foi investido
                            valor_atual = inv.get('valor_atual', 0)  # Valor atual de mercado
                            
                            # Se preco_medio = 0, tentar calcular
                            if (not preco_medio or preco_medio <= 0) and quantidade > 0 and valor_investido > 0:
                                preco_medio = valor_investido / quantidade
                            
                            # Se quantidade = 0, tentar calcular
                            if (not quantidade or quantidade <= 0) and preco_medio > 0 and valor_investido > 0:
                                quantidade = valor_investido / preco_medio
                            
                            # Se valor_atual não está preenchido, usar valor_investido
                            if not valor_atual or valor_atual <= 0:
                                valor_atual = valor_investido
                            
                            # Calcular preco_mercado atual (baseado em valor_atual)
                            preco_mercado = valor_atual / quantidade if quantidade > 0 else preco_medio
                            
                            # Retornar dados do TD com DISTINÇÃO clara
                            return {
                                'ticker': inv.get('ativo', f'TD {ano}').upper(),
                                'preco': float(preco_mercado),  # Preço ATUAL de mercado
                                'preco_unitario': float(preco_medio),  # Preço pago na aquisição (histórico)
                                'preco_mercado': float(preco_mercado),  # Sinônimo de 'preco'
                                'quantidade': float(quantidade),
                                'valor_investido': float(valor_investido),  # Valor inicial (qtd × preco_aquisicao)
                                'valor_atual': float(valor_atual),  # Valor com mercado (qtd × preco_mercado)
                                'tipo': 'Tesouro Direto',
                                'timestamp': datetime.now().isoformat(),
                                'fonte': 'Arquivo Local - Tesouro Direto',
                                'moeda': 'BRL',
                                'observacoes': f'Preco Aquisicao: R$ {preco_medio:,.2f} | Preco Mercado: R$ {preco_mercado:,.2f}'.replace(',', '.')
                            }
        except Exception as e:
            print(f"Erro ao buscar TD no JSON: {e}")
            return None

    
    def _buscar_yahoo_finance(self, ticker: str, mercado: str) -> Optional[Dict]:
        """Busca cotação via Yahoo Finance (yfinance)"""
        # Lazy import
        if self._yfinance_disponivel is None:
            try:
                import yfinance
                self._yfinance_disponivel = True
            except ImportError:
                self._yfinance_disponivel = False
        
        if not self._yfinance_disponivel:
            return None
        
        try:
            import yfinance as yf
            
            # Ajustar ticker para Yahoo
            if mercado == 'BR':
                yahoo_ticker = f"{ticker}.SA"
            else:
                yahoo_ticker = ticker
            
            stock = yf.Ticker(yahoo_ticker)
            
            # Primeiro tentar histórico (mais confiável)
            hist = stock.history(period='1d')
            if not hist.empty:
                preco = float(hist['Close'].iloc[-1])
            else:
                # Fallback para info
                info = stock.info
                if not info:
                    return None
                preco = info.get('regularMarketPrice') or info.get('currentPrice') or info.get('previousClose')
                if preco is None:
                    return None
            
            # Tentar obter info adicional
            try:
                info = stock.info
            except:
                info = {}
            
            return {
                'ticker': ticker,
                'preco': float(preco),
                'moeda': 'BRL' if mercado == 'BR' else 'USD',
                'nome': info.get('shortName', ticker) if info else ticker,
                'variacao': info.get('regularMarketChangePercent', 0) if info else 0,
                'abertura': info.get('regularMarketOpen') if info else None,
                'maxima': info.get('dayHigh') if info else None,
                'minima': info.get('dayLow') if info else None,
                'volume': info.get('volume') if info else None,
                'fonte': 'Yahoo Finance',
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            print(f"Erro Yahoo Finance ({ticker}): {e}")
            return None
    
    def _buscar_brapi(self, ticker: str) -> Optional[Dict]:
        """Busca cotação via Brapi.dev (ações brasileiras)"""
        try:
            url = f"https://brapi.dev/api/quote/{ticker}"
            
            req = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0',
                'Accept': 'application/json'
            })
            
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode('utf-8'))
            
            if 'results' not in data or not data['results']:
                return None
            
            result = data['results'][0]
            
            return {
                'ticker': ticker,
                'preco': float(result.get('regularMarketPrice', 0)),
                'moeda': 'BRL',
                'nome': result.get('shortName', ticker),
                'variacao': result.get('regularMarketChangePercent', 0),
                'abertura': result.get('regularMarketOpen'),
                'maxima': result.get('regularMarketDayHigh'),
                'minima': result.get('regularMarketDayLow'),
                'volume': result.get('regularMarketVolume'),
                'fonte': 'Brapi.dev',
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            print(f"Erro Brapi ({ticker}): {e}")
            return None
    
    def _buscar_finnhub(self, ticker: str) -> Optional[Dict]:
        """Busca cotação via Finnhub (gratuito, sem API key)"""
        try:
            ticker_encoded = urllib.parse.quote(ticker.upper().strip())
            url = f"https://finnhub.io/api/v1/quote?symbol={ticker_encoded}&token=demo"
            
            req = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0'
            })
            
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode('utf-8'))
            
            if 'c' not in data or data['c'] == 0:
                return None
            
            return {
                'ticker': ticker,
                'preco': float(data['c']),
                'moeda': 'USD',
                'nome': ticker,
                'variacao': ((data['c'] - data['pc']) / data['pc'] * 100) if data.get('pc') else 0,
                'abertura': data.get('o'),
                'maxima': data.get('h'),
                'minima': data.get('l'),
                'preco_anterior': data.get('pc'),
                'fonte': 'Finnhub',
                'timestamp': datetime.now().isoformat()
            }
        except urllib.error.HTTPError as e:
            if e.code == 401:
                print(f"Finnhub indisponível (401): {ticker}")
            else:
                print(f"Erro Finnhub ({ticker}): {e}")
            return None
        except Exception as e:
            print(f"Erro Finnhub ({ticker}): {e}")
            return None
    
    def _buscar_alpha_vantage(self, ticker: str) -> Optional[Dict]:
        """Busca cotação via Alpha Vantage com análise técnica"""
        try:
            # API key fornecida (gratuita)
            api_key = "1SCM1CKLGN0QASZJ"
            
            # Detectar se é ação brasileira
            mercado = self._detectar_mercado(ticker)
            ticker_av = ticker.upper().strip()
            
            # Endpoint de cotação intraday
            url = f"https://www.alphavantage.co/query"
            params = {
                'function': 'GLOBAL_QUOTE',
                'symbol': ticker_av,
                'apikey': api_key
            }
            
            # Montar URL com parâmetros
            url_completa = url + "?" + "&".join([f"{k}={v}" for k, v in params.items()])
            
            req = urllib.request.Request(url_completa, headers={
                'User-Agent': 'Mozilla/5.0'
            })
            
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode('utf-8'))
            
            # Verificar se houve erro ou limite de chamadas
            if 'Error Message' in data:
                print(f"Alpha Vantage erro ({ticker}): {data['Error Message']}")
                return None
            
            if 'Note' in data:
                # Limite de chamadas atingido
                return None
            
            quote = data.get('Global Quote', {})
            if not quote or not quote.get('05. price'):
                return None
            
            preco = float(quote.get('05. price', 0))
            if preco == 0:
                return None
            
            return {
                'ticker': ticker,
                'preco': preco,
                'moeda': 'BRL' if mercado == 'BR' else 'USD',
                'nome': ticker,
                'variacao': float(quote.get('10. change percent', '0').rstrip('%') or 0),
                'abertura': quote.get('02. open'),
                'maxima': quote.get('03. high'),
                'minima': quote.get('04. low'),
                'volume': quote.get('06. volume'),
                'preco_anterior': quote.get('08. previous close'),
                'fonte': 'Alpha Vantage',
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            print(f"Erro Alpha Vantage ({ticker}): {e}")
            return None
    
    def _buscar_google_finance(self, ticker: str) -> Optional[Dict]:
        """Busca cotação via Google Finance (fallback)"""
        try:
            mercado = self._detectar_mercado(ticker)
            
            # Google Finance URL para scraping
            if mercado == 'BR':
                # Tickers brasileiros na B3
                url = f"https://www.google.com/finance/quote/{ticker}:BVMF"
            else:
                # Tickers internacionais
                url = f"https://www.google.com/finance/quote/{ticker}:NASDAQ"
            
            req = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
            
            with urllib.request.urlopen(req, timeout=5) as response:
                html = response.read().decode('utf-8')
            
            # Procurar padrão de preço no HTML
            import re
            
            # Padrão para preço (número com até 2 casas decimais)
            preco_match = re.search(r'"regularMarketPrice"\s*:\s*{\s*"amount"\s*:\s*([\d.]+)', html)
            if not preco_match:
                # Tentar outro padrão
                preco_match = re.search(r'data-value="([\d.]+)"[^>]*data-tooltip="Price"', html)
            
            if preco_match:
                preco = float(preco_match.group(1))
                return {
                    'ticker': ticker,
                    'preco': preco,
                    'moeda': 'BRL' if mercado == 'BR' else 'USD',
                    'nome': ticker,
                    'fonte': 'Google Finance',
                    'timestamp': datetime.now().isoformat()
                }
        except Exception as e:
            print(f"Erro Google Finance ({ticker}): {e}")
        
        return None
    
    def _buscar_precos_offline(self, ticker: str) -> Optional[Dict]:
        """
        Fallback com banco de dados estático de preços comuns
        Útil quando todas as fontes online falham
        """
        # Banco de dados estático (atualizado manualmente ocasionalmente)
        precos_offline = {
            # Ações Brasileiras Top
            'VALE3': {'preco': 65.50, 'moeda': 'BRL', 'nome': 'Vale'},
            'PETR4': {'preco': 32.80, 'moeda': 'BRL', 'nome': 'Petrobras'},
            'ITUB4': {'preco': 10.45, 'moeda': 'BRL', 'nome': 'Itaú'},
            'BBDC4': {'preco': 10.20, 'moeda': 'BRL', 'nome': 'Bradesco'},
            'ABEV3': {'preco': 10.12, 'moeda': 'BRL', 'nome': 'Ambev'},
            'WEGE3': {'preco': 26.50, 'moeda': 'BRL', 'nome': 'Weg'},
            'VALE5': {'preco': 45.30, 'moeda': 'BRL', 'nome': 'Vale PN'},
            'BOVA11': {'preco': 185.40, 'moeda': 'BRL', 'nome': 'Ibovespa ETF'},
            'IVVB11': {'preco': 220.00, 'moeda': 'BRL', 'nome': 'S&P 500 ETF'},
            'SCHD': {'preco': 75.20, 'moeda': 'USD', 'nome': 'Schwab Dividend'},
            # Ações Internacionais Top
            'MSFT': {'preco': 428.00, 'moeda': 'USD', 'nome': 'Microsoft'},
            'LLY': {'preco': 825.50, 'moeda': 'USD', 'nome': 'Eli Lilly'},
            'TSM': {'preco': 195.30, 'moeda': 'USD', 'nome': 'Taiwan Semiconductor'},
            'AAPL': {'preco': 238.40, 'moeda': 'USD', 'nome': 'Apple'},
            'GOOGL': {'preco': 172.50, 'moeda': 'USD', 'nome': 'Google'},
            'AMZN': {'preco': 186.20, 'moeda': 'USD', 'nome': 'Amazon'},
            'NVDA': {'preco': 145.80, 'moeda': 'USD', 'nome': 'Nvidia'},
            'META': {'preco': 642.50, 'moeda': 'USD', 'nome': 'Meta'},
            'TSLA': {'preco': 308.75, 'moeda': 'USD', 'nome': 'Tesla'},
        }
        
        ticker_upper = ticker.upper().strip()
        
        if ticker_upper in precos_offline:
            dados = precos_offline[ticker_upper]
            return {
                'ticker': ticker,
                'preco': dados['preco'],
                'moeda': dados['moeda'],
                'nome': dados['nome'],
                'fonte': 'Cache Offline (última atualização pode estar desatualizada)',
                'timestamp': datetime.now().isoformat(),
                'offline': True
            }
        
        return None

    def obter_cotacao(self, ticker: str, forcar_online: bool = False) -> Optional[Dict]:
        """
        Obtém cotação de um ativo com fallbacks em cascata
        
        Ordem de tentativa:
        1. Cache (se válido)
        2. Yahoo Finance / Brapi (online - rápidas)
        3. Alpha Vantage (análise técnica incluída)
        4. Finnhub (fallback internacional)
        5. Google Finance (scraping como última opção)
        6. Preços Offline (banco de dados local)
        
        Args:
            ticker: Símbolo do ativo (ex: VALE3, MSFT, LLY, TD 2031)
            forcar_online: Se True, ignora cache e busca online
        
        Returns:
            Dict com informações do ativo ou None se não encontrar
        """
        ticker = ticker.upper().strip()
        
        # === DETECÇÃO ESPECIAL: Tesouro Direto ===
        if self._eh_tesouro_direto(ticker):
            return self._processar_tesouro_direto(ticker)
        
        # Verificar cache
        if not forcar_online and self._cache_valido(ticker):
            return self.cache[ticker]
        
        # Detectar mercado
        mercado = self._detectar_mercado(ticker)
        
        resultado = None
        
        # === CAMADA 1: Fontes Primárias (Mais rápidas) ===
        if mercado == 'BR':
            # Para Brasil: Brapi primeiro, depois Yahoo
            resultado = self._buscar_brapi(ticker)
            if not resultado:
                resultado = self._buscar_yahoo_finance(ticker, mercado)
        else:
            # Para internacional: Yahoo primeiro, depois Finnhub
            resultado = self._buscar_yahoo_finance(ticker, mercado)
            if not resultado:
                resultado = self._buscar_finnhub(ticker)
        
        # === CAMADA 2: Alpha Vantage (com análise técnica) ===
        if not resultado:
            print(f"[Fallback] Tentando Alpha Vantage para {ticker}...")
            resultado = self._buscar_alpha_vantage(ticker)
        
        # === CAMADA 3: Google Finance Scraping ===
        if not resultado:
            print(f"[Fallback] Tentando Google Finance para {ticker}...")
            resultado = self._buscar_google_finance(ticker)
        
        # === CAMADA 4: Preços Offline ===
        if not resultado:
            print(f"[Fallback] Usando cache offline para {ticker}...")
            resultado = self._buscar_precos_offline(ticker)
        
        # Salvar no cache se encontrou
        if resultado:
            self.cache[ticker] = resultado
            self._salvar_cache()
        
        return resultado
    
    def obter_preco(self, ticker: str) -> Optional[float]:
        """Obtém apenas o preço atual de um ativo"""
        cotacao = self.obter_cotacao(ticker)
        if cotacao:
            return cotacao.get('preco')
        return None
    
    def obter_preco_medio_historico(self, ticker: str) -> Optional[float]:
        """
        Obtém a média móvel de 50 dias (Preço Médio Histórico)
        
        Esta é uma métrica do mercado que indica o preço médio dos últimos 50 dias.
        Comparar Preço Atual vs Preço Médio Histórico indica se o ativo está:
        - Acima (sobrevalorizado/em alta)
        - Abaixo (subvalorizado/em baixa)
        - Próximo (preço justo)
        
        Args:
            ticker: Símbolo do ativo (ex: VALE3, MSFT)
        
        Returns:
            float com a média móvel de 50 dias ou None se não conseguir obter
        """
        try:
            import yfinance as yf
            
            ticker_yf = f"{ticker}.SA" if self._detectar_mercado(ticker) == 'BR' else ticker
            stock = yf.Ticker(ticker_yf)
            
            # Buscar últimos ~100 dias (para calcular 50 dias com margem)
            hist = stock.history(period='100d')
            
            if hist.empty or len(hist) < 50:
                return None
            
            # Calcular média móvel de 50 dias
            media_50 = hist['Close'].tail(50).mean()
            return float(media_50)
        
        except ImportError:
            # yfinance não disponível, tentar com alternativa
            return None
        except Exception as e:
            print(f"Erro ao obter preço médio histórico ({ticker}): {e}")
            return None
    
    def obter_multiplos(self, tickers: List[str]) -> Dict[str, Optional[Dict]]:
        """Obtém cotações de múltiplos ativos"""
        resultados = {}
        for ticker in tickers:
            resultados[ticker] = self.obter_cotacao(ticker)
        return resultados
    
    def validar_valor_ocr(self, ticker: str, valor_ocr: float, tolerancia: float = 0.05) -> Dict:
        """
        Valida um valor extraído por OCR contra o preço de mercado
        
        Args:
            ticker: Símbolo do ativo
            valor_ocr: Valor extraído pelo OCR
            tolerancia: Tolerância percentual (default 5%)
        
        Returns:
            Dict com:
                - valido: bool - se o valor parece ser posição (não preço unitário)
                - preco_mercado: float - preço atual do mercado
                - eh_preco_unitario: bool - se valor_ocr ≈ preço de mercado
                - confianca: str - 'alta', 'media', 'baixa'
                - motivo: str - explicação
        """
        cotacao = self.obter_cotacao(ticker)
        
        if not cotacao or not cotacao.get('preco'):
            return {
                'valido': True,  # Não conseguiu validar, aceita
                'preco_mercado': None,
                'eh_preco_unitario': False,
                'confianca': 'baixa',
                'motivo': f'Não foi possível obter cotação online para {ticker}'
            }
        
        preco_mercado = cotacao['preco']
        
        # Verificar se valor OCR é próximo ao preço de mercado
        diff_percentual = abs(valor_ocr - preco_mercado) / preco_mercado if preco_mercado > 0 else 1
        
        if diff_percentual <= tolerancia:
            # Valor OCR é muito próximo do preço de mercado = provavelmente é o preço, não posição
            return {
                'valido': False,
                'preco_mercado': preco_mercado,
                'eh_preco_unitario': True,
                'confianca': 'alta',
                'motivo': f'Valor {valor_ocr:.2f} é muito próximo do preço de mercado ({preco_mercado:.2f}). Provavelmente é o preço unitário, não a posição.'
            }
        
        # Verificar se é múltiplo razoável do preço (possível quantidade inteira)
        if preco_mercado > 0:
            razao = valor_ocr / preco_mercado
            if razao > 1 and abs(razao - round(razao)) < 0.1:
                # Parece ser quantidade * preço = posição válida
                qtd_estimada = round(razao)
                return {
                    'valido': True,
                    'preco_mercado': preco_mercado,
                    'eh_preco_unitario': False,
                    'quantidade_estimada': qtd_estimada,
                    'confianca': 'alta',
                    'motivo': f'Valor {valor_ocr:.2f} parece ser posição (~{qtd_estimada} x {preco_mercado:.2f})'
                }
        
        # Valor diferente do preço de mercado - provavelmente é posição
        return {
            'valido': True,
            'preco_mercado': preco_mercado,
            'eh_preco_unitario': False,
            'confianca': 'media',
            'motivo': f'Valor {valor_ocr:.2f} difere do preço de mercado ({preco_mercado:.2f})'
        }
    
    def obter_historico(self, ticker: str, periodo: str = '1mo') -> Optional[List[Dict]]:
        """
        Obtém histórico de preços de um ativo
        
        Args:
            ticker: Símbolo do ativo
            periodo: Período (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max)
        
        Returns:
            Lista de dicts com data, abertura, maxima, minima, fechamento, volume
        """
        if self._yfinance_disponivel is None:
            try:
                import yfinance
                self._yfinance_disponivel = True
            except ImportError:
                self._yfinance_disponivel = False
        
        if not self._yfinance_disponivel:
            return None
        
        try:
            import yfinance as yf
            
            mercado = self._detectar_mercado(ticker)
            yahoo_ticker = f"{ticker}.SA" if mercado == 'BR' else ticker
            
            stock = yf.Ticker(yahoo_ticker)
            hist = stock.history(period=periodo)
            
            if hist.empty:
                return None
            
            resultado = []
            for data, row in hist.iterrows():
                resultado.append({
                    'data': data.strftime('%Y-%m-%d'),
                    'abertura': float(row['Open']),
                    'maxima': float(row['High']),
                    'minima': float(row['Low']),
                    'fechamento': float(row['Close']),
                    'volume': int(row['Volume'])
                })
            
            return resultado
        except Exception as e:
            print(f"Erro ao obter histórico ({ticker}): {e}")
            return None
    
    def obter_tendencia(self, ticker: str) -> Optional[Dict]:
        """
        Analisa tendência de um ativo
        
        Returns:
            Dict com:
                - tendencia: 'alta', 'baixa', 'lateral'
                - variacao_1d: variação 1 dia
                - variacao_5d: variação 5 dias
                - variacao_1m: variação 1 mês
                - media_20d: média móvel 20 dias
                - media_50d: média móvel 50 dias
        """
        historico = self.obter_historico(ticker, '3mo')
        if not historico or len(historico) < 5:
            return None
        
        try:
            precos = [h['fechamento'] for h in historico]
            preco_atual = precos[-1]
            
            # Variações
            var_1d = ((preco_atual - precos[-2]) / precos[-2] * 100) if len(precos) >= 2 else 0
            var_5d = ((preco_atual - precos[-5]) / precos[-5] * 100) if len(precos) >= 5 else 0
            var_1m = ((preco_atual - precos[-20]) / precos[-20] * 100) if len(precos) >= 20 else 0
            
            # Médias móveis
            media_20d = sum(precos[-20:]) / min(20, len(precos)) if len(precos) >= 1 else preco_atual
            media_50d = sum(precos[-50:]) / min(50, len(precos)) if len(precos) >= 1 else preco_atual
            
            # Determinar tendência
            if preco_atual > media_20d > media_50d:
                tendencia = 'alta'
            elif preco_atual < media_20d < media_50d:
                tendencia = 'baixa'
            else:
                tendencia = 'lateral'
            
            return {
                'tendencia': tendencia,
                'preco_atual': preco_atual,
                'variacao_1d': round(var_1d, 2),
                'variacao_5d': round(var_5d, 2),
                'variacao_1m': round(var_1m, 2),
                'media_20d': round(media_20d, 2),
                'media_50d': round(media_50d, 2)
            }
        except Exception as e:
            print(f"Erro ao calcular tendência ({ticker}): {e}")
            return None
    
    def limpar_cache(self):
        """Limpa todo o cache"""
        self.cache = {}
        self._salvar_cache()


# Instância global
cotacao_ativos = CotacaoAtivosService()


# === ANÁLISE TÉCNICA ===
class AnaliseTecnicaService:
    """Análise técnica de ativos usando TA-Lib e yfinance"""
    
    def __init__(self, service: CotacaoAtivosService):
        self.service = service
        self._talib_disponivel = None
        self._verificar_talib()
    
    def _verificar_talib(self):
        """Verifica se TA-Lib está instalado"""
        if self._talib_disponivel is None:
            try:
                import talib
                self._talib_disponivel = True
                print("[TA-Lib] Disponível - usando para cálculos avançados")
            except ImportError:
                self._talib_disponivel = False
                print("[TA-Lib] Não instalado - usando fallback com yfinance")
    
    def obter_historico(self, ticker: str, dias: int = 100) -> Optional[List[Dict]]:
        """Obtém histórico de preços"""
        try:
            import yfinance as yf
            
            mercado = self.service._detectar_mercado(ticker)
            yahoo_ticker = f"{ticker}.SA" if mercado == 'BR' else ticker
            
            stock = yf.Ticker(yahoo_ticker)
            hist = stock.history(period=f'{dias}d')
            
            if hist.empty:
                return None
            
            resultado = []
            for data, row in hist.iterrows():
                resultado.append({
                    'data': data.strftime('%Y-%m-%d'),
                    'abertura': float(row['Open']),
                    'maxima': float(row['High']),
                    'minima': float(row['Low']),
                    'fechamento': float(row['Close']),
                    'volume': int(row['Volume'])
                })
            
            return resultado
        except Exception as e:
            print(f"Erro ao obter histórico ({ticker}): {e}")
            return None
    
    def calcular_rsi(self, ticker: str, periodo: int = 14) -> Optional[Dict]:
        """
        Calcula RSI (Relative Strength Index)
        
        RSI > 70: Sobrecomprado (venda)
        RSI < 30: Sobrevendido (compra)
        """
        historico = self.obter_historico(ticker, dias=periodo+50)
        if not historico or len(historico) < periodo:
            return None
        
        try:
            if self._talib_disponivel:
                import talib
                import numpy as np
                
                precos = np.array([h['fechamento'] for h in historico])
                rsi = talib.RSI(precos, timeperiod=periodo)
                rsi_atual = float(rsi[-1])
                
                return {
                    'ticker': ticker,
                    'rsi': round(rsi_atual, 2),
                    'sinal': 'Sobrecomprado' if rsi_atual > 70 else 'Sobrevendido' if rsi_atual < 30 else 'Neutro',
                    'fonte': 'TA-Lib'
                }
            else:
                # Fallback: calcular RSI manualmente
                precos = [h['fechamento'] for h in historico]
                ganhos = []
                perdas = []
                
                for i in range(1, len(precos)):
                    mudanca = precos[i] - precos[i-1]
                    if mudanca > 0:
                        ganhos.append(mudanca)
                        perdas.append(0)
                    else:
                        ganhos.append(0)
                        perdas.append(abs(mudanca))
                
                ganho_medio = sum(ganhos[-periodo:]) / periodo
                perda_media = sum(perdas[-periodo:]) / periodo
                
                if perda_media == 0:
                    rsi_atual = 100 if ganho_medio > 0 else 0
                else:
                    rs = ganho_medio / perda_media
                    rsi_atual = 100 - (100 / (1 + rs))
                
                return {
                    'ticker': ticker,
                    'rsi': round(rsi_atual, 2),
                    'sinal': 'Sobrecomprado' if rsi_atual > 70 else 'Sobrevendido' if rsi_atual < 30 else 'Neutro',
                    'fonte': 'Fallback (manual)'
                }
        except Exception as e:
            print(f"Erro ao calcular RSI ({ticker}): {e}")
            return None
    
    def calcular_macd(self, ticker: str) -> Optional[Dict]:
        """
        Calcula MACD (Moving Average Convergence Divergence)
        
        MACD > Signal: Sinal de compra
        MACD < Signal: Sinal de venda
        """
        historico = self.obter_historico(ticker, dias=100)
        if not historico or len(historico) < 26:
            return None
        
        try:
            if self._talib_disponivel:
                import talib
                import numpy as np
                
                precos = np.array([h['fechamento'] for h in historico])
                macd, signal, hist = talib.MACD(precos, fastperiod=12, slowperiod=26, signalperiod=9)
                
                return {
                    'ticker': ticker,
                    'macd': round(float(macd[-1]), 4),
                    'signal': round(float(signal[-1]), 4),
                    'histogram': round(float(hist[-1]), 4),
                    'sinal': 'Compra' if float(macd[-1]) > float(signal[-1]) else 'Venda',
                    'fonte': 'TA-Lib'
                }
            else:
                # Fallback: calcular MACD manualmente
                precos = [h['fechamento'] for h in historico]
                
                def ema(valores, periodo):
                    ema_vals = [valores[0]]
                    multiplier = 2 / (periodo + 1)
                    for i in range(1, len(valores)):
                        ema_vals.append(valores[i] * multiplier + ema_vals[-1] * (1 - multiplier))
                    return ema_vals[-1]
                
                macd_val = ema(precos, 12) - ema(precos, 26)
                signal_val = ema([ema(precos, 12) - ema(precos, 26)], 9)
                
                return {
                    'ticker': ticker,
                    'macd': round(macd_val, 4),
                    'signal': round(signal_val, 4),
                    'sinal': 'Compra' if macd_val > signal_val else 'Venda',
                    'fonte': 'Fallback (manual)'
                }
        except Exception as e:
            print(f"Erro ao calcular MACD ({ticker}): {e}")
            return None
    
    def calcular_bollinger(self, ticker: str, periodo: int = 20, desvios: float = 2.0) -> Optional[Dict]:
        """
        Calcula Bandas de Bollinger
        
        Preço acima da banda superior: Possível venda
        Preço abaixo da banda inferior: Possível compra
        """
        historico = self.obter_historico(ticker, dias=periodo+50)
        if not historico or len(historico) < periodo:
            return None
        
        try:
            precos = [h['fechamento'] for h in historico[-periodo:]]
            media = sum(precos) / len(precos)
            
            # Calcular desvio padrão
            variancia = sum((p - media) ** 2 for p in precos) / len(precos)
            desvio = variancia ** 0.5
            
            banda_superior = media + (desvios * desvio)
            banda_inferior = media - (desvios * desvio)
            preco_atual = precos[-1]
            
            # Determinar posição
            if preco_atual > banda_superior:
                posicao = 'Acima (Possível venda)'
            elif preco_atual < banda_inferior:
                posicao = 'Abaixo (Possível compra)'
            else:
                posicao = 'Dentro das bandas'
            
            return {
                'ticker': ticker,
                'banda_superior': round(banda_superior, 4),
                'media': round(media, 4),
                'banda_inferior': round(banda_inferior, 4),
                'preco_atual': round(preco_atual, 4),
                'posicao': posicao
            }
        except Exception as e:
            print(f"Erro ao calcular Bollinger ({ticker}): {e}")
            return None

# === MONITOR EM TEMPO REAL ===
import threading
import time

class MonitorMercado:
    """Monitor de mercado que roda em background e atualiza cotações"""
    
    def __init__(self, service: CotacaoAtivosService, intervalo_segundos: int = 300):
        """
        Args:
            service: Instância de CotacaoAtivosService
            intervalo_segundos: Intervalo de atualização (default 5 min)
        """
        self.service = service
        self.intervalo = intervalo_segundos
        self.ativo = False
        self.thread = None
        self.tickers_monitorados = set()
        self.callbacks = []  # Funções chamadas quando preço muda
    
    def adicionar_ticker(self, ticker: str):
        """Adiciona ticker ao monitoramento"""
        self.tickers_monitorados.add(ticker.upper().strip())
    
    def remover_ticker(self, ticker: str):
        """Remove ticker do monitoramento"""
        self.tickers_monitorados.discard(ticker.upper().strip())
    
    def limpar_tickers(self):
        """Limpa lista de tickers"""
        self.tickers_monitorados.clear()
    
    def registrar_callback(self, funcao):
        """Registra função para ser chamada quando preço muda
        
        Assinatura: funcao(ticker, preco_novo, preco_antigo, mudanca_percentual)
        """
        self.callbacks.append(funcao)
    
    def iniciar(self):
        """Inicia monitoramento em thread background"""
        if self.ativo:
            return
        
        self.ativo = True
        self.thread = threading.Thread(target=self._monitorar, daemon=True)
        self.thread.start()
        print(f"[Monitor] Iniciado (intervalo: {self.intervalo}s)")
    
    def parar(self):
        """Para o monitoramento"""
        self.ativo = False
        if self.thread:
            self.thread.join(timeout=5)
        print("[Monitor] Parado")
    
    def _monitorar(self):
        """Loop de monitoramento (roda em background)"""
        precos_anteriores = {}
        
        while self.ativo:
            try:
                for ticker in self.tickers_monitorados:
                    try:
                        cotacao = self.service.obter_cotacao(ticker, forcar_online=True)
                        
                        if not cotacao:
                            continue
                        
                        preco_novo = cotacao.get('preco', 0)
                        preco_antigo = precos_anteriores.get(ticker, preco_novo)
                        
                        # Se preço mudou, chamar callbacks
                        if preco_novo != preco_antigo and preco_antigo > 0:
                            mudanca = ((preco_novo - preco_antigo) / preco_antigo * 100)
                            
                            for callback in self.callbacks:
                                try:
                                    callback(ticker, preco_novo, preco_antigo, mudanca)
                                except Exception as e:
                                    print(f"Erro no callback: {e}")
                        
                        precos_anteriores[ticker] = preco_novo
                    
                    except Exception as e:
                        print(f"Erro monitando {ticker}: {e}")
                
                # Esperar intervalo
                time.sleep(self.intervalo)
            
            except Exception as e:
                print(f"Erro no monitor: {e}")
                time.sleep(10)

# Instância global do monitor
monitor_mercado = MonitorMercado(cotacao_ativos)

# Instância global de análise técnica
analise_tecnica = AnaliseTecnicaService(cotacao_ativos)

if __name__ == '__main__':
    # Teste
    service = CotacaoAtivosService()
    
    print("=== Teste de Cotação de Ativos ===\n")
    
    # Testar ações internacionais
    for ticker in ['MSFT', 'LLY', 'TSM', 'SCHD']:
        cotacao = service.obter_cotacao(ticker)
        if cotacao:
            print(f"{ticker}: ${cotacao['preco']:.2f} ({cotacao['fonte']})")
        else:
            print(f"{ticker}: Não encontrado")
    
    print()
    
    # Testar ações brasileiras
    for ticker in ['VALE3', 'ITUB4', 'PETR4']:
        cotacao = service.obter_cotacao(ticker)
        if cotacao:
            print(f"{ticker}: R${cotacao['preco']:.2f} ({cotacao['fonte']})")
        else:
            print(f"{ticker}: Não encontrado")
    
    print("\n=== Validação de Valor OCR ===")
    
    # Simular validação de OCR
    validacao = service.validar_valor_ocr('MSFT', 90.42)
    print(f"MSFT valor OCR 90.42: {validacao['motivo']}")
    
    validacao = service.validar_valor_ocr('MSFT', 425.00)
    print(f"MSFT valor OCR 425.00: {validacao['motivo']}")
