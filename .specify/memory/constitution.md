<!--
Sync Impact Report
- Version change: unratified template -> 1.0.0
- Modified principles:
  - Placeholder principle 1 -> I. Interfaces Finas, Aplicacao Coesa
  - Placeholder principle 2 -> II. Contratos Estaveis e Explicitos
  - Placeholder principle 3 -> III. Test-First e Comportamento Observavel
  - Placeholder principle 4 -> IV. IO e Ferramentas Externas Isolados
  - Placeholder principle 5 -> V. Simplicidade e Evolucao Incremental
- Added sections:
  - Restricoes de Engenharia
  - Fluxo de Entrega e Quality Gates
- Removed sections: none
- Deferred compliance items:
  - Refactor the init command to remove direct filesystem orchestration and command-to-command calls
  - Replace legacy tests that exercise private members with observable public contracts
  - Align the CI Python matrix with the versions declared in pyproject.toml
-->
# Constituição do API Bootstrapper CLI

## Core Principles

### I. Interfaces Finas, Aplicação Coesa

Comandos CLI e adaptadores HTTP DEVEM limitar-se a validar entradas, construir uma
requisição, invocar um caso de uso e apresentar a resposta. Regras de negócio e
orquestrações reutilizáveis DEVEM permanecer em services ou use cases. Managers
DEVEM encapsular uma única ferramenta externa ou responsabilidade coesa. O core
NÃO DEVE depender de `commands/` ou `api/`.

### II. Contratos Estáveis e Explícitos

Toda capacidade relevante DEVE definir entradas, resultados, erros previsíveis e
efeitos observáveis antes da implementação. Comandos, opções e respostas públicas
NÃO DEVEM ser renomeados ou removidos sem estratégia explícita de compatibilidade
e migração. Profiles e demais configurações extensíveis DEVEM possuir versão,
defaults, validação e comportamento definido para valores desconhecidos.

### III. Test-First e Comportamento Observável

Toda mudança de comportamento DEVE começar pelo menor teste AAA que expresse o
contrato público afetado. A evidência RED DEVE ser confirmada antes da alteração de
produção; a implementação seguinte DEVE ser a menor necessária para chegar ao
GREEN. A refatoração só pode ocorrer com os testes verdes. Testes DEVEM validar
resultados e efeitos observáveis, sem acessar funções, métodos ou classes privadas.
Mudanças exclusivamente documentais não exigem RED, mas DEVEM validar estrutura,
comandos, links e consistência aplicáveis.

### IV. IO e Ferramentas Externas Isolados

Shell, filesystem e integrações externas DEVEM passar por limites dedicados e
injetáveis. Chamadas a subprocessos e escrita de arquivos NÃO DEVEM ser espalhadas
por comandos ou regras de negócio. Falhas previsíveis DEVEM produzir mensagens
acionáveis e preservar a causa técnica sem expor dados sensíveis. Testes unitários
DEVEM substituir apenas esses limites; integrações reais DEVEM cobrir os fluxos em
que mocks não demonstram o contrato operacional.

### V. Simplicidade e Evolução Incremental

Cada mudança DEVE resolver o menor problema útil mantendo o projeto executável.
Novos managers, services e protocols só podem ser criados quando aumentarem
coesão, permitirem múltiplas implementações reais ou isolarem uma dependência
externa concreta. Plugins, event-driven, concorrência e outras estruturas complexas
NÃO DEVEM ser introduzidos sem necessidade demonstrada e trade-offs registrados.
Compatibilidade e clareza têm precedência sobre abstrações especulativas.

## Restrições de Engenharia

- O pacote DEVE suportar somente as versões de Python declaradas no
  `pyproject.toml`; CI, documentação e classificadores DEVEM refletir a mesma
  política.
- Código, identificadores, comentários técnicos e mensagens de commit DEVEM estar
  em inglês; documentação e comunicação com o time podem permanecer em português.
- `pathlib.Path`, composição e injeção por parâmetros DEVEM ser preferidos nas
  bordas do sistema.
- Typer, Rich, pytest, Ruff e MyPy são as ferramentas padrão. Nova dependência DEVE
  apresentar ganho concreto que não seja atendido adequadamente pela biblioteca
  padrão ou pelas dependências existentes.
- APIs públicas e artefatos gerados DEVEM preservar retrocompatibilidade, salvo
  mudança aprovada com migração documentada.

## Fluxo de Entrega e Quality Gates

1. A tarefa DEVE registrar comportamento esperado, critérios de aceite, erros e
   limites antes de decisões técnicas.
2. O plano DEVE identificar contratos, arquivos afetados, riscos, responsabilidades
   externas e estratégia de validação.
3. A implementação DEVE avançar uma tarefa por vez em Red-Green-Refactor, sem
   refatorações fora do escopo.
4. Testes unitários DEVEM cobrir regras isoladas; testes de integração DEVEM cobrir
   filesystem, shell e cooperação entre componentes; testes end-to-end DEVEM ser
   reservados aos fluxos críticos do usuário.
5. Antes da conclusão, `make format`, `make test` e `make check` DEVEM passar. A
   validação de skills DEVE passar quando skills ou sua distribuição forem afetadas.
6. A entrega DEVE informar arquivos alterados, testes executados, limitações da
   evidência e necessidade de atualização de documentação.

## Governance

Esta constituição é a autoridade principal para decisões de arquitetura, testes e
entrega do projeto. `AGENTS.md` fornece orientação operacional detalhada, mas não
pode contradizer estes princípios. Planos e revisões DEVEM demonstrar conformidade;
qualquer exceção DEVE registrar motivo, risco, alternativa rejeitada e condição de
remoção.

Desvios preexistentes identificados no Sync Impact Report NÃO autorizam novas
violações. Eles DEVEM ser removidos incrementalmente em tarefas explícitas, sem
refatorações amplas ou incompatíveis fora do escopo aprovado.

Toda alteração constitucional exige aprovação explícita, atualização do Sync Impact
Report e incremento de versão semântica: MAJOR para remoção ou redefinição
incompatível de princípios, MINOR para novos princípios ou expansão material e PATCH
para esclarecimentos sem mudança normativa. A data de ratificação permanece fixa;
`Last Amended` DEVE refletir a data da última alteração aprovada.

**Version**: 1.0.0 | **Ratified**: 2026-12-13 | **Last Amended**: 2026-12-13
