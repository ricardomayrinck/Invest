"""
Perfis de Corretora para Parsing de Screenshots

Cada corretora tem seu próprio layout e forma de apresentar dados.
Este módulo gerencia perfis configuráveis para extração de dados.
"""

import json
import os
from typing import Dict, List, Optional, Any
from datetime import datetime


class PerfilCorretora:
    """Representa o perfil de parsing de uma corretora específica"""
    
    def __init__(self, nome: str, config: Dict = None):
        self.nome = nome
        self.config = config or self._config_padrao()
    
    def _config_padrao(self) -> Dict:
        """Configuração padrão para nova corretora"""
        return {
            'nome': self.nome,
            'versao': '1.0',
            'data_criacao': datetime.now().isoformat(),
            'ultima_atualizacao': datetime.now().isoformat(),
            
            # Layout detection
            'layout': {
                'tipo': 'auto',  # 'auto', 'ticker_esquerda', 'ticker_acima', 'ticker_direita'
                'ticker_posicao': 'esquerda',  # onde o ticker aparece em relação ao valor
                'valor_posicao': 'direita',
                'moeda_posicao': 'mesma_linha',  # 'mesma_linha', 'acima', 'abaixo', 'prefixo'
            },
            
            # Padrões de texto para detectar esta corretora
            'identificadores': [],  # ex: ['XP INVESTIMENTOS', 'Banco XP']
            
            # Labels que indicam valor de posição (não preço unitário)
            'labels_posicao': ['POSIÇÃO', 'POSICAO', 'POSIGAO', 'POSITION', 'VALOR TOTAL'],
            
            # Labels que indicam preço unitário (para ignorar ou diferenciar)
            'labels_preco': ['PREÇO', 'PRECO', 'COTAÇÃO', 'COTACAO', 'PRICE', 'UNIT'],
            
            # Moedas e seus indicadores
            'moedas': {
                'USD': ['USD', 'USS', 'US$', 'U$', 'DÓLAR', 'DOLAR'],
                'BRL': ['BRL', 'R$', 'REAL', 'REAIS'],
                'EUR': ['EUR', '€', 'EURO']
            },
            
            # Padrões de ticker válidos
            'ticker_patterns': {
                'min_chars': 2,
                'max_chars': 6,
                'permitir_numeros': True,  # ITUB3, PETR4
                'tickers_conhecidos': []  # lista de tickers conhecidos desta corretora
            },
            
            # Stop words específicas desta corretora
            'stop_words': [],
            
            # Regras de extração customizadas
            'regras': {
                'preferir_valor_maior': False,  # True = pega posição, False = pega preço
                'usar_label_posicao': True,
                'proximidade_maxima_y': 50,  # pixels de diferença vertical máxima
                'proximidade_maxima_x': 200,  # pixels de diferença horizontal máxima
            },
            
            # Histórico de versões da UI (para quando atualizar)
            'historico_ui': []
        }
    
    def atualizar(self, novos_dados: Dict):
        """Atualiza configuração do perfil"""
        self.config.update(novos_dados)
        self.config['ultima_atualizacao'] = datetime.now().isoformat()
    
    def adicionar_identificador(self, texto: str):
        """Adiciona um identificador de corretora"""
        if texto.upper() not in [i.upper() for i in self.config['identificadores']]:
            self.config['identificadores'].append(texto.upper())
    
    def adicionar_stop_word(self, palavra: str):
        """Adiciona uma stop word específica"""
        if palavra.upper() not in [s.upper() for s in self.config['stop_words']]:
            self.config['stop_words'].append(palavra.upper())
    
    def adicionar_ticker_conhecido(self, ticker: str):
        """Adiciona ticker à lista de conhecidos"""
        ticker = ticker.upper()
        conhecidos = self.config['ticker_patterns']['tickers_conhecidos']
        if ticker not in conhecidos:
            conhecidos.append(ticker)
    
    def registrar_mudanca_ui(self, descricao: str):
        """Registra uma mudança de UI da corretora"""
        self.config['historico_ui'].append({
            'data': datetime.now().isoformat(),
            'descricao': descricao,
            'versao_anterior': self.config['versao']
        })
        # Incrementar versão
        partes = self.config['versao'].split('.')
        partes[-1] = str(int(partes[-1]) + 1)
        self.config['versao'] = '.'.join(partes)
    
    def to_dict(self) -> Dict:
        return self.config
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'PerfilCorretora':
        nome = data.get('nome', 'Desconhecida')
        perfil = cls(nome)
        perfil.config = data
        return perfil


