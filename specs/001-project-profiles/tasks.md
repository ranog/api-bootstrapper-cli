# Tasks: Project Profiles

**Input**: Design documents from `/specs/001-project-profiles/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`,
`contracts/`, `quickstart.md`

**Tests**: Obrigatórios. A constituição exige Red-Green-Refactor e validação por
comportamento público. Cada tarefa RED deve falhar pelo motivo esperado antes da
tarefa de produção correspondente; depois do GREEN, execute o teste focal novamente.

**Organization**: As tarefas estão agrupadas por user story para permitir entrega e
validação incremental. O fluxo recomendado é executar uma tarefa por vez e integrar
somente pares RED/GREEN completos.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Pode ser preparada em paralelo porque usa arquivos diferentes e não
  depende de uma tarefa incompleta indicada nesta lista.
- **[Story]**: Mapeia a tarefa para a user story correspondente (`US1`, `US2`, `US3`).
- Toda tarefa identifica os arquivos exatos que pode alterar.

---

## Phase 1: Setup — Compatibility Baseline

**Purpose**: Proteger os contratos públicos existentes antes de mover a orquestração
do comando `init`.

- [X] T001 Adicionar caracterização pública ainda verde para `init --help`, exigência de `--python`, aliases e a matriz preexistente manager `pyenv`/`uv`, install/no-install e path explícito/default usando `CliRunner` em `tests/unit/commands/test_init.py` e `tests/unit/test_cli.py`

**Checkpoint**: O comportamento público anterior à feature está protegido sem novas
asserções sobre chamadas entre commands ou membros privados.

---

## Phase 2: Foundational — Profile and Metadata Contracts

**Purpose**: Criar os contratos compartilhados que bloqueiam todas as user stories.

**⚠️ CRITICAL**: Nenhuma user story deve começar antes deste phase estar verde.

- [X] T002 Escrever testes RED para identificador exato, SemVer estrito, metadata/capacidades/scaffold obrigatórios, manifesto autoritativo relativo sem duplicação, catálogo ordenado, default único e default resolvível em `tests/unit/core/test_project_profiles.py`
- [X] T003 Implementar os modelos imutáveis `ManagedPath`, `ArtifactResult`, `ProjectProfile` e `ProfileCatalog`, com validações e erros públicos mínimos, em `src/api_bootstrapper_cli/core/project_profiles.py`
- [X] T004 Escrever testes RED do profile instalado `fastapi-postgres-api` `1.0.0`, incluindo propósito, capacidades, todos os paths/tipos/políticas/owners do manifesto autoritativo e scaffold atual sobre `tmp_path`, em `tests/integration/test_project_profile_generation.py`
- [X] T005 Implementar o catálogo instalado e o scaffold composto do profile padrão reutilizando os geradores existentes em `src/api_bootstrapper_cli/core/project_profiles.py` e `src/api_bootstrapper_cli/core/files.py`
- [X] T006 [P] Escrever testes RED para leitura ausente, leitura válida, validação do schema v1 e escrita JSON atômica de `.api-bootstrapper.json` em `tests/unit/core/test_project_metadata.py`
- [X] T007 Implementar `ProjectMetadata` e o store de metadata com biblioteca padrão e substituição atômica em `src/api_bootstrapper_cli/core/project_metadata.py`

**Checkpoint**: O catálogo instalado pode ser consultado sem IO externo, o profile
padrão pode aplicar o scaffold atual e o contrato de metadata possui leitura/escrita
testável.

---

## Phase 3: User Story 1 — Initialize with a Project Profile (Priority: P1) 🎯 MVP

**Goal**: Inicializar com o profile padrão implícito ou explícito, preservar as
capacidades atuais, respeitar o manager escolhido e registrar a versão aplicada.

**Independent Test**: Inicializar dois targets vazios com as mesmas entradas, um sem
`--profile` e outro com `--profile fastapi-postgres-api`; ambos devem produzir
capacidades equivalentes, informar o profile sem confirmação e gravar metadata v1.

### Tests and implementation for User Story 1

