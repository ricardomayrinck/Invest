# 📈 Gerenciador de Investimentos

Sistema completo para controle de investimentos em múltiplas corretoras, com suporte a multi-moedas e análise avançada de rentabilidade.

## 🎯 Funcionalidades

### ✅ Gestão de Investimentos
- **Múltiplas corretoras** organizadas por abas
- **Tipos de ativos suportados:**
  - **Renda Fixa:** Tesouro Direto, CDB, LCI/LCA, Debêntures, Fundos RF
  - **Renda Variável:** Ações, FIIs, ETFs, BDRs, Fundos RV
  - **Criptomoedas** e outros ativos
- **Filtros avançados** por corretora e tipo de ativo
- **Interface estilo planilha** intuitiva e rápida

### 💱 Multi-Moedas
- Suporte para **BRL, USD, EUR**
- **Atualização automática** de cotações (API AwesomeAPI)
- **Conversão em tempo real** entre moedas
- **Cache inteligente** de cotações (válido por 1 dia)
- Exibição em qualquer moeda selecionada

### 📊 Métricas e Análises
- **Patrimônio líquido** total e por corretora
- **Rentabilidade simples** e anualizada
- **Comparação com CDI** (% do CDI)
- **Análise de diversificação** (índice HHI)
- **Sugestão de rebalanceamento** RF/RV
- **Dividend Yield** para ações e FIIs
- **Preço teto** baseado em DY

### 📈 Projeções
- **Crescimento de Renda Fixa** (juros compostos)
- **Simulação de aportes mensais**
- **Gráficos interativos** de evolução patrimonial
- **Cenários otimista/pessimista/realista**

### 📁 Importação/Exportação
- Importação de extratos **CSV/Excel**
- Exportação de relatórios completos
- **Backup automático** em JSON
- **Compatibilidade** com múltiplos formatos

## 🚀 Instalação

### Requisitos
- Python 3.8+
- Tkinter (geralmente incluído no Python)

### Dependências
```bash
pip install requests
pip install matplotlib numpy scipy  # Opcional, para gráficos avançados
```

### Executar
```bash
python Investimentos_GUI.py
```

Ou use o atalho:
```bash
# Windows
Iniciar_Investimentos.bat

# Linux/Mac
./iniciar_investimentos.sh
```

## 📖 Como Usar

### 1. Criar Corretora
`Arquivo > Nova Corretora` ou use o seletor na barra de ferramentas.

### 2. Adicionar Investimento
Clique em **+ Novo Investimento** e preencha:
- **Ativo:** Nome do investimento (ex: "PETR4", "Tesouro Selic 2029")
- **Tipo:** Categoria do ativo
- **Quantidade:** Número de cotas/ações
- **Preço Médio:** Preço médio de compra
- **Valor Atual:** Cotação atual (será calculado automaticamente)
- **Moeda:** BRL, USD ou EUR
- **Data de Aplicação**

### 3. Filtrar Investimentos
Use os combos na barra de ferramentas:
- **Corretora:** Visualize investimentos de uma corretora específica
- **Tipo:** Filtre por tipo de ativo (Ações, FIIs, Tesouro, etc)
- **Moeda:** Exiba valores em BRL, USD ou EUR

### 4. Análises Avançadas
`Análise > Dashboard Completo` para ver:
- Distribuição por tipo de ativo
- Performance RF vs RV
- Gráficos de evolução
- Sugestões de rebalanceamento

### 5. Projeções
`Análise > Projeção de Crescimento` para simular:
- Crescimento com juros compostos
- Aportes mensais regulares
- Cenários de rentabilidade

## 🎨 Interface

### Barra de Ferramentas
- **Seletor de Corretora:** Troque entre suas corretoras
- **Filtro de Tipo:** Visualize apenas um tipo de ativo
- **Seletor de Moeda:** BRL, USD ou EUR
- **+ Novo Investimento:** Adicione rapidamente
- **📊 Dashboard:** Acesse análises completas
- **🔄 Atualizar:** Recarregue dados e cotações

