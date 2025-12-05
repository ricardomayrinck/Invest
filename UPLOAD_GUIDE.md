# 🚀 Guia de Upload - Repositório Invest

## Status do Repositório Local

✅ **Repositório Git Inicializado**
- Localização: `c:\Jr\Invest`
- Remote Configurado: `https://github.com/ricardomayrinck/Invest.git`
- Branch: `master`
- Commits: 4

### Commits Realizados:
1. `Initial commit` - Aplicação principal com todos os módulos
2. `docs: Add contributing guidelines` - Documentação e diretrizes
3. `chore: Remove personal financial images` - Limpeza de dados sensíveis
4. `ci: Add GitHub Actions workflow` - Automação de testes

## Pré-requisitos para Upload

### 1. Conta GitHub
- Ir para: https://github.com/ricardomayrinck (já existe)
- Fazer login se necessário

### 2. Token de Acesso Pessoal
- Acessar: https://github.com/settings/tokens
- Clicar em "Generate new token" → "Generate new token (classic)"
- Selecionar escopos:
  - ✓ `repo` (repositório completo)
  - ✓ `workflow` (GitHub Actions)
- Copiar o token (use apenas uma vez!)

### 3. Git Configurado Localmente
```bash
git config --global user.name "Seu Nome"
git config --global user.email "seu.email@example.com"
```

## Executar o Upload

### Passo 1: Criar Repositório no GitHub

1. Acessar: https://github.com/new
2. Nome do repositório: `Invest`
3. Descrição: `Investment Portfolio Manager - GUI application for managing investments`
4. Visibilidade: **Public** (se deseja compartilhar) ou **Private** (privado)
5. Não inicializar com README, .gitignore ou license (já temos)
6. Clicar em "Create repository"

### Passo 2: Fazer Push do Código

```bash
cd c:\Jr\Invest
git push -u origin master
```

**Quando solicitado:**
- Username: `ricardomayrinck`
- Password: `[seu token de acesso]`

### Alternativa: Usar SSH (mais seguro)

Se preferir usar SSH:

```bash
# Gerar chave SSH (se não tiver)
ssh-keygen -t ed25519 -C "seu.email@example.com"

# Adicionar chave pública ao GitHub:
# https://github.com/settings/ssh/new

# Configurar remote para SSH
git remote set-url origin git@github.com:ricardomayrinck/Invest.git

# Fazer push
git push -u origin master
```

## Verificar o Upload

Após fazer push, verificar em: https://github.com/ricardomayrinck/Invest

Você verá:
- ✅ 4 commits no histórico
- ✅ Todos os arquivos (exceto imagens/sensíveis)
- ✅ README.md renderizado
- ✅ Workflow GitHub Actions

## Ativar GitHub Pages (Opcional)

Se desejar documentação online:

1. Settings → Pages
2. Source: Deploy from a branch
3. Branch: `master` / folder: `docs/` (se tiver)

## GitHub Actions

O repositório inclui automação para:
- Verificação de sintaxe Python
- Testes em múltiplas versões (3.10, 3.11, 3.12, 3.13)
- Linting com flake8

Status dos workflows aparecerá em: https://github.com/ricardomayrinck/Invest/actions

## Próximas Melhorias

- [ ] Adicionar mais testes unitários
- [ ] Configurar Coverage reports
- [ ] Adicionar Docker support
- [ ] Publicar releases
- [ ] Documentação no GitHub Pages

---

**Dúvidas?** Consulte:
- GitHub Docs: https://docs.github.com
- Git Basics: https://git-scm.com/book/en/v2

**Sucesso no upload!** 🎉