- [X] T008 [US1] Escrever testes RED do `InitializeProjectUseCase` para resolução default/explícita, propagação de Python/manager/install, ordem scaffold→ambiente→pre-commit→metadata e outcome observável em `tests/unit/core/test_init_project_use_case.py`
- [X] T009 [US1] Implementar request, outcome, dependências injetáveis e happy path do `InitializeProjectUseCase` em `src/api_bootstrapper_cli/core/init_project_use_case.py`
- [X] T010 [P] [US1] Escrever testes RED via `CliRunner` para `--profile`, default implícito, resumo antes de alterações, ausência de prompt e mensagens de sucesso com profile/metadata em `tests/unit/commands/test_init.py`
- [X] T011 [US1] Tornar `commands/init.py` um adaptador fino que monta a request, delega ao use case e apresenta resumo/outcome, preservando opções e aliases, em `src/api_bootstrapper_cli/commands/init.py`
- [X] T012 [US1] Adicionar aceitação com filesystem real para a matriz de compatibilidade e metadata, executando a suíte health/CRUD com dependências instaladas em um manager e validando nos dois managers o serviço PostgreSQL, comandos gerados e Alembic disponível sem `alembic.ini`/`alembic/`, em `tests/integration/test_project_profile_generation.py`

**Checkpoint**: US1 funciona de forma independente e constitui o MVP. O comando
antigo continua válido, mas sua coordenação agora pertence ao use case.

---

## Phase 4: User Story 2 — Discover Available Profiles (Priority: P2)

**Goal**: Listar todos os profiles instalados, com default, versão e propósito, sem
exigir inputs de criação nem produzir efeitos colaterais.

**Independent Test**: Executar `init --list-profiles` sobre um target com conteúdo e
sem `--python`; a listagem completa deve sair com código 0 e o target deve permanecer
byte a byte inalterado, mesmo com opções de inicialização inválidas.

### Tests and implementation for User Story 2

- [X] T013 [US2] Escrever testes RED via `CliRunner` para help, listagem sem `--python`, ordem estável, marcador default, precedência sobre opções válidas/inválidas e ausência de mutação em `tests/unit/commands/test_init.py`
- [X] T014 [US2] Implementar `--list-profiles` como callback Typer eager com guarda de `resilient_parsing`, renderização somente do catálogo e saída terminal em `src/api_bootstrapper_cli/commands/init.py`
- [X] T015 [US2] Adicionar teste end-to-end da listagem sobre diretório sentinela, incluindo precedência sobre `--path`, `--profile`, `--manager` e instalação, em `tests/e2e/test_cli_commands.py`

**Checkpoint**: US2 pode ser demonstrada somente com o catálogo instalado e não
depende de ferramentas de ambiente, rede ou filesystem do target.

---

## Phase 5: User Story 3 — Reject Unsafe Profile Execution (Priority: P3)

**Goal**: Rejeitar profiles, metadata e estruturas inseguras antes de mutações;
preservar conteúdo existente e permitir retomada idempotente após falhas parciais.

**Independent Test**: Um profile desconhecido deve falhar sem criar o target; uma
reexecução válida deve preservar bytes existentes e completar artefatos ausentes; um
mismatch de versão deve falhar sem migração ou alteração do projeto.

### Tests and implementation for User Story 3

- [X] T016 [US3] Escrever testes RED para profile explicitamente desconhecido ou com case/whitespace diferentes, garantindo IDs válidos no erro, ausência de fallback e zero colaboradores executados em `tests/unit/core/test_init_project_use_case.py`
- [X] T017 [US3] Implementar erros acionáveis de resolução sem normalização ou fallback e garantir resolução antes de qualquer IO em `src/api_bootstrapper_cli/core/project_profiles.py` e `src/api_bootstrapper_cli/core/init_project_use_case.py`
- [X] T018 [P] [US3] Escrever testes RED com filesystem real para arquivo onde se espera diretório, diretório onde se espera arquivo e symlink gerenciado, comprovando ausência de outras criações em `tests/integration/test_project_profile_generation.py`
- [X] T019 [US3] Implementar preflight do manifesto e paths condicionais ao manager antes do scaffold em `src/api_bootstrapper_cli/core/project_profiles.py` e `src/api_bootstrapper_cli/core/init_project_use_case.py`
- [X] T020 [US3] Escrever testes RED para JSON inválido, schema não suportado, identifier/version mismatch e interrupção antes de colaboradores em `tests/unit/core/test_project_metadata.py` e `tests/unit/core/test_init_project_use_case.py`
- [X] T021 [US3] Implementar validação acionável da metadata, compatibilidade exata e bloqueio de migração automática em `src/api_bootstrapper_cli/core/project_metadata.py` e `src/api_bootstrapper_cli/core/init_project_use_case.py`
- [X] T022 [US3] Escrever testes RED para classificação de artifacts, preservação byte a byte de user-owned/`CREATE_ONLY`, merge aditivo idempotente com conteúdo não relacionado intacto, proteção de `.env.local`/`.env.testing` e criação apenas do que falta em `tests/integration/test_project_profile_generation.py`
- [X] T023 [US3] Implementar classificação `created/preserved/updated/skipped` e políticas `CREATE_ONLY`/`MERGE`/`REUSE` sem substituir conteúdo do usuário em `src/api_bootstrapper_cli/core/files.py` e `src/api_bootstrapper_cli/core/project_profiles.py`
- [X] T024 [US3] Escrever testes RED de falha por etapa, artifacts concluídos, ausência de metadata após sucesso incompleto e retry idempotente em `tests/unit/core/test_init_project_use_case.py` e `tests/integration/test_project_profile_generation.py`
- [X] T025 [US3] Implementar erro com etapa, artifacts concluídos e orientação de retry sem rollback em `src/api_bootstrapper_cli/core/init_project_use_case.py`
- [X] T026 [P] [US3] Escrever testes RED via `CliRunner` para mensagens de profile inválido, conflito, mismatch e falha parcial, sempre com profile, etapa e próximo passo em `tests/unit/commands/test_init.py`
- [X] T027 [US3] Implementar tradução e apresentação dos erros previsíveis sem ocultar a causa encadeada em `src/api_bootstrapper_cli/commands/init.py`
- [X] T028 [US3] Adicionar testes end-to-end para rejeição sem mutação, preservação byte a byte, retry parcial e incompatibilidade de versão usando limites externos controlados em `tests/e2e/test_cli_commands.py`

