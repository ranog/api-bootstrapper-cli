# Arquitetura do API Bootstrapper CLI

## Propósito

Este documento descreve a arquitetura existente do `api-bootstrapper-cli`, seus
fluxos principais, contratos, limites de IO e pontos de extensão. Ele registra a
realidade atual; decisões futuras devem ser materializadas em especificações ou ADRs
antes de alterar estas fronteiras.

As regras normativas permanecem na
[constituição](../.specify/memory/constitution.md) e no [AGENTS.md](../AGENTS.md).

## Visão geral

O produto expõe o mesmo domínio de bootstrap por duas entradas: uma CLI Typer e uma
API HTTP FastAPI. A CLI também oferece comandos especializados para Docker, Alembic,
Mypy, pre-commit e instalação de skills.

```mermaid
flowchart TD
    User[Developer or automation] --> CLI[Typer CLI]
    User --> API[FastAPI HTTP API]
    CLI --> Commands[Command adapters]
    API --> UseCases[Use cases]
    Commands --> UseCases
    Commands --> Managers[Managers]
    UseCases --> Services[Services]
    Services --> Protocols[Protocols]
    Protocols --> Managers
    Managers --> IO[Shell and filesystem boundaries]
    IO --> Tools[pyenv, Poetry, uv, Git, Docker and Alembic]
```

As setas de `Commands` diretamente para `Managers` representam o estado atual.
Fluxos reutilizados por mais de uma entrada devem convergir em use cases, como já
acontece com `bootstrap-env`.

## Camadas e responsabilidades

| Área | Responsabilidade | Arquivos principais |
|---|---|---|
| Entradas | Registrar comandos, rotas e processo do servidor | `cli.py`, `api/app.py`, `api/server.py` |
| Adaptadores | Converter opções ou payloads em chamadas da aplicação e apresentar resultados | `commands/`, `api/app.py` |
| Aplicação | Definir requests, responses e coordenar casos de uso | `core/bootstrap_env_use_case.py`, `core/init_project_use_case.py` |
| Serviços | Coordenar múltiplos contratos em um fluxo reutilizável | `core/environment_service.py` |
| Managers | Encapsular uma ferramenta externa ou responsabilidade coesa | `core/*_manager.py` |
| IO | Centralizar execução de processos e operações de arquivos | `core/shell.py`, `core/files.py` |
| Distribuição de skills | Instalar e validar skills empacotadas | `core/skills_installer.py`, `skills_validation.py`, `embedded_skills/` |

O projeto ainda não possui pacotes físicos chamados `application`, `domain` e
`infrastructure`. A separação é feita por responsabilidade dentro de `core/`.
Novos pacotes só devem ser introduzidos quando houver ganho concreto de coesão ou
testabilidade.

## Regras de dependência

As dependências desejadas seguem estas direções:

```text
cli.py ──> commands/ ──> use cases/services ──> protocols
api/   ─────────────────> use cases/services ──> protocols
                                      managers ──> shell/files
```

- `core/` não pode depender de `commands/` ou `api/`.
- Commands e rotas não devem conter regras de negócio.
- Use cases podem escolher e coordenar implementações.
- Services coordenam contratos, sem conhecer detalhes de CLI ou HTTP.
- Managers isolam ferramentas externas.
- Shell e filesystem não devem ficar espalhados pelas entradas.

## Fluxo de referência: bootstrap do ambiente

`bootstrap-env` é o fluxo mais completo e reutilizável da arquitetura atual.

1. A CLI ou a API recebe `path`, versão do Python, opção de instalação e manager.
2. O adaptador cria `BootstrapEnvironmentRequest`.
3. `BootstrapEnvironmentUseCase` seleciona o conjunto de implementações:
   - `PyenvManager` + `PoetryManager`; ou
   - `UvPythonManager` + `UvDependencyManager`.
4. `EnvironmentBootstrapService` valida pré-requisitos e coordena:
   - instalação e seleção da versão do Python;
   - criação ou atualização do `pyproject.toml`;
   - criação do ambiente virtual;
   - instalação de dependências;
   - configuração do VSCode.
5. O service retorna `EnvironmentSetupResult`.
6. A CLI apresenta mensagens Rich; a API serializa o resultado como JSON.

