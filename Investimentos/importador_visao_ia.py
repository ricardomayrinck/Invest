"""
Extrator de dados de investimentos a partir de imagens usando Visão por IA (LLaVA)
Usa modelo LLaVA via Ollama para entender imagens de carteira
Fallback para OCR se visão não funcionar
"""

import re
import os
import json
import base64
import tempfile
from typing import Dict, List, Tuple, Optional
from pathlib import Path

class ImportadorVisaoIA:
    """Importa dados de imagens usando LLaVA (modelo de visão via Ollama)"""
    
    def __init__(self):
        self.ollama_disponivel = False
        self.pil_disponivel = False
        self.requests_disponivel = False
        
        try:
            import requests
            self.requests = requests
            self.requests_disponivel = True
        except ImportError:
            pass
        
        try:
            from PIL import Image
            self.pil_disponivel = True
            self.Image = Image
        except ImportError:
            pass
        
        # Testar se Ollama está rodando
        if self.requests_disponivel:
            try:
                resposta = self.requests.get("http://localhost:11434/api/tags", timeout=2)
                if resposta.status_code == 200:
                    self.ollama_disponivel = True
            except:
                pass
    
    def importar_carteira(self, caminho_imagem: str) -> Dict[str, List[Dict]]:
        """
        Importa carteira de investimentos a partir de imagem usando Visão IA
        
        Suporta: PNG, JPG, JPEG, BMP, JIFF, JFIF
        Requer: Ollama rodando com modelo LLaVA
        
        Retorna:
            Dict com estrutura {corretora: [investimentos]}
        """
        if not self.ollama_disponivel:
            raise ImportError(
                "Ollama não está rodando ou não está acessível.\n"
                "Para usar Visão IA, inicie Ollama: ollama serve"
            )
        
        if not self.pil_disponivel:
            raise ImportError(
                "PIL/Pillow não está instalado. Instale: pip install pillow"
            )
        
        # Converter JIFF se necessário
        caminho_processado = caminho_imagem
        temp_arquivo = None
        
        if caminho_imagem.lower().endswith(('.jiff', '.jfif')):
            caminho_processado, temp_arquivo = self._converter_jiff_para_jpg(caminho_imagem)
        
        try:
            # Usar LLaVA para analisar imagem
            resultado = self._analisar_com_llava(caminho_processado)
            
            # Processar resultado
            return self._processar_resultado_llava(resultado)
        
        finally:
            # Limpar arquivo temporário se foi criado
            if temp_arquivo and os.path.exists(temp_arquivo):
                try:
                    os.remove(temp_arquivo)
                except:
                    pass
    
    def _converter_jiff_para_jpg(self, caminho_jiff: str) -> Tuple[str, str]:
        """Converte .jiff/.jfif para JPG temporário"""
        try:
            imagem = self.Image.open(caminho_jiff)
            
            # Converter para RGB se necessário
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
    
    def _analisar_com_llava(self, caminho_imagem: str) -> str:
        """
        Envia imagem para LLaVA via Ollama e obtém análise
        
        Prompt inteligente que pede para extrair dados estruturados
        """
        try:
            # Ler imagem como base64
            with open(caminho_imagem, 'rb') as f:
                imagem_base64 = base64.b64encode(f.read()).decode('utf-8')
            
            # Prompt específico para análise de carteira
            prompt = """Analise esta imagem de carteira de investimentos e extraia os dados.

Para CADA ativo encontrado, retorne uma linha com:
TICKER | VALOR_UNITARIO | MOEDA

Exemplos de resposta:
LLY | 19.76 | USS
ITUB3 | 1057.80 | R$
SCHD | 98.37 | US$

Regras importantes:
- Cada linha deve ter TICKER | VALOR | MOEDA
- O VALOR deve ser o PREÇO UNITÁRIO (não valor total investido)
- Procure por valores próximos ao ticker
- Se há múltiplas corretoras, agrupe por corretora mas não repita a linha da corretora
- Retorne APENAS as linhas com dados, sem explicação

Se não encontrar nenhum ativo, responda com: NENHUM_ATIVO_ENCONTRADO"""

            # Chamar API Ollama (aumentar timeout para 300 segundos = 5 minutos)
            resposta = self.requests.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": "llava",
                    "prompt": prompt,
                    "images": [imagem_base64],
                    "stream": False
                },
                timeout=300
            )
            
            if resposta.status_code == 200:
                dados = resposta.json()
                return dados.get("response", "").strip()
            else:
                raise RuntimeError(f"Erro na API Ollama: {resposta.status_code}")
        
        except self.requests.exceptions.ConnectionError:
            raise RuntimeError(
                "Não conseguiu conectar ao Ollama.\n"
                "Certifique-se que Ollama está rodando: ollama serve"
            )
        except Exception as e:
            raise RuntimeError(f"Erro ao chamar LLaVA: {e}")
    
    def _processar_resultado_llava(self, resultado: str) -> Dict[str, List[Dict]]:
        """
        Processa resposta do LLaVA e converte em formato estruturado
        
        Esperado formato:
        TICKER | VALOR | MOEDA
        """
        corretoras = {}
        corretora_padrao = "Importado de Imagem (Visão IA)"
        corretoras[corretora_padrao] = []
        
        if "NENHUM_ATIVO_ENCONTRADO" in resultado:
            raise ValueError("Nenhum investimento encontrado na imagem")
        
        # Parse cada linha
        for linha in resultado.split('\n'):
            linha = linha.strip()
            
            # Ignorar linhas vazias ou comentários
            if not linha or linha.startswith('#'):
                continue
            
            # Procurar padrão: TICKER | VALOR | MOEDA
            match = re.match(r'^([A-Z0-9]{2,6})\s*\|\s*([\d.,]+)\s*\|\s*(.+)$', linha)
            
            if match:
                ticker = match.group(1).strip()
                valor_str = match.group(2).strip()
                moeda = match.group(3).strip()
                
                try:
                    # Normalizar valor
                    valor_normalizado = valor_str.replace('.', '').replace(',', '.')
                    valor_float = float(valor_normalizado)
                    
                    if valor_float <= 0:
                        continue
                    
                    # Criar investimento
                    investimento = {
                        'ativo': ticker,
                        'valor_investido': valor_float,
                        'valor_atual': valor_float,
                        'preco_medio': valor_float,
                        'quantidade': 1,
                        'moeda': self._normalizar_moeda(moeda),
                        'tipo': self._classificar_tipo(ticker),
                        'data_compra': '',
                        'corretora': corretora_padrao,
                        'observacoes': f'Importado de imagem via IA (LLaVA) - Moeda original: {moeda}'
                    }
                    
                    corretoras[corretora_padrao].append(investimento)
                
                except (ValueError, AttributeError):
                    continue
        
        # Validar se encontrou algo
        total_ativos = sum(len(v) for v in corretoras.values())
        if total_ativos == 0:
            raise ValueError("Nenhum investimento encontrado ou parsing falhou")
        
        return corretoras
    
    def _normalizar_moeda(self, moeda_str: str) -> str:
        """Normaliza string de moeda para código padrão"""
        moeda_str = moeda_str.upper().strip()
        
        # Mapeamento de formatos
        mapeamento = {
            'USS': 'USD',
            'US$': 'USD',
            'USD': 'USD',
            'R$': 'BRL',
            'BRL': 'BRL',
            'EUR': 'EUR',
            'EUR€': 'EUR',
            '€': 'EUR'
        }
        
        return mapeamento.get(moeda_str, 'USD')
    
    def _classificar_tipo(self, ticker: str) -> str:
        """Classifica tipo de ativo baseado no ticker"""
        ticker_upper = ticker.upper()
        
        # Sufixos brasileiros
        if ticker_upper.endswith(('11', '12', '3', '4')):
            return 'Ação Brasileira'
        
        # ETFs / Fundos
        if ticker_upper.startswith(('VTI', 'VOO', 'VTSAX', 'VTIAX', 'SPY', 'QQQ', 'IVV')):
            return 'ETF'
        
        # Tesouro
        if ticker_upper.startswith('LFT'):
            return 'Tesouro Direto'
        
        # Padrão: ações internacionais (2-4 letras maiúsculas)
        if 2 <= len(ticker_upper) <= 6:
            return 'Ação Internacional'
        
        return 'Outro'