**Checkpoint**: Todas as user stories estão funcionais. Erros anteriores à escrita
não alteram o target; falhas posteriores preservam artefatos seguros e orientam retry.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Documentar o contrato entregue e executar os gates finais sem ampliar o
escopo da feature.

- [X] T029 [P] Documentar seleção, listagem, metadata, retry e limites de profiles em `README.md`
- [X] T030 [P] Atualizar o fluxo real de `init`, catálogo, metadata e fronteiras de IO em `docs/architecture.md`
- [X] T031 Executar todos os cenários locais aplicáveis e corrigir somente divergências encontradas no guia `specs/001-project-profiles/quickstart.md`
- [X] T032 Executar `make format`, `make test`, `make check`, `make validate-skills` e `make build` definidos em `Makefile`, corrigindo apenas falhas causadas pela feature nos arquivos afetados

---

## Dependencies & Execution Order

### Phase dependencies

- **Phase 1 — Setup**: sem dependências; estabelece o baseline de compatibilidade.
- **Phase 2 — Foundational**: depende de T001 e bloqueia todas as user stories.
- **Phase 3 — US1**: depende de T002–T007; entrega o MVP.
- **Phase 4 — US2**: depende de T002–T005. Funcionalmente pode começar após a
  foundation, mas a ordem US1→US2 evita conflito simultâneo em `commands/init.py` e
  `tests/unit/commands/test_init.py`.
- **Phase 5 — US3**: depende de US1 para o fluxo de execução e metadata. Não depende
  funcionalmente da listagem de US2, embora ambas alterem o adaptador CLI.
- **Phase 6 — Polish**: depende das user stories que serão entregues.

### User story dependency graph

```text
Setup (T001)
   |
   v
Foundation (T002-T007)
   |                 \
   v                  v
US1 / MVP (T008-T012)  US2 listing (T013-T015)
   |
   v
US3 safety (T016-T028)
   \                 /
    v               v
      Polish (T029-T032)
```

### Within each user story

1. Escrever o menor teste público AAA da tarefa RED.
2. Executar o teste focal e confirmar que falha pelo comportamento ausente.
3. Aguardar autorização antes da tarefa de produção correspondente quando o fluxo
   estiver sendo conduzido interativamente.
4. Implementar somente o necessário para o GREEN.
5. Executar o teste focal e os testes relacionados.
6. Refatorar apenas com os testes verdes e integrar o par RED/GREEN completo.

### Parallel opportunities

- T006 pode ser preparada em paralelo com T004–T005 após T003, pois usa o módulo de
  testes de metadata.
- T008 e T010 podem ter os testes RED preparados em paralelo após a foundation; T011
  ainda depende do contrato implementado em T009.
- T016 e T018 podem ser preparados em paralelo, pois cobrem unit e filesystem em
  arquivos diferentes.
- T024 e T026 podem ser preparados em paralelo depois das validações anteriores.
- T029 e T030 podem ser executadas em paralelo após estabilizar os contratos.

## Parallel Examples

### User Story 1

```text
Task T008: RED do use case em tests/unit/core/test_init_project_use_case.py
Task T010: RED do adaptador CLI em tests/unit/commands/test_init.py
```

Depois, executar T009 antes de T011 e convergir em T012.

### User Story 2

