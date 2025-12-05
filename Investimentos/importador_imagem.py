"""
Extrator de dados de investimentos a partir de imagens (screenshots)
Usa OCR (Pytesseract) ou IA (LLaVA via Ollama) para ler texto de prints de tela

Validação inteligente:
- Usa cotações online para validar se valor é preço unitário ou posição
- Se valor OCR ≈ preço de mercado → provavelmente é preço unitário, não posição
"""

import re
import os
import tempfile
import json
import subprocess
from typing import Dict, List, Tuple, Optional
import time

class ImportadorImagem:
    """Importa dados de imagens usando OCR"""
    
    def __init__(self):
        self.pytesseract_disponivel = False
        self.cv2_disponivel = False
        self.pil_disponivel = False
        self._last_ocr_matches = []
        self._perfil_corretora = None
        self._config_perfil = None
        self._cotacao_service = None
        self._validar_online = True  # Validar valores contra cotações online
        
        try:
            import pytesseract
            self.pytesseract_disponivel = True
            self.pytesseract = pytesseract
        except ImportError:
            pass
        
        try:
            import cv2
            self.cv2_disponivel = True
            self.cv2 = cv2
        except ImportError:
            pass
        
        try:
            from PIL import Image
            self.pil_disponivel = True
            self.Image = Image
        except ImportError:
            pass
    
    def set_perfil_corretora(self, nome_corretora: str):
        """Define o perfil de corretora a ser usado para parsing"""
        try:
            from perfis_corretora import gerenciador_perfis
            self._perfil_corretora = nome_corretora
            self._config_perfil = gerenciador_perfis.obter_config_parsing(nome_corretora)
        except ImportError:
            self._perfil_corretora = None
            self._config_perfil = None
    
    def _get_cotacao_service(self):
        """Obtém instância do serviço de cotação de ativos (lazy load)"""
        if self._cotacao_service is None:
            try:
                from cotacao_ativos import cotacao_ativos
                self._cotacao_service = cotacao_ativos
            except ImportError:
                self._cotacao_service = False  # Marca como indisponível
        return self._cotacao_service if self._cotacao_service else None
    
    def _validar_valor_contra_mercado(self, ticker: str, valor: float) -> Dict:
        """
        Valida se o valor extraído é posição ou preço unitário
        
        Retorna:
            Dict com 'valido', 'eh_preco_unitario', 'preco_mercado', 'motivo'
        """
        service = self._get_cotacao_service()
        if not service or not self._validar_online:
            return {'valido': True, 'eh_preco_unitario': False, 'preco_mercado': None}
        
        try:
            return service.validar_valor_ocr(ticker, valor, tolerancia=0.05)
        except Exception as e:
            return {'valido': True, 'eh_preco_unitario': False, 'preco_mercado': None, 'erro': str(e)}
    
    def _obter_preco_mercado(self, ticker: str) -> Optional[float]:
        """Obtém preço de mercado atual de um ticker"""
        service = self._get_cotacao_service()
        if not service:
            return None
        try:
            return service.obter_preco(ticker)
        except:
            return None
    
    def _get_stop_words_perfil(self) -> set:
        """Obtém stop words do perfil atual"""
        if self._config_perfil:
            return set(self._config_perfil.get('stop_words', []))
        return set()
    
    def _get_tickers_conhecidos_perfil(self) -> set:
        """Obtém tickers conhecidos do perfil atual"""
        if self._config_perfil:
            patterns = self._config_perfil.get('ticker_patterns', {})
            return set(patterns.get('tickers_conhecidos', []))
        return set()
    
    def _get_layout_perfil(self) -> dict:
        """Obtém configuração de layout do perfil"""
        if self._config_perfil:
            return self._config_perfil.get('layout', {})
        return {'tipo': 'auto'}
    
    def _get_regras_perfil(self) -> dict:
        """Obtém regras de extração do perfil"""
        if self._config_perfil:
            return self._config_perfil.get('regras', {})
        return {}
    
    def _usar_llava_ollama(self, caminho_imagem: str) -> str:
        """
        Usa LLaVA (via Ollama HTTP API) para extrair dados de investimentos de uma imagem
        Com fallback para modelo mais leve se timeout
        
        Usa HTTP POST ao invés de CLI subprocess para melhor controle de encoding
        """
        try:
            import base64
            import json as json_lib
        except ImportError:
            return None
        
        # Converter imagem para base64 (Ollama suporta .jfif, .jfeg, .jpg, .png)
        try:
            with open(caminho_imagem, 'rb') as f:
                imagem_b64 = base64.b64encode(f.read()).decode('utf-8')
        except:
            return None
        
        # Prompt especializado para prints de corretoras
        prompt = """Você está analisando screenshots de aplicativos de corretoras de investimento (XP Investimentos, Nomade, Banco XP, etc).

Estes prints mostram carteiras de investimentos com tickers (símbolos de ações) e seus valores.
NÃO há padronização entre diferentes corretoras - cada uma tem seu próprio layout e forma de apresentar os dados.

Por favor, extraia APENAS os seguintes dados estruturados:
1. TICKERS: símbolos de ações/ativos (ex: LLY, LMT, ITUB3, SCHD, LFT, etc)
2. VALORES: o preço unitário ou valor investido de cada ativo
3. MOEDAS: a moeda utilizada (BRL para Real, USD para Dólar, etc)

Retorne APENAS um JSON válido com esta estrutura:
{
  "ativos": [
    {"ticker": "SYMBOL", "valor": 123.45, "moeda": "BRL"},
    {"ticker": "SYMBOL2", "valor": 98.37, "moeda": "USD"}
  ]
}

Se não conseguir identificar com segurança, deixe o array vazio.
Não inclua explicações, só o JSON."""

        # Tentar modelos de visão (moondream é mais rápido que llava/bakllava)
        # Fallback para modelos de texto se visão falhar
        modelos = ['moondream', 'bakllava', 'phi']
        
        for modelo in modelos:
            try:
                # Tentar usar urllib se requests não está disponível
                try:
                    import urllib.request
                    import urllib.error
                    
                    # Montar payload JSON
                    payload = {
                        "model": modelo,
                        "prompt": prompt,
                        "images": [imagem_b64],
                        "stream": False
                    }
                    
                    # Fazer request POST
                    request_data = json_lib.dumps(payload).encode('utf-8')
                    req = urllib.request.Request(
                        'http://localhost:11434/api/generate',
                        data=request_data,
                        headers={'Content-Type': 'application/json'}
                    )
                    
                    with urllib.request.urlopen(req, timeout=30) as response:
                        response_json = json_lib.loads(response.read().decode('utf-8'))
                        if 'response' in response_json:
                            response_text = response_json['response'].strip()
                            # Procurar JSON na resposta
                            json_match = re.search(r'\{[^{}]*"ativos"[^{}]*\}', response_text, re.DOTALL)
                            if json_match:
                                return json_match.group(0)
                except (urllib.error.URLError, urllib.error.HTTPError):
                    # Ollama não está rodando na porta padrão
                    continue
                except Exception:
                    # Tentar próximo modelo
                    continue
                    
            except Exception:
                continue
        
        return None
    
    def importar_carteira(self, caminho_imagem: str) -> Dict[str, List[Dict]]:
        """
        Importa carteira de investimentos a partir de imagem (screenshot)
        
        Estratégia:
        1. Tenta usar LLaVA (IA de visão) via Ollama - mais robusta
        2. Se falhar ou timeout, usa OCR (Tesseract) - fallback
        
        Suporta: PNG, JPG, JPEG, BMP, JIFF, JFIF
        
        Retorna:
            Dict com estrutura {corretora: [investimentos]}
        """
        # Estratégia 1: Tentar LLaVA via Ollama PRIMEIRO (suporta .jfif nativo, sem conversão)
        json_resultado = self._usar_llava_ollama(caminho_imagem)
        
        if json_resultado:
            try:
                dados = json.loads(json_resultado)
                if 'ativos' in dados and dados['ativos']:
                    return self._processar_resultado_llava(dados)
            except json.JSONDecodeError:
                pass  # Fallback para OCR
        
        # Estratégia 2: Fallback para OCR (Tesseract)
        # Aqui SIM precisa converter JIFF→JPG porque Tesseract tem limitações
        caminho_processado = caminho_imagem
        temp_arquivo = None
        
        if caminho_imagem.lower().endswith(('.jiff', '.jfif')):
            caminho_processado, temp_arquivo = self._converter_jiff_para_jpg(caminho_imagem)
        
        try:
            if not self.pytesseract_disponivel:
                raise ImportError(
                    "Nenhum método de leitura disponível. "
                    "Instale Ollama+LLaVA ou Tesseract+Pytesseract"
                )
            
            # Ler imagem
            if self.pil_disponivel:
                imagem = self.Image.open(caminho_processado)
            else:
                raise ImportError("PIL/Pillow não está instalado. Instale: pip install pillow")
            
            # Extrair texto usando OCR
            try:
                texto = self.pytesseract.image_to_string(imagem, lang='por+eng')
                return self._processar_texto_ocr(texto, imagem)
            except Exception as e:
                erro_msg = str(e)
                if 'tesseract' in erro_msg.lower() or 'not in path' in erro_msg.lower():
                    raise RuntimeError(
                        "Tesseract não está instalado ou não está no PATH do sistema.\n"
                        "Para usar OCR, instale:\n"
                        "1. Tesseract-OCR: https://github.com/UB-Mannheim/tesseract/wiki\n"
                        "2. Python packages: pip install pytesseract pillow opencv-python"
                    )
                else:
                    raise RuntimeError(f"Erro ao executar OCR: {e}")
            
        finally:
            # Limpar arquivo temporário se foi criado
            if temp_arquivo and os.path.exists(temp_arquivo):
                try:
                    os.remove(temp_arquivo)
                except:
                    pass
    
    def _converter_jiff_para_jpg(self, caminho_jiff: str) -> Tuple[str, str]:
        """
        Converte arquivo .jiff/.jfif para JPG temporário para Tesseract processar
        
        Retorna:
            Tupla (caminho_arquivo_convertido, caminho_temp_para_limpeza)
        """
        if not self.pil_disponivel:
            raise ImportError(
                "PIL/Pillow não está instalado. Para usar .jiff, instale: pip install pillow"
            )
        
        try:
            # Abrir imagem JIFF
            imagem = self.Image.open(caminho_jiff)
            
            # Converter para RGB se necessário (alguns .jiff podem ter alpha channel)
            if imagem.mode in ('RGBA', 'LA', 'P'):
                imagem = imagem.convert('RGB')
            
            # Criar arquivo temporário JPG
            temp_fd, temp_path = tempfile.mkstemp(suffix='.jpg', prefix='jiff_convert_')
            os.close(temp_fd)
            
            # Salvar como JPG
            imagem.save(temp_path, 'JPEG', quality=95)
            
            return temp_path, temp_path
        except Exception as e:
            raise RuntimeError(f"Erro ao converter .jiff para JPG: {e}")
    
    def _processar_resultado_llava(self, dados: dict) -> Dict[str, List[Dict]]:
        """Processa resultado do LLaVA e converte para formato padrão"""
        corretoras = {}
        corretora_padrao = "Importado de Imagem (IA)"
        corretoras[corretora_padrao] = []
        
        if 'ativos' not in dados:
            raise ValueError("Resposta do LLaVA não contém campo 'ativos'")
        
        for ativo_info in dados['ativos']:
            if not isinstance(ativo_info, dict):
                continue
            
            ticker = ativo_info.get('ticker', '').upper()
            valor = ativo_info.get('valor')
            moeda = ativo_info.get('moeda', 'BRL').upper()
            
            # Validações
            if not ticker or not isinstance(valor, (int, float)):
                continue
            
            try:
                valor_float = float(valor)
                if valor_float <= 0:
                    continue
            except (ValueError, TypeError):
                continue
            
            # Criar investimento
            investimento = {
                'ativo': ticker,
                'valor_investido': valor_float,
                'valor_atual': valor_float,
                'preco_medio': valor_float,
                'quantidade': 1,
                'moeda': moeda if moeda in ['BRL', 'USD', 'EUR'] else 'BRL',
                'tipo': self._classificar_tipo(ticker),
                'data_compra': '',
                'corretora': corretora_padrao,
                'observacoes': 'Importado de imagem (IA/LLaVA)'
            }
            corretoras[corretora_padrao].append(investimento)
        
        if not corretoras[corretora_padrao]:
            raise ValueError("Nenhum investimento válido encontrado na resposta do LLaVA")
        
        return corretoras
    
    def _processar_texto_ocr(self, texto: str, imagem=None) -> Dict[str, List[Dict]]:
        """Processa texto extraído por OCR para encontrar investimentos
        
        Estratégia:
        1. Detectar tipo de tela (overview, detail, etf_list)
        2. Se tela de detalhe, usar padrões específicos
        3. Caso contrário, usar OCR posicional
        4. Fallback para busca por linha
        
        NOTA: O OCR pode quebrar as linhas, então ticker/quantidade/valores podem estar distantes.
        """
        corretoras = {}
        corretora_padrao = "Importado de Imagem"
        corretoras[corretora_padrao] = []
        
        # Detectar tipo de tela
        tipo_tela = self._detectar_tipo_tela(texto)
        
        # Se é tela de detalhe, tentar extrair campos específicos primeiro
        if tipo_tela == 'detail':
            # Encontrar ticker na tela de detalhe
            linhas = texto.split('\n')
            ticker_encontrado = None
            for linha in linhas:
                linha = linha.strip()
                if re.match(r'^[A-Z]{2,5}$', linha):
                    ticker_encontrado = linha
                    break
            
            if ticker_encontrado:
                campos = self._extrair_campos_detalhados(texto, ticker_encontrado)
                if campos.get('posicao') or campos.get('valor_aplicado'):
                    # Detectar moeda pelo texto
                    moeda = 'USD' if 'US$' in texto or 'USS' in texto else 'BRL'
                    
                    investimento = {
                        'ativo': ticker_encontrado,
                        'valor_investido': campos.get('valor_aplicado', campos.get('posicao', 0)),
                        'valor_atual': campos.get('posicao', campos.get('valor_aplicado', 0)),
                        'preco_medio': campos.get('preco_medio', 0),
                        'quantidade': campos.get('quantidade', 1),
                        'moeda': moeda,
                        'tipo': self._classificar_tipo(ticker_encontrado),
                        'data_compra': '',
                        'corretora': corretora_padrao,
                        'observacoes': f'Importado de imagem (OCR - tela detalhe)'
                    }
                    corretoras[corretora_padrao].append(investimento)
                    return corretoras
        
        # Tentar OCR posicional (mais preciso)
        if imagem is not None:
            posicoes = self._processar_texto_ocr_por_posicao(imagem)
            if posicoes:
                corretoras[corretora_padrao] = posicoes
                return corretoras

        linhas = texto.split('\n')
        
        # Padrão para detectar ticker isolado (ex: "LLY" ou "LMT")
        pattern_ticker = re.compile(r'^([A-Z]{2,6})$')
        # Padrão para detectar valor em qualquer moeda
        # Procura: USS 19,76 | US$ 98,37 | R$ 1.245,63 | etc.
        pattern_valor = re.compile(r'(?:USS|US\$|R\$)\s+([\d.,]+)', re.IGNORECASE)
        
        # Encontrar todos os tickers
        tickers_encontrados = []
        for i, linha in enumerate(linhas):
            match_ticker = pattern_ticker.match(linha.strip())
            if match_ticker:
                ticker = match_ticker.group(1)
                tickers_encontrados.append((i, ticker))
        
        # Encontrar todos os valores
        valores_encontrados = []
        for i, linha in enumerate(linhas):
            match_valor = pattern_valor.search(linha)
            if match_valor:
                valor_str = match_valor.group(1)
                try:
                    # Normalizar: remover pontos (separador de milhares) e trocar vírgula por ponto
                    if ',' in valor_str and '.' in valor_str:
                        # Tem ambos: ponto é separador de milhares, vírgula é decimal
                        valor_normalizado = valor_str.replace('.', '').replace(',', '.')
                    else:
                        # Tem só vírgula ou só ponto
                        valor_normalizado = valor_str.replace(',', '.')
                    
                    valor_float = float(valor_normalizado)
                    # Manter valores realistas (não é preço se < 0.01 ou > 1000000)
                    if 0.01 <= valor_float <= 1000000:
                        valores_encontrados.append((i, valor_float, valor_str))
                except:
                    pass
        
        # Associar cada ticker aos valores próximos com validação matemática
        # Processar tickers em ordem de sua linha (primeiro ticker processa primeiro)
        valores_usados = set()
        
        for linha_ticker, ticker in tickers_encontrados:
            # Coletar valores próximos (procurar APÓS o ticker, até 25 linhas)
            candidatos = []
            for idx, (linha_valor, valor, valor_str) in enumerate(valores_encontrados):
                if idx in valores_usados:
                    continue
                
                # Valor DEVE estar APÓS o ticker
                if linha_valor > linha_ticker:
                    distancia = linha_valor - linha_ticker
                    if distancia <= 25:  # Janela de busca ampla para layouts variados
                        candidatos.append((distancia, idx, linha_valor, valor, valor_str))
            
            # Ordenar por distância
            candidatos.sort(key=lambda x: x[0])
            
            if not candidatos:
                continue
            
            # Tentar validar com matemática: preço × quantidade = valor_investido
            valor_escolhido = None
            idx_valor_escolhido = None
            
            # Se tem pelo menos 3 candidatos, tentar validar relações matemáticas
            if len(candidatos) >= 3:
                for i, (dist1, idx1, linha1, valor1, str1) in enumerate(candidatos[:5]):
                    for j, (dist2, idx2, linha2, valor2, str2) in enumerate(candidatos[i+1:5], start=i+1):
                        for k, (dist3, idx3, linha3, valor3, str3) in enumerate(candidatos[j+1:6], start=j+1):
                            # Testar se valor1 × valor2 ≈ valor3 (com tolerância de 5%)
                            if valor3 > 0:
                                produto = valor1 * valor2
                                erro_relativo = abs(produto - valor3) / valor3
                                if erro_relativo < 0.05:
                                    # Achamos a relação! valor1 é preço, valor2 é quantidade, valor3 é investido
                                    valor_escolhido = valor1
                                    idx_valor_escolhido = idx1
                                    break
                            
                            # Ou valor2 × valor3 ≈ valor1
                            if valor1 > 0:
                                produto = valor2 * valor3
                                erro_relativo = abs(produto - valor1) / valor1
                                if erro_relativo < 0.05:
                                    valor_escolhido = valor2
                                    idx_valor_escolhido = idx2
                                    break
                        
                        if valor_escolhido:
                            break
                    
                    if valor_escolhido:
                        break
            
            # Se não encontrou relação matemática, usar lógica de layout inteligente
            if valor_escolhido is None and candidatos:
                # ESTRATÉGIA INTELIGENTE:
                # Analisar distribuição dos candidatos:
                # - Se há 2+ valores próximos entre si (diferença < 2), indicam valores repetidos na página
                # - Neste caso, escolher o MAIOR ou MENOR dependendo do padrão
                # - Valores longe um do outro provavelmente são de ativos diferentes
                
                # Agrupar candidatos por similaridade
                grupos = []
                candidatos_ordenados = sorted(candidatos, key=lambda x: x[3])  # Ordenar por valor
                
                grupo_atual = [candidatos_ordenados[0]]
                for cand in candidatos_ordenados[1:]:
                    valor_cand = cand[3]
                    valor_anterior = grupo_atual[-1][3]
                    
                    # Se valores estão próximos (< 3% de diferença), pertence ao mesmo grupo
                    if valor_cand > 0 and abs(valor_cand - valor_anterior) / valor_anterior < 0.03:
                        grupo_atual.append(cand)
                    else:
                        grupos.append(grupo_atual)
                        grupo_atual = [cand]
                
                grupos.append(grupo_atual)
                
                # Estratégia: 
                # 1. Se há múltiplos grupos, escolher o PRIMEIRO (mais próximo do ticker)
                # 2. Dentro de um grupo, escolher o MAIOR valor (raramente valor investido é menor que preço)
                # 3. Se houver empate, usar distância
                
                # Pega o primeiro grupo (valores mais próximos do ticker)
                grupo_selecionado = grupos[0]
                grupo_selecionado.sort(key=lambda x: (-x[3], x[0]))  # Maior valor, depois menor distância
                
                distancia, idx, linha, valor, valor_str = grupo_selecionado[0]
                valor_escolhido = valor
                idx_valor_escolhido = idx
            
            # Se encontrou, salvar
            if valor_escolhido is not None and idx_valor_escolhido is not None:
                valores_usados.add(idx_valor_escolhido)
                investimento = {
                    'ativo': ticker,
                    'valor_investido': valor_escolhido,
                    'valor_atual': valor_escolhido,
                    'preco_medio': valor_escolhido,
                    'quantidade': 1,
                    'moeda': self._detectar_moeda(ticker),
                    'tipo': self._classificar_tipo(ticker),
                    'data_compra': '',
                    'corretora': corretora_padrao,
                    'observacoes': 'Importado de imagem (OCR)'
                }
                corretoras[corretora_padrao].append(investimento)
        
        # Validar se encontrou algo
        total_ativos = sum(len(v) for v in corretoras.values())
        if total_ativos == 0:
            raise ValueError("Nenhum investimento encontrado na imagem")
        
        return corretoras

    def _processar_texto_ocr_por_posicao(self, imagem) -> List[Dict]:
        """Tenta associar tickers e valores usando a posição das palavras extraídas."""
        if imagem is None or not self.pytesseract_disponivel:
            return []

        try:
            Output = getattr(self.pytesseract, 'Output', None)
            if Output is None:
                from pytesseract import Output as PytOutput
                Output = PytOutput

            dados = self.pytesseract.image_to_data(imagem, lang='por+eng', output_type=Output.DICT)
        except Exception:
            return []

        palavras = []
        num_items = len(dados.get('text', []))
        for idx in range(num_items):
            texto = dados['text'][idx].strip()
            if not texto:
                continue
            try:
                conf = float(dados['conf'][idx])
            except (ValueError, TypeError):
                conf = -1
            if conf < 15:
                continue

            palavras.append({
                'text': texto,
                'x': dados['left'][idx],
                'y': dados['top'][idx],
                'w': dados['width'][idx],
                'h': dados['height'][idx],
                'conf': conf,
                'line': dados.get('line_num', [0] * num_items)[idx]
            })

        linha_moedas: Dict[int, str] = {}
        for palavra in palavras:
            upper = palavra['text'].upper()
            if any(tok in upper for tok in ['US$', 'USS', 'USD']):
                linha_moedas.setdefault(palavra['line'], 'USD')
            elif any(tok in upper for tok in ['R$', 'BRL']):
                linha_moedas.setdefault(palavra['line'], 'BRL')
            elif 'EUR' in upper:
                linha_moedas.setdefault(palavra['line'], 'EUR')

        pattern_ticker = re.compile(r'^[A-Z]{2,6}$')
        # Tickers brasileiros podem ter números no final (ex: ITUB3, VALE3)
        pattern_ticker_br = re.compile(r'^[A-Z]{4}\d{1,2}$')
        
        # Tickers conhecidos de 2-3 letras (válidos) - base + perfil
        tickers_validos_curtos = {
            'LLY', 'LMT', 'TSM', 'NEM', 'SPY', 'QQQ', 'VTI', 'VOO', 'IVV', 'DIA',
            'AMD', 'IBM', 'GE', 'GM', 'F', 'T', 'V', 'MA', 'JPM', 'BAC', 'WFC',
            'XOM', 'CVX', 'COP', 'SLB', 'HAL', 'OXY', 'MRO', 'DVN', 'EOG', 'PXD'
        }
        # Adicionar tickers do perfil
        tickers_validos_curtos.update(self._get_tickers_conhecidos_perfil())
        
        # Stop words base + perfil
        stop_words = {
            'VALOR', 'PREGO', 'UNID', 'HA', 'USS', 'US', 'PRECO', 'TOTAL', 'MEDIA', 'PAGO', 'CORP', 'MDIO',
            'RENDIMENTO', 'RENT', 'RENTABILIDADE', 'QUANTIDADE', 'FRAÇÃO', 'FRAÇÃODO', 'QTDE', 'COTA', 'MOEDA', 
            'POSICAO', 'POSIÇÃO', 'COMPRAR', 'VENDER', 'ATIVOS', 'SEUS', 'ETFS', 'AJUDA', 'PARA', 'SUAS', 'ACES',
            'COM', 'SCHWAB', 'STRATEGIC', 'DIVID', 'MERCADO', 'FECHADO', 'DETALHE', 'PRODUTO',
            # Palavras comuns de 2-3 letras que não são tickers
            'DO', 'DA', 'DE', 'CO', 'EM', 'NO', 'NA', 'OU', 'SE', 'UM', 'TR', 'AA', 'AO',
            'IM', 'PP', 'RJ', 'RS', 'SP', 'MG', 'PR', 'SC', 'BA', 'CE', 'PE', 'GO',  # Estados BR
            'VOC', 'ADR', 'SG', 'AND', 'THE', 'FOR', 'ALL', 'NEW', 'OLD', 'BIG', 'TOP',
            'INC', 'LTD', 'LLC', 'PLC', 'ETF', 'NAV', 'DIV', 'YTD', 'MTD', 'QTD',
            'BRL', 'USD', 'EUR', 'GBP', 'JPY', 'CNY', 'AUD', 'CAD', 'CHF', 'HKD',
            'MIN', 'MAX', 'AVG', 'SUM', 'NET', 'FEE', 'TAX', 'IOF', 'IR', 'IRPF'
        }
        # Adicionar stop words do perfil
        stop_words.update(self._get_stop_words_perfil())
        
        # Obter configuração de layout do perfil
        layout_config = self._get_layout_perfil()
        regras_config = self._get_regras_perfil()
        
        # Parâmetros de proximidade do perfil
        max_prox_y = regras_config.get('proximidade_maxima_y', 260)
        max_prox_x = regras_config.get('proximidade_maxima_x', 200)
        
        tickers = []
        valores = []
        linha_labels: Dict[int, set] = {}
        for idx, palavra in enumerate(palavras):
            uppercase = re.sub(r'[^A-Z0-9]', '', palavra['text'].upper())
            label_set = linha_labels.setdefault(palavra['line'], set())
            normalized_label = re.sub(r'[^A-Z]', '', palavra['text'].upper())
            if normalized_label:
                label_set.add(normalized_label)
            if pattern_ticker.match(uppercase) or pattern_ticker_br.match(uppercase):
                if len(uppercase) < 2:
                    continue
                # Permitir tickers brasileiros com números (ITUB3, VALE3, etc)
                is_br_ticker = pattern_ticker_br.match(uppercase)
                
                # Para tickers curtos (2-3 letras), ser mais rigoroso
                if len(uppercase) <= 3 and not is_br_ticker:
                    # Só aceitar se for um ticker conhecido ou tiver alta confiança
                    if uppercase not in tickers_validos_curtos and palavra['conf'] < 80:
                        continue
                
                if not is_br_ticker and len(uppercase) > 4 and not any(char.isdigit() for char in uppercase):
                    continue
                if uppercase in stop_words:
                    continue
                tickers.append({
                    'text': uppercase,
                    'x': palavra['x'],
                    'y': palavra['y'],
                    'w': palavra['w'],
                    'h': palavra['h'],
                    'conf': palavra['conf'],
                    'index': idx,
                    'line': palavra['line']
                })
                continue

            valor = self._tentar_normalizar_valor(palavra['text'])
            if valor is None:
                continue

            upper_text = palavra['text'].upper()
            moeda = 'BRL'
            if re.search(r'US(D|\$|S)?', upper_text):
                moeda = 'USD'
            elif 'EUR' in upper_text:
                moeda = 'EUR'

            linha_currency = linha_moedas.get(palavra['line'])
            moeda_final = linha_currency or 'BRL'
            valores.append({
                'index': idx,
                'valor': valor,
                'moeda': moeda_final,
                'x': palavra['x'],
                'y': palavra['y'],
                'w': palavra['w'],
                'h': palavra['h'],
                'line': palavra['line'],
                'raw': palavra['text'],
                'is_usd': 'USD' in upper_text or 'US$' in palavra['text'] or 'USS' in upper_text,
                'text': palavra['text']
            })

        investimentos = []
        matches = []
        valores_usados = set()
        tickers_processados = set()  # Evitar duplicatas de tickers
        posicao_labels = {'POSIGAO', 'POSICAO', 'POSIÇÃO'}
        posicao_line_numbers = {
            line for line, labels in linha_labels.items()
            if labels & posicao_labels
        }
        for ticker in tickers:
            # Evitar processar o mesmo ticker duas vezes
            if ticker['text'] in tickers_processados:
                continue
            posicao_candidatos = [
                (abs(valor['y'] - ticker['y']), idx, valor)
                for idx, valor in enumerate(valores)
                if valor['line'] in posicao_line_numbers and idx not in valores_usados
            ]
            if posicao_candidatos:
                posicao_candidatos.sort(key=lambda pair: (pair[0], 0 if pair[2]['is_usd'] else 1))
                _, selecionado_idx, melhor = posicao_candidatos[0]
                valores_usados.add(selecionado_idx)
                
                # Usar nome da corretora do perfil, se disponível
                nome_corretora = self._perfil_corretora if self._perfil_corretora and self._perfil_corretora != 'Auto-detectar' else 'Importado de Imagem (OCR)'
                
                investimento = {
                    'ativo': ticker['text'],
                    'valor_investido': melhor['valor'],
                    'valor_atual': melhor['valor'],
                    'preco_medio': melhor['valor'],
                    'quantidade': 1,
                    'moeda': melhor.get('moeda', 'BRL'),
                    'tipo': self._classificar_tipo(ticker['text']),
                    'data_compra': '',
                    'corretora': nome_corretora,
                    'observacoes': f'Importado de imagem (OCR) - Perfil: {nome_corretora}'
                }
                investimentos.append(investimento)
                matches.append({
                    'ativo': ticker['text'],
                    'valor': melhor['valor'],
                    'raw': melhor['raw'],
                    'line': melhor.get('line'),
                    'moeda': melhor.get('moeda', 'BRL')
                })
                tickers_processados.add(ticker['text'])
                continue
            candidatos = []
            ticker_right = ticker['x'] + ticker['w']
            ticker_y = ticker['y']
            ticker_x = ticker['x']
            
            # Usar layout do perfil se disponível
            layout_tipo = layout_config.get('tipo', 'auto')
            
            for idx, valor in enumerate(valores):
                if idx in valores_usados:
                    continue
                dy = abs(valor['y'] - ticker_y)
                
                # Usar proximidade do perfil
                if dy > max_prox_y:
                    continue

                horizontal_gap = valor['x'] - ticker_right
                
                # Detectar layout baseado em perfil ou auto
                if layout_tipo == 'valor_acima':
                    # Layout Nomade: valor acima do ticker
                    is_nomade_layout = True
                elif layout_tipo == 'ticker_esquerda':
                    # Layout XP: ticker à esquerda, valor à direita
                    is_nomade_layout = False
                else:
                    # Auto-detectar: Layout Nomade: valor está à direita na tela (x > 400), ticker à esquerda
                    is_right_column_value = valor['x'] > 400
                    is_left_ticker = ticker_x < 200
                    is_nomade_layout = is_right_column_value and is_left_ticker
                
                # Se não for layout Nomade, aplicar filtro de gap horizontal
                if not is_nomade_layout:
                    if horizontal_gap < -30 and not valor['is_usd']:
                        continue
                
                to_right = horizontal_gap >= -15 or is_nomade_layout
                
                # Verificar se o valor está em uma linha com label "Posição"
                valor_line = valor.get('line')
                is_posicao_line = valor_line in posicao_line_numbers
                
                # Pontuação: 
                # 1. Preferir valores em linhas de "Posição" (é o valor real investido)
                # 2. Preferir valores USD
                # 3. Preferir valores mais próximos verticalmente
                # 4. NÃO preferir automaticamente o maior (pode ser preço unitário)
                score = (
                    0 if is_posicao_line else 1,  # Linhas de Posição têm prioridade
                    0 if to_right else 1,
                    0 if valor['is_usd'] else 1,
                    dy  # Distância vertical (menor = melhor)
                )
                candidatos.append((score, idx, valor))

            if not candidatos:
                continue

            candidatos.sort(key=lambda pair: pair[0])
            
            # VALIDAÇÃO ONLINE: Filtrar candidatos que são preços de mercado (não posição)
            # Se o valor OCR ≈ preço de mercado, provavelmente é preço unitário
            candidatos_validos = []
            preco_mercado = self._obter_preco_mercado(ticker['text'])
            
            for score, idx, valor in candidatos:
                if preco_mercado is not None:
                    # Verificar se valor é muito próximo do preço de mercado (±5%)
                    diff_pct = abs(valor['valor'] - preco_mercado) / preco_mercado if preco_mercado > 0 else 1
                    if diff_pct <= 0.05:
                        # Este valor é provavelmente o preço unitário, não a posição
                        # Pular para o próximo candidato
                        continue
                candidatos_validos.append((score, idx, valor))
            
            # Se todos os candidatos foram filtrados, usar o original mas marcar
            if not candidatos_validos:
                # Usar o primeiro candidato original, mas adicionar nota
                candidatos_validos = [candidatos[0]]
            
            _, selecionado_idx, melhor = candidatos_validos[0]
            valores_usados.add(selecionado_idx)
            
            # Usar nome da corretora do perfil, se disponível
            nome_corretora = self._perfil_corretora if self._perfil_corretora and self._perfil_corretora != 'Auto-detectar' else 'Importado de Imagem (OCR)'
            
            # Adicionar info de validação
            observacao = f'Importado de imagem (OCR) - Perfil: {nome_corretora}'
            if preco_mercado is not None:
                observacao += f' | Preço mercado: {preco_mercado:.2f}'
            
            investimento = {
                'ativo': ticker['text'],
                'valor_investido': melhor['valor'],
                'valor_atual': melhor['valor'],
                'preco_medio': melhor['valor'],
                'quantidade': 1,
                'moeda': melhor.get('moeda', 'BRL'),
                'tipo': self._classificar_tipo(ticker['text']),
                'data_compra': '',
                'corretora': nome_corretora,
                'observacoes': observacao
            }
            
            # Se temos preço de mercado, tentar calcular quantidade
            if preco_mercado and preco_mercado > 0:
                qtd_estimada = melhor['valor'] / preco_mercado
                if qtd_estimada >= 0.5:  # Pelo menos meia unidade
                    investimento['quantidade'] = round(qtd_estimada, 2)
                    investimento['preco_medio'] = preco_mercado
            
            investimentos.append(investimento)
            matches.append({
                'ativo': ticker['text'],
                'valor': melhor['valor'],
                'raw': melhor['raw'],
                'line': melhor.get('line'),
                'moeda': melhor.get('moeda', 'BRL')
            })
            tickers_processados.add(ticker['text'])

        self._last_ocr_matches = matches
        return investimentos
    
    def _eh_corretora(self, linha: str) -> bool:
        """Detecta se a linha é um nome de corretora"""
        padroes = [
            r'^(XP|Corretora|Banco|BTG|Nubank|Corretora\s)',
            r'(Investimentos|Corretora|Brokerage)',
        ]
        
        return any(re.search(padrao, linha, re.IGNORECASE) for padrao in padroes)
    
    def _extrair_nome_corretora(self, linha: str) -> str:
        """Extrai nome limpo de corretora"""
        # Remover caracteres especiais
        corretora = re.sub(r'[^\w\s-]', '', linha).strip()
        # Manter apenas as primeiras 50 caracteres
        return corretora[:50]
    
    def _extrair_investimento(self, linha: str) -> Tuple[str, float] | None:
        """Extrai ativo e valor de uma linha
        
        Suporta múltiplos formatos:
        - VALE3 R$ 5.000,00
        - VALE3 5000
        - LLY USS 19,76
        - LMT 57,58
        - VALE3 100 50,00 (quantidade e preço)
        """
        # Múltiplos padrões para capturar dados
        padroes = [
            # Padrão 1: Ativo de 3-6 caracteres com moeda/valor "VALE3 R$ 5.000,00" ou "LLY USS 19,76"
            r'^([A-Z]{1,6})\s+(?:R\$|USS|USD|EUR)?\s*([0-9.,]+)',
            # Padrão 2: "VALE3 5000" - sem moeda
            r'^([A-Z0-9]{3,6})\s+([0-9.,]+)$',
            # Padrão 3: Com quantidade "VALE3 100 50,00"
            r'^([A-Z]{1,6})\s+\d+\.?\d*\s+([0-9.,]+)',
            # Padrão 4: Posição com "USS" ou "R$" - "Posigao USS 19,76"
            r'(?:Posigao|Posição)\s+(?:USS|R\$)\s+([0-9.,]+)',
        ]
        
        for padrao in padroes:
            match = re.match(padrao, linha.strip())
            if match:
                grupos = match.groups()
                
                # Padrão 4 retorna apenas o valor
                if len(grupos) == 1:
                    # Tenta extrair ticker do contexto anterior
                    valor_str = grupos[0].strip()
                else:
                    # Padrão 1-3: primeiro grupo é o ativo
                    ativo = grupos[0].strip()
                    valor_str = grupos[1].strip() if len(grupos) > 1 else None
                    
                    # Validar ativo (3-6 caracteres alfabéticos)
                    if not ativo or not re.match(r'^[A-Z]{2,6}$', ativo):
                        continue
                    
                    if not valor_str:
                        continue
                    
                    try:
                        # Converter valor (lidar com . e ,)
                        valor_clean = valor_str.replace('.', '').replace(',', '.')
                        valor = float(valor_clean)
                        
                        if valor > 0:
                            return (ativo, valor)
                    except (ValueError, AttributeError):
                        continue
        
        return None
    
    def _tentar_normalizar_valor(self, texto: str) -> Optional[float]:
        """Tenta extrair um valor numérico de uma palavra OCR."""
        valor_limpo = re.sub(r'[^0-9,.-]', '', texto)
        if not valor_limpo:
            return None

        try:
            return self._converter_valor(valor_limpo)
        except (ValueError, TypeError):
            return None

    def _converter_valor(self, valor_str: str) -> float:
        """Converte string de valor para float"""
        valor_str = valor_str.strip()
        valor_str = re.sub(r'[^0-9,.-]', '', valor_str)

        if not valor_str:
            raise ValueError("String retirada do OCR está vazia")

        # Resolver casos com separadores de milhar ('.') e decimal (',')
        if valor_str.count('.') > 1 and ',' in valor_str:
            valor_str = valor_str.replace('.', '')
            valor_str = valor_str.replace(',', '.')
        elif ',' in valor_str and '.' in valor_str:
            if valor_str.rfind(',') > valor_str.rfind('.'):
                valor_str = valor_str.replace('.', '')
                valor_str = valor_str.replace(',', '.')
            else:
                valor_str = valor_str.replace(',', '')
        elif valor_str.count(',') > 1:
            valor_str = valor_str.replace(',', '')
        elif ',' in valor_str:
            valor_str = valor_str.replace(',', '.')

        return float(valor_str)
    
    def _detectar_moeda(self, ativo: str) -> str:
        """Detecta moeda baseado no nome do ativo"""
        ativo_upper = ativo.upper()
        
        if any(char.isdigit() for char in ativo_upper[-2:]):
            return 'BRL'
        
        if ativo_upper in ['BTC', 'ETH', 'BNB', 'ADA', 'XRP']:
            return 'BRL'
        
        letras = sum(1 for c in ativo if c.isalpha())
        if letras >= 4:
            return 'USD'
        
        return 'BRL'
    
    def _classificar_tipo(self, ativo: str) -> str:
        """Classifica tipo de ativo"""
        ativo_upper = ativo.upper()
        
        if any(palavra in ativo_upper for palavra in ['TESOURO', 'SELIC', 'IPCA', 'LFT']):
            return 'Tesouro Direto'
        elif 'FII' in ativo_upper or ativo_upper.endswith('11'):
            return 'FII'
        elif any(char.isdigit() for char in ativo_upper[-2:]):
            return 'Ações'
        elif ativo_upper in ['SCHD', 'SPY', 'QQQ', 'VTI', 'VOO', 'IVV']:
            return 'ETF'
        else:
            return 'Outros'

    def _extrair_campos_detalhados(self, texto: str, ticker: str) -> Dict:
        """
        Extrai campos detalhados do texto OCR usando padrões do parser.py
        Útil para telas de detalhe de produto (XP, etc)
        """
        campos = {}
        
        # Padrões para campos específicos (case-insensitive)
        padroes = {
            'posicao': r'Posi[çc][aã]o[:\s]*(?:US\$?|R\$)?\s*([\d.,]+)',
            'rendimentos_usd': r'Rendimentos?\s*\(\$\)[:\s]*(?:US\$?)?\s*([\d.,]+)',
            'rentabilidade_perc': r'Rentabilidade\s*\(%\)[:\s]*([\+-]?[\d.,]+)\s*%?',
            'quantidade': r'Quantidade[:\s]*([\d.,]+)\s*(?:unid\.?)?',
            'preco_medio': r'Pre[çc]o\s*M[ée]dio[:\s]*(?:US\$?|R\$)?\s*([\d.,]+)',
            'valor_aplicado': r'Valor\s*Aplicado[:\s]*(?:US\$?|R\$)?\s*([\d.,]+)',
            'preco_atual': r'Pre[çc]o\s*Atual[:\s]*(?:US\$?|R\$)?\s*([\d.,]+)'
        }
        
        for campo, padrao in padroes.items():
            match = re.search(padrao, texto, re.IGNORECASE)
            if match:
                try:
                    valor_str = match.group(1)
                    campos[campo] = self._converter_valor(valor_str)
                except (ValueError, TypeError):
                    pass
        
        return campos

    def _detectar_tipo_tela(self, texto: str) -> str:
        """
        Detecta o tipo de tela baseado no conteúdo OCR
        Retorna: 'overview', 'detail', 'etf_list', ou 'unknown'
        """
        texto_lower = texto.lower()
        
        if 'total investido' in texto_lower and 'ativos encontrados' in texto_lower:
            return 'overview'
        elif 'detalhe do produto' in texto_lower or ('posição' in texto_lower and 'preço atual' in texto_lower):
            return 'detail'
        elif 'seus etfs' in texto_lower or 'suas ações' in texto_lower:
            return 'etf_list'
        else:
            return 'unknown'