```text
CLI bootstrap-env ─┐
                   ├─> BootstrapEnvironmentUseCase
POST /bootstrap-env┘             │
                                 v
                    EnvironmentBootstrapService
                      │         │          │
                      v         v          v
               Python manager  Dependency  VSCodeWriter
                      │         manager     │
                      └──────> shell/files <┘
```

Esse compartilhamento impede que o comportamento de bootstrap seja duplicado entre
CLI e HTTP.

## Fluxo atual do init

`init` é um adaptador Typer para o `InitializeProjectUseCase`. O catálogo local
`ProfileCatalog` contém o profile padrão `fastapi-postgres-api` na versão `1.0.0`;
identificadores são exatos e não há descoberta remota, plugins ou seleção
interativa.

`init --list-profiles` é uma ação eager e terminal: apenas lê o catálogo, não exige
`--python` e não toca no target. Para inicialização, o adaptador resolve o profile,
apresenta seu resumo e cria `InitializeProjectRequest` com path, versão de Python,
manager, instalação e seleção explícita ou implícita.

O use case executa, nesta ordem:

1. resolve o profile e valida a metadata existente;
2. faz preflight do manifesto de paths gerenciados;
3. aplica o scaffold do profile;
4. delega ambiente a `BootstrapEnvironmentUseCase`;
5. configura pre-commit;
6. grava `.api-bootstrapper.json` atomicamente por último.

`ProjectMetadataStore` é a fronteira de IO da metadata. Ela aceita somente o schema
v1 e o mesmo identifier/versão do profile instalado; mismatch ou schema inválido
interrompem o fluxo antes de mutação. Falhas após o scaffold levantam
`InitializationFailure`, conservam artefatos seguros e orientam retry; não há
rollback automático.

O manifesto do profile distingue `CREATE_ONLY`, `MERGE` e `REUSE`. Conteúdo
existente de `CREATE_ONLY` é preservado, `.gitignore` recebe somente entradas
aditivas e `.env.local`/`.env.testing` nunca são gerenciados. `core/files.py`
mantém os geradores concretos, enquanto `core/project_profiles.py` declara o
contrato, preflight e classificação observável de artifacts.

## Outros comandos

| Comando | Delegação atual | Principais efeitos |
|---|---|---|
| `add-alembic` | `AlembicManager` | arquivos Alembic, dependências, Docker Compose e migrations opcionais |
| `add-docker` | `core/files.py` | Dockerfile |
| `add-mypy` | `MypyManager` | configuração e dependência do MyPy |
| `add-pre-commit` | `PreCommitManager` | configuração, dependências e hooks Git |
| `install-skills` | `skills_installer.py` | skills Codex no destino selecionado |
| `install-agent-skills` | `skills_installer.py` | Agent Skills no destino selecionado |

Comandos simples podem delegar diretamente a um manager. Um use case é necessário
quando a coordenação for reutilizada por outra entrada, envolver múltiplas
responsabilidades ou tornar o command difícil de testar como adaptador.

## Contratos e implementações

Os contratos em `core/protocols.py` isolam o bootstrap das ferramentas concretas:

| Contrato | Implementações atuais | Responsabilidade |
|---|---|---|
| `PythonEnvironmentManager` | `PyenvManager`, `UvPythonManager` | instalar, selecionar e localizar Python |
| `DependencyManager` | `PoetryManager`, `UvDependencyManager` | configurar ambiente e dependências |
| `EditorConfigWriter` | `VSCodeWriter` | escrever configuração do editor |
| `Logger` | `RichLogger` | emitir mensagens sem acoplar o service ao Rich |

`ManagerChoice` representa as combinações suportadas em runtime. Adicionar um novo
backend exige implementar os contratos aplicáveis, ampliar a escolha pública e
atualizar a factory do use case com testes de comportamento.

Managers de Alembic, MyPy e pre-commit ainda não possuem protocolos porque existe
uma única implementação concreta e os commands não precisam selecionar outra em
runtime.

## Limites de IO

### Shell

`core/shell.py` oferece `exec_cmd`, `CommandResult` e `ShellError`. Managers devem
usar esse limite para executar ferramentas externas e traduzir falhas para erros
acionáveis.

