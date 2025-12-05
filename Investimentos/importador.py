"""
Módulo de Importação de Planilhas
Importa investimentos de arquivos Excel com detecção automática de estrutura
"""

import openpyxl
import re
from datetime import datetime
from typing import Dict, List, Any, Tuple
import os


class ImportadorExcel:
    """Importa investimentos de planilhas Excel"""
    
    def __init__(self):
        self.tipos_rf = ['rf', 'renda fixa', 'tesouro', 'selic', 'cdb', 'lci', 'lca', 'debenture']
        self.tipos_rv = ['rv', 'renda variavel', 'renda variável', 'ações', 'acoes', 'fii', 'etf', 'stock']
    
    def importar_carteira(self, arquivo: str) -> Dict[str, List[Dict[str, Any]]]:
        """
        Importa carteira de investimentos do Excel
        Retorna dicionário: {corretora: [investimentos]}
        """
        if not os.path.exists(arquivo):
            raise FileNotFoundError(f"Arquivo não encontrado: {arquivo}")
        
        wb = openpyxl.load_workbook(arquivo, data_only=True)
        ws = wb.active
        
        # Detectar estrutura
        investimentos = []
        # Vamos manter duplicatas por corretora (um ativo pode existir em corretoras distintas)
        
        for row_idx, row in enumerate(ws.iter_rows(min_row=2, max_row=50), start=2):
            # Pegar valores de toda a linha
            valores = [cell.value for cell in row[:20]]
            
            # Ignorar linhas vazias
            if all(v is None or v == '' for v in valores[:12]):
                continue
            
            # Detectar se é marcador RV/RF ou linha de controle
            if valores[0] and str(valores[0]).upper() in ['RV', 'RF', 'RV/RF']:
                continue
            
            # Detectar se é linha de soma/total/alvo
            val_str = str(valores[0]) if valores[0] else ''
            if 'SUM' in val_str or val_str.lower() in ['total', 'soma', 'alvo']:
                continue
            
            # Procurar investimentos na linha (pode ter múltiplos)
            # Seção 2: colunas 6-11 (dados mais recentes / mês corrente)
            investimento2 = self._extrair_investimento_secao(valores[6:12], row_idx, secao=2)
            if investimento2:
                investimentos.append(investimento2)
            # Seção 1: mês anterior
            investimento1 = self._extrair_investimento_secao(valores[0:6], row_idx, secao=1)
            if investimento1:
                # Guardar histórico do mês anterior dentro do registro do mês atual se mesmo ativo/corretora
                if investimento2 and investimento2['ativo'] == investimento1['ativo'] and investimento2['corretora'] == investimento1['corretora']:
                    historico = investimento2.setdefault('historico', [])
                    historico.append({
                        'mes': 'MES_ANTERIOR',
                        'valor_investido': investimento1['valor_investido'],
                        'valor_atual': investimento1['valor_atual']
                    })
                else:
                    # Caso não tenha par equivalente, adicionar como investimento separado (histórico isolado)
                    investimento1.setdefault('historico', []).append({
                        'mes': 'MES_ATUAL',
                        'valor_investido': investimento1['valor_investido'],
                        'valor_atual': investimento1['valor_atual']
                    })
                    investimentos.append(investimento1)
        
        # Agrupar por corretora
        corretoras = {}
        for inv in investimentos:
            corretora = inv.pop('corretora', 'Minha Corretora')
            if corretora not in corretoras:
                corretoras[corretora] = []
            corretoras[corretora].append(inv)
        
        return corretoras
    
    def _extrair_investimento_secao(self, valores: List[Any], row_idx: int, secao: int) -> Dict[str, Any] | None:
        """
        Extrai dados de investimento de uma seção da linha
        valores: lista com 6 elementos da seção
        Estrutura esperada: [RF/RV, Corretora, Ativo, ValorTexto, ValorNumerico, ...]
        """
        # Procurar corretora (geralmente na posição 0 ou 1)
        corretora = None
        for idx in [0, 1]:
            if len(valores) > idx and valores[idx] and isinstance(valores[idx], str):
                val = valores[idx].strip()
                if any(c in val.lower() for c in ['xp', 'nubank', 'nu invest', 'inter', 'btg', 'avenue', 'nomade', 'nômade']):
                    corretora = val
                    break
        
        # Procurar ticker/ativo (posições 1 ou 2)
        ativo = None
        for idx in [1, 2]:
            if len(valores) > idx and valores[idx]:
                val = str(valores[idx]).strip()
                # Validar se parece um ticker
                if val and not val.startswith(('U$', 'R$', '=', ' U$')) and len(val) < 20:
                    # Tickers conhecidos ou padrão de ticker
                    if (re.match(r'^[A-Z]{3,6}\d*[fF]?$', val) or 
                        val.upper() in ['NEM', 'VZ', 'MSFT', 'SCHD', 'VOO', 'VTI', 'SPY', 'QQQ', 'AAPL', 'GOOGL', 'AMZN'] or
                        'SELIC' in val.upper() or 'TESOURO' in val.upper()):
                        ativo = val.upper() if not any(x in val.upper() for x in ['SELIC', 'TESOURO']) else val
                        break
        
        if not ativo:
            return None
        
        # Procurar valores (posições 3-5)
        valores_numericos = []
        moeda = 'BRL'
        
        for idx in range(3, min(6, len(valores))):
            val = valores[idx]
            
            if val is None or val == '':
                continue
            
            # Se é número direto
            if isinstance(val, (int, float)) and val > 0:
                valores_numericos.append(float(val))
            
            # Se é string com moeda
            elif isinstance(val, str):
                val_str = val.strip()
                
                # Detectar moeda
                if 'U$' in val_str or 'US$' in val_str or '$' in val_str:
                    moeda = 'USD'
                elif 'R$' in val_str:
                    moeda = 'BRL'
                
                # Extrair número
                num_str = re.sub(r'[^\d,.]', '', val_str)
                num_str = num_str.replace(',', '.')
                try:
                    num = float(num_str)
                    if num > 0:
                        valores_numericos.append(num)
                except:
                    pass
        
        if not valores_numericos:
            # Aceitar se houver pelo menos um valor no índice 2 (valor atual direto)
            if len(valores) > 2 and isinstance(valores[2], (int, float)) and valores[2] > 0:
                valores_numericos = [float(valores[2])]
            else:
                return None
        
        # Usar primeiro valor como investido, segundo (se houver) como atual
        valor_investido = valores_numericos[0]
        valor_atual = valores_numericos[1] if len(valores_numericos) > 1 else valor_investido
        
        # Determinar tipo
        tipo = self._determinar_tipo(ativo)
        
        # Calcular quantidade e preço médio
        if tipo in ['Ações', 'ETF', 'FII', 'BDR']:
            # Para ativos de RV, tentar estimar quantidade
            if moeda == 'USD':
                # ETFs/ações US geralmente custam $50-300
                preco_estimado = 100
                quantidade = max(1, round(valor_investido / preco_estimado, 2))
                preco_medio = valor_investido / quantidade if quantidade > 0 else valor_investido
            else:
                # Ações BR geralmente custam R$10-100
                preco_estimado = 30
                quantidade = max(1, round(valor_investido / preco_estimado, 2))
                preco_medio = valor_investido / quantidade if quantidade > 0 else valor_investido
        else:
            # Para RF, quantidade = 1
            quantidade = 1
            preco_medio = valor_investido
        
        investimento = {
            'ativo': ativo,
            'tipo': tipo,
            'quantidade': quantidade,
            'preco_medio': preco_medio,
            'valor_investido': valor_investido,
            'valor_atual': valor_atual,
            'moeda': moeda,
            'data_aplicacao': datetime.now().strftime('%Y-%m-%d'),
            'observacoes': f'Importado da linha {row_idx}, seção {secao}',
            'corretora': corretora if corretora else 'Minha Corretora'
        }
        
        return investimento
    
    def _extrair_investimento_linha(self, valores: List[Any], row_idx: int) -> Dict[str, Any] | None:
        """DEPRECATED - Mantido para compatibilidade"""
        return None
    
    def _determinar_tipo(self, ativo: str) -> str:
        """Determina o tipo de ativo baseado no ticker"""
        ativo_upper = ativo.upper()
        
        # Ações brasileiras (terminam em 3, 4, 11, etc)
        if re.match(r'^[A-Z]{4}\d{1,2}[fF]?$', ativo_upper):
            if '11' in ativo_upper:
                return 'FII'
            return 'Ações'
        
        # ETFs conhecidos
        etfs_comuns = ['SCHD', 'VOO', 'VTI', 'SPY', 'QQQ', 'IVVB11', 'BOVA11', 'SMAL11']
        if ativo_upper in etfs_comuns:
            return 'ETF'
        
        # Criptomoedas
        if ativo_upper in ['BTC', 'ETH', 'USDT', 'BNB', 'SOL', 'ADA', 'XRP']:
            return 'Criptomoedas'
        
        # Tesouro/Renda Fixa
        if 'SELIC' in ativo_upper or 'TESOURO' in ativo_upper or 'CDB' in ativo_upper:
            return 'Tesouro Direto'
        
        # Ações americanas (geralmente 1-5 letras)
        if re.match(r'^[A-Z]{1,5}$', ativo_upper):
            return 'Ações'
        
        return 'Outros'
    
    def validar_importacao(self, corretoras: Dict[str, List[Dict]]) -> Tuple[int, List[str]]:
        """
        Valida dados importados
        Retorna: (total_investimentos, lista_avisos)
        """
        total = 0
        avisos = []
        
        for corretora, investimentos in corretoras.items():
            total += len(investimentos)
            
            for inv in investimentos:
                # Validar valores
                if inv['valor_investido'] <= 0:
                    avisos.append(f"{inv['ativo']}: Valor investido inválido ({inv['valor_investido']})")
                
                if inv['valor_atual'] <= 0:
                    avisos.append(f"{inv['ativo']}: Valor atual inválido ({inv['valor_atual']})")
                
                # Validar moeda
                if inv['moeda'] not in ['BRL', 'USD', 'EUR']:
                    avisos.append(f"{inv['ativo']}: Moeda desconhecida ({inv['moeda']})")
        
        return total, avisos