class GerenciadorPerfis:
    """Gerencia todos os perfis de corretora"""
    
    ARQUIVO_PERFIS = 'perfis_corretora.json'
    
    def __init__(self, diretorio: str = None):
        if diretorio:
            self.arquivo = os.path.join(diretorio, self.ARQUIVO_PERFIS)
        else:
            self.arquivo = os.path.join(os.path.dirname(__file__), self.ARQUIVO_PERFIS)
        
        self.perfis: Dict[str, PerfilCorretora] = {}
        self._carregar()
        self._garantir_perfis_padrao()
    
    def _carregar(self):
        """Carrega perfis do arquivo"""
        if os.path.exists(self.arquivo):
            try:
                with open(self.arquivo, 'r', encoding='utf-8') as f:
                    dados = json.load(f)
                for nome, config in dados.items():
                    self.perfis[nome] = PerfilCorretora.from_dict(config)
            except Exception as e:
                print(f"Erro ao carregar perfis: {e}")
    
    def _salvar(self):
        """Salva perfis no arquivo"""
        try:
            dados = {nome: perfil.to_dict() for nome, perfil in self.perfis.items()}
            with open(self.arquivo, 'w', encoding='utf-8') as f:
                json.dump(dados, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Erro ao salvar perfis: {e}")
    
    def _garantir_perfis_padrao(self):
        """Cria perfis padrão se não existirem"""
        
        # Perfil XP Investimentos
        if 'XP Investimentos' not in self.perfis:
            xp = PerfilCorretora('XP Investimentos')
            xp.config.update({
                'identificadores': ['XP INVESTIMENTOS', 'BANCO XP', 'XP INC'],
                'layout': {
                    'tipo': 'ticker_esquerda',
                    'ticker_posicao': 'esquerda',
                    'valor_posicao': 'direita',
                    'moeda_posicao': 'mesma_linha'
                },
                'labels_posicao': ['POSIÇÃO', 'POSICAO', 'POSIGAO'],
                'ticker_patterns': {
                    'min_chars': 2,
                    'max_chars': 6,
                    'permitir_numeros': True,
                    'tickers_conhecidos': ['LLY', 'LMT', 'MSFT', 'TSM', 'ITUB3', 'PETR4', 'VALE3', 'LCA', 'LFT']
                },
                'stop_words': ['ACAO', 'ACOES', 'INTERNACIONAL', 'INVESTIMENTOS', 'CARTEIRA'],
                'regras': {
                    'preferir_valor_maior': False,
                    'usar_label_posicao': True,
                    'proximidade_maxima_y': 30,
                    'proximidade_maxima_x': 300,
                }
            })
            self.perfis['XP Investimentos'] = xp
        
        # Perfil Nomade
        if 'Nomad' not in self.perfis:
            nomade = PerfilCorretora('Nomad')
            nomade.config.update({
                'identificadores': ['NOMAD', 'NOMADE'],
                'layout': {
                    'tipo': 'valor_acima',
                    'ticker_posicao': 'abaixo',
                    'valor_posicao': 'acima',
                    'moeda_posicao': 'mesma_linha'
                },
                'labels_posicao': ['POSITION', 'POSIÇÃO'],
                'ticker_patterns': {
                    'min_chars': 2,
                    'max_chars': 5,
                    'permitir_numeros': False,
                    'tickers_conhecidos': ['SCHD', 'NEM', 'SPY', 'QQQ', 'VTI', 'VOO']
                },
                'stop_words': ['STOCK', 'ETF', 'SHARES'],
                'regras': {
                    'preferir_valor_maior': False,
                    'usar_label_posicao': True,
                    'proximidade_maxima_y': 80,
                    'proximidade_maxima_x': 100,
                }
            })
            self.perfis['Nomad'] = nomade
        
        # Perfil Inter
        if 'Banco Inter' not in self.perfis:
            inter = PerfilCorretora('Banco Inter')
            inter.config.update({
                'identificadores': ['INTER', 'BANCO INTER'],
                'layout': {
                    'tipo': 'auto',
                    'ticker_posicao': 'esquerda',
                    'valor_posicao': 'direita',
                    'moeda_posicao': 'prefixo'
                },
                'moedas': {
                    'BRL': ['R$', 'BRL'],
                    'USD': ['US$', 'USD']
                }
            })
            self.perfis['Banco Inter'] = inter
        
        # Perfil genérico (auto-detecção)
        if 'Auto-detectar' not in self.perfis:
            auto = PerfilCorretora('Auto-detectar')
            auto.config.update({
                'identificadores': [],
                'layout': {'tipo': 'auto'},
                'regras': {
                    'preferir_valor_maior': False,
                    'usar_label_posicao': True,
                    'proximidade_maxima_y': 50,
                    'proximidade_maxima_x': 200,
                }
            })
            self.perfis['Auto-detectar'] = auto
        
        self._salvar()
    
    def obter_perfil(self, nome: str) -> Optional[PerfilCorretora]:
        """Obtém perfil por nome"""
        return self.perfis.get(nome)
    
    def listar_perfis(self) -> List[str]:
        """Lista nomes de todos os perfis"""
        # Auto-detectar sempre primeiro
        nomes = list(self.perfis.keys())
        if 'Auto-detectar' in nomes:
            nomes.remove('Auto-detectar')
            nomes.insert(0, 'Auto-detectar')
        return nomes
    
    def criar_perfil(self, nome: str, base: str = None) -> PerfilCorretora:
        """Cria novo perfil, opcionalmente baseado em outro"""
        if base and base in self.perfis:
            config = self.perfis[base].to_dict().copy()
            config['nome'] = nome
            config['data_criacao'] = datetime.now().isoformat()
            config['versao'] = '1.0'
            perfil = PerfilCorretora.from_dict(config)
        else:
            perfil = PerfilCorretora(nome)
        
        self.perfis[nome] = perfil
        self._salvar()
        return perfil
    
    def atualizar_perfil(self, nome: str, config: Dict):
        """Atualiza configuração de um perfil"""
        if nome in self.perfis:
            self.perfis[nome].atualizar(config)
            self._salvar()
    
    def remover_perfil(self, nome: str) -> bool:
        """Remove um perfil (exceto os padrão)"""
        if nome in ['Auto-detectar']:
            return False
        if nome in self.perfis:
            del self.perfis[nome]
            self._salvar()
            return True
        return False
    
    def detectar_corretora(self, texto_ocr: str) -> Optional[str]:
        """Detecta qual corretora baseado no texto do OCR"""
        texto_upper = texto_ocr.upper()
        
        for nome, perfil in self.perfis.items():
            if nome == 'Auto-detectar':
                continue
            for identificador in perfil.config.get('identificadores', []):
                if identificador in texto_upper:
                    return nome
        
        return None
    
    def obter_config_parsing(self, nome_corretora: str) -> Dict:
        """Obtém configuração de parsing para uma corretora"""
        perfil = self.obter_perfil(nome_corretora)
        if not perfil:
            perfil = self.obter_perfil('Auto-detectar')
        
        return {
            'layout': perfil.config.get('layout', {}),
            'labels_posicao': perfil.config.get('labels_posicao', []),
            'labels_preco': perfil.config.get('labels_preco', []),
            'moedas': perfil.config.get('moedas', {}),
            'ticker_patterns': perfil.config.get('ticker_patterns', {}),
            'stop_words': perfil.config.get('stop_words', []),
            'regras': perfil.config.get('regras', {}),
        }


# Instância global
gerenciador_perfis = GerenciadorPerfis()


if __name__ == '__main__':
    # Teste
    print("=== Perfis de Corretora ===")
    for nome in gerenciador_perfis.listar_perfis():
        perfil = gerenciador_perfis.obter_perfil(nome)
        print(f"\n{nome}:")
        print(f"  Versão: {perfil.config['versao']}")
        print(f"  Identificadores: {perfil.config.get('identificadores', [])}")
        print(f"  Layout: {perfil.config.get('layout', {}).get('tipo', 'auto')}")