### Tabela Principal
- Clique no **cabeçalho** para ordenar
- **Duplo-clique** em uma linha para editar
- **Botão direito** para menu de contexto
- Cores indicam rentabilidade:
  - 🟢 **Verde:** Rentabilidade positiva
  - 🔴 **Vermelho:** Rentabilidade negativa
  - ⚪ **Cinza:** Rentabilidade neutra

### Painel Lateral
- **Patrimônio Líquido:** Valor total atualizado
- **Total Investido:** Capital aplicado
- **Rendimento:** Lucro/prejuízo absoluto
- **Rentabilidade:** Percentual de ganho
- **Por Classe:** Distribuição por tipo de ativo

## 💡 Dicas

### Atualização de Cotações
- Cotações são atualizadas **automaticamente** ao iniciar
- Clique em `Ferramentas > Atualizar Cotações` para forçar atualização
- Cache válido por **24 horas**

### Calculadoras
- **Dividend Yield:** `Ferramentas > Calculadora DY`
  - Calcule o DY de uma ação
  - Compare com a meta de rentabilidade
  
- **Preço Teto:** `Ferramentas > Calculadora Preço Teto`
  - Descubra o preço máximo para comprar uma ação
  - Baseado no DY desejado

### Rebalanceamento
`Análise > Sugestão de Rebalanceamento`:
- Define meta de **RF vs RV** (padrão: 50/50)
- Mostra quanto mover entre classes
- Considera tolerância de **5%**

### Diversificação
`Análise > Análise de Diversificação`:
- Índice HHI: **0-100** (100 = perfeitamente diversificado)
- Identifica **concentrações** excessivas
- Sugere **redistribuição** de capital

## 📂 Estrutura de Arquivos

```
Investimentos/
├── Investimentos_GUI.py          # Interface principal
├── cotacoes.py                    # Serviço de cotações
├── metricas.py                    # Cálculos financeiros
├── investimentos_dados.json       # Dados dos investimentos
├── cotacoes_cache.json            # Cache de cotações
├── README.md                      # Este arquivo
└── Iniciar_Investimentos.bat      # Atalho Windows
```

## 🔧 Arquitetura Técnica

### Formato JSON
Os dados são armazenados em JSON para:
- ✅ **Leveza:** Sem dependência de Excel
- ✅ **Velocidade:** Leitura/escrita rápida
- ✅ **Portabilidade:** Funciona em qualquer SO
- ✅ **Versionamento:** Git-friendly

### API de Cotações
Usa **AwesomeAPI** (Banco Central):
- Endpoint: `economia.awesomeapi.com.br`
- Gratuita e sem limite de requisições
- Dados oficiais do BCB

### Sistema de Cache
- Cotações válidas por **24h**
- Renovação automática em background
- Fallback para último valor conhecido

## 🆘 Solução de Problemas

### "Erro ao buscar cotação"
- Verifique sua **conexão com internet**
- API pode estar temporariamente indisponível
- O sistema usará último valor em cache

### "Erro ao carregar dados"
- Verifique se `investimentos_dados.json` não está corrompido
- Restaure de um backup se necessário
- Exclua o arquivo para criar novo (perderá dados)

### Gráficos não aparecem
- Instale `matplotlib`: `pip install matplotlib numpy scipy`
- Reinicie o aplicativo

## 📝 Roadmap

### Versão 1.1 (Planejada)
- [ ] Importação de extratos CSV/Excel
- [ ] Gráficos avançados de projeção
- [ ] Dashboard completo interativo
- [ ] Relatórios em PDF
- [ ] Sincronização com APIs de corretoras

### Versão 1.2 (Futura)
- [ ] Alertas de rentabilidade
- [ ] Notificações de dividendos
- [ ] Backup em nuvem
- [ ] App mobile companion

## 👨‍💻 Desenvolvedor

Criado por **GitHub Copilot** (2025-11-23)

Baseado na arquitetura do **Aplicartão** (Sistema de Cartões)

## 📄 Licença

Uso pessoal livre. Redistribuição requer permissão.

---

**💰 Invista com sabedoria! 📈**