# Instância global
importador = ImportadorExcel()


if __name__ == '__main__':
    # Teste
    print("=== Teste de Importação ===\n")
    
    arquivo = 'Carteira.xlsx'
    if not os.path.exists(arquivo):
        print(f"❌ Arquivo {arquivo} não encontrado")
    else:
        try:
            corretoras = importador.importar_carteira(arquivo)
            total, avisos = importador.validar_importacao(corretoras)
            
            print(f"✅ Importação concluída!")
            print(f"   Corretoras: {len(corretoras)}")
            print(f"   Investimentos: {total}\n")
            
            for corretora, investimentos in corretoras.items():
                print(f"📊 {corretora}: {len(investimentos)} investimentos")
                for inv in investimentos[:3]:  # Mostrar primeiros 3
                    print(f"   - {inv['ativo']} ({inv['tipo']}): {inv['moeda']} {inv['valor_atual']:.2f}")
                if len(investimentos) > 3:
                    print(f"   ... e mais {len(investimentos) - 3}")
                print()
            
            if avisos:
                print(f"⚠️ Avisos ({len(avisos)}):")
                for aviso in avisos[:5]:
                    print(f"   - {aviso}")
                if len(avisos) > 5:
                    print(f"   ... e mais {len(avisos) - 5}")
        
        except Exception as e:
            print(f"❌ Erro: {e}")
            import traceback
            traceback.print_exc()