`EnvironmentBootstrapService` ainda chama `subprocess.run` diretamente para validar
o Python do ambiente existente. Esse ponto deve migrar para um limite injetável
quando o fluxo for alterado, sem motivar uma refatoração isolada sem teste de
comportamento.

### Filesystem

`core/files.py` concentra operações de leitura, escrita e os geradores concretos do
scaffold FastAPI, Makefile, Docker e Compose. `core/project_profiles.py` é a
fronteira que declara quais desses paths são gerenciados, suas políticas de escrita
e a classificação `created`/`preserved`/`updated`/`skipped`.

`VSCodeWriter` preserva configurações existentes e realiza escrita atômica do JSON.
`SkillsInstaller` usa recursos empacotados e copia distribuições completas para o
destino configurado.

## Tratamento de erros e apresentação

- Managers e services levantam erros Python com contexto da operação.
- Commands convertem falhas esperadas em mensagem Rich e `typer.Exit(1)`.
- A API converte precondições inválidas em HTTP 400 e falhas de execução em HTTP
  500 sem expor detalhes internos.
- Resultados reutilizáveis são dataclasses; payloads HTTP são modelos Pydantic.

Não existe ainda um modelo único de erro para todos os comandos. A padronização deve
ser feita por comportamento observável e compatibilidade, não por uma hierarquia
abstrata criada antecipadamente.

## Testes e validação

Os testes espelham as áreas de produção:

- `tests/unit/`: regras isoladas, managers, commands e adaptadores HTTP;
- `tests/integration/`: cooperação entre managers, filesystem e configuração;
- `tests/e2e/`: fluxos completos observáveis pela CLI.

Os gates locais e de CI são:

```bash
make format
make test
make check
make validate-skills
make build
```

Testes novos devem usar contratos públicos. Testes legados que acessam membros
privados constituem dívida conhecida e devem ser substituídos incrementalmente
quando o comportamento correspondente for alterado.

## Pontos de extensão

### Novo comando

1. definir comportamento e contrato público;
2. manter parsing e apresentação em `commands/`;
3. delegar a um manager, service ou use case conforme a complexidade;
4. registrar o comando em `cli.py` sem remover aliases existentes;
5. cobrir comportamento, erros e ajuda pública.

### Nova ferramenta externa

Criar um manager quando houver uma responsabilidade coesa e isolada. Criar um
protocol somente quando múltiplas implementações ou substituição em runtime forem
necessárias.

### Nova entrada HTTP

Rotas devem reutilizar use cases existentes. Um command Typer não é uma API de
aplicação e não deve ser chamado por uma rota.

### Novo profile

Um novo profile deve ser uma definição imutável no catálogo instalado, com
identifier lowercase kebab-case, versão `MAJOR.MINOR.PATCH`, propósito,
capacidades, manifesto de paths e scaffold callable. O catálogo deve manter um
default resolvível e determinístico. A adição não autoriza discovery remoto,
templates arbitrários, migração automática nem mudança do contrato do profile
existente.

## Dívidas e zonas de impacto conhecidas

| Área | Estado atual | Direção segura |
|---|---|---|
| `init` | adaptador fino para catálogo e use case | preservar opções públicas e manter regras no core |
| Commands | `add-pre-commit` acessa `_detect_manager` | expor resultado público suficiente no manager |
| `files.py` | contém primitivas de IO e templates do scaffold | evoluir somente junto do manifesto do profile |
| DTOs | apenas `bootstrap-env` possui request/response explícitos | adicionar quando houver reutilização ou contrato relevante |
| Erros | tradução varia por command | padronizar mensagens e categorias de forma incremental |
| Testes | existem testes de membros privados | migrar para efeitos observáveis ao tocar cada fluxo |

Essas dívidas não exigem uma reescrita em camadas. Cada correção deve acompanhar uma
feature concreta, com teste de caracterização e preservação dos contratos públicos.

## Limites dos profiles

Profiles são locais e empacotados. A feature não altera a API HTTP, não adiciona
endpoint de profile, não executa migrations de profile, não controla concorrência
no mesmo target e não faz rollback de ferramentas externas. Essas expansões exigem
uma especificação própria.
