# Contributing to Invest

Obrigado por se interessar em contribuir para o projeto Invest! Este documento fornece diretrizes e instruções para contribuir.

## Como Contribuir

### 1. Reportar Bugs

Se encontrar um bug, abra uma issue descrevendo:
- **Versão do Python** que você está usando
- **Sistema operacional**
- **Passos para reproduzir** o problema
- **Comportamento esperado** vs **comportamento atual**
- **Logs ou capturas de tela** relevantes

### 2. Sugerir Melhorias

Sugestões de novas features são bem-vindas! Descreva:
- **O problema que a feature resolve**
- **Sua solução proposta**
- **Exemplos de como seria usada**
- **Possíveis alternativas**

### 3. Enviar um Pull Request

1. **Fork o repositório**
2. **Crie uma branch** para sua feature (`git checkout -b feature/AmazingFeature`)
3. **Commit suas mudanças** (`git commit -m 'Add some AmazingFeature'`)
4. **Push para a branch** (`git push origin feature/AmazingFeature`)
5. **Abra um Pull Request**

## Padrões de Código

### Python Style Guide

Seguimos [PEP 8](https://pep8.org/):

```python
# Bom
def calcular_rentabilidade(valor_atual, valor_investido):
    """Calcula a rentabilidade percentual."""
    if valor_investido == 0:
        return 0
    return ((valor_atual - valor_investido) / valor_investido) * 100

# Evitar
def calc(va, vi):
    return ((va - vi) / vi) * 100 if vi != 0 else 0
```

### Comentários e Docstrings

```python
def obter_cotacao(ticker):
    """
    Obtém a cotação atual do ativo.
    
    Args:
        ticker (str): Símbolo do ativo (ex: 'PETR4')
    
    Returns:
        dict: Dicionário com 'preco' e 'variacao_dia'
        
    Raises:
        ValueError: Se o ticker for inválido
    """
    pass
```

### Commits

- Use mensagens descritivas em português
- Comece com um verbo no imperativo: "Add", "Fix", "Update", "Remove"
- Exemplo: `Fix progress bar not updating during initialization`

## Configuração do Ambiente

```bash
# Clone o repositório
git clone https://github.com/yourusername/Invest.git
cd Invest

# Crie um virtual environment
python -m venv venv

# Ative o environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Instale as dependências
pip install -r requirements.txt

# Instale em modo desenvolvimento
pip install -e .
```

## Testando Suas Mudanças

```bash
# Execute a aplicação
python Investimentos/Investimentos_GUI.py

# Verifique se há erros de sintaxe
python -m py_compile Investimentos/Investimentos_GUI.py
```

## Estrutura do Projeto

```
Invest/
├── Investimentos/          # Código-fonte principal
│   ├── Investimentos_GUI.py    # Aplicação principal
│   ├── cotacao_ativos.py       # Integração de cotações
│   ├── metricas.py             # Cálculos de métricas
│   ├── assistente_ia.py        # Interface com IA
│   └── ...
├── README.md               # Documentação principal
├── requirements.txt        # Dependências
├── setup.py                # Configuração de instalação
├── LICENSE                 # Licença MIT
└── .gitignore             # Arquivos ignorados
```

## Módulos Principais

### `Investimentos_GUI.py` (5000+ linhas)
- **SplashScreen**: Tela de inicialização com progresso
- **InvestimentosGUI**: Classe principal da aplicação
- Métodos: `_criar_menu()`, `_criar_grafico_donut()`, `_criar_grafico_linha()`

### `cotacao_ativos.py`
- Classe `CotacaoService` com fallback de 7 fontes de dados
- Suporte para Tesouro Direto via brfinance
- Cache de 15 minutos

### `metricas.py`
- Cálculos de rentabilidade
- Análises RF/RV
- Métricas por corretora

### `assistente_ia.py`
- Integração com Ollama (local)
- Análise de oportunidades de investimento
- Sugestões baseadas no perfil

## Problemas Conhecidos & TODOs

Veja `Investimentos/CHANGELOG.md` e issues do GitHub para:
- Features planejadas
- Bugs conhecidos
- Melhorias em progresso

## Licença

Este projeto está licenciado sob a Licença MIT - veja o arquivo `LICENSE` para detalhes.

## Agradecimentos

Obrigado por contribuir para tornar o Invest melhor! 🚀

---

**Perguntas?** Abra uma issue ou entre em contato através de [seu contato].