O par T013→T014 é deliberadamente sequencial porque o callback eager é guiado pelo
contrato CLI. T015 é a validação end-to-end posterior. A story inteira pode ser
preparada após a foundation se não houver edição concorrente de `commands/init.py`.

### User Story 3

```text
Task T016: RED de resolução segura em tests/unit/core/test_init_project_use_case.py
Task T018: RED de conflitos reais em tests/integration/test_project_profile_generation.py

Task T024: RED de falha/retry em tests/unit/core/test_init_project_use_case.py e tests/integration/test_project_profile_generation.py
Task T026: RED de mensagens em tests/unit/commands/test_init.py
```

## Requirements Coverage

| Requirements | Primary tasks |
|---|---|
| FR-001, FR-002, FR-003, FR-020 | T002–T005 |
| FR-004, FR-005, FR-008, FR-009, FR-010, FR-015, FR-018 | T001, T006–T012 |
| FR-006, FR-007 | T013–T015 |
| FR-011, FR-012 | T002–T003, T016–T017, T026–T028 |
| FR-013, FR-014 | T018–T019, T022–T025, T028 |
| FR-016, FR-017 | T024–T028 |
| FR-019 | T020–T021, T026–T028 |
| SC-001, SC-005, SC-006 | T001, T008–T012 |
| SC-002 | T013–T015 |
| SC-003, SC-004, SC-007 | T016–T028 |

## Implementation Strategy

### MVP first — User Story 1

1. Concluir T001 para proteger compatibilidade.
2. Concluir T002–T007 para catálogo, scaffold e metadata.
3. Executar T008→T009 e T010→T011 em Red-Green-Refactor.
4. Validar T012 e parar para revisar o MVP antes de ampliar o comportamento.

### Incremental delivery

1. **MVP**: default/explícito + metadata, preservando managers e capacidades.
2. **Discovery**: listagem eager e side-effect-free, sem alterar o MVP.
3. **Safety**: rejeição antecipada, preflight, mismatch e retry idempotente.
4. **Polish**: documentação, quickstart e todos os gates locais.

## Notes

- Não criar `Protocol`, plugin, catálogo remoto, engine de templates, endpoint HTTP,
  journal, rollback ou migração automática nesta feature.
- Não mover todos os templates de `core/files.py`; alterar somente o necessário para
  o contrato de preservação e resultado observável.
- Testes novos devem usar APIs públicas, `CliRunner`, `tmp_path` e limites externos
  injetados, com nomes `test_should_*`; não chamar callbacks, funções, métodos ou
  classes privadas.
- Efeitos reais de package managers, lockfiles, ambientes e hooks não são revertidos;
  a evidência local deve declarar quando esses limites forem substituídos por fakes.
- Finalizar uma tarefa por vez, preservar arquivos não relacionados e não iniciar a
  próxima mudança de produção sem o RED correspondente confirmado.

---

## Phase 7: Convergence

- [X] T033 CRITICAL — Substituir os patches de `PoetryManager._get_poetry_cmd` em `tests/e2e/test_cli_commands.py` por limites públicos ou injetáveis, preservando a validação do comportamento observável sem acessar métodos privados, per Constitution III (contradicts)
- [X] T034 Rejeitar um `--profile` explicitamente vazio sem fallback para o default e adicionar testes AAA públicos que comprovem ausência de IO em `src/api_bootstrapper_cli/core/project_profiles.py`, `tests/unit/core/test_init_project_use_case.py` e `tests/unit/commands/test_init.py`, per FR-012 (contradicts)
- [X] T035 Tornar as falhas previsíveis do `init` específicas e acionáveis, exibindo o identificador resolvido do profile default e orientações adequadas para profile desconhecido, conflito de path e mismatch de metadata em `src/api_bootstrapper_cli/commands/init.py` e `tests/unit/commands/test_init.py`, per FR-016 (contradicts)
- [X] T036 Definir o menor contrato público para preservar e propagar os artefatos concluídos quando o scaffold falhar após escritas parciais, cobrindo falha, ausência de metadata e retry idempotente em `src/api_bootstrapper_cli/core/init_project_use_case.py`, `src/api_bootstrapper_cli/core/project_profiles.py`, `tests/unit/core/test_init_project_use_case.py` e `tests/integration/test_project_profile_generation.py`, per FR-017 (partial)
- [X] T037 Completar a aceitação da matriz de compatibilidade do profile default implícito e explícito com `pyenv` e `uv`, install/no-install e path default/explícito, usando filesystem real e somente limites externos controlados onde necessário em `tests/integration/test_project_profile_generation.py` e `tests/e2e/test_cli_commands.py`, per SC-005 (partial)
