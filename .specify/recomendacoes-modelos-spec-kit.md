# Fluxo compartilhado do Spec Kit no `api-bootstrapper-cli` --- modelos e sessões

Este guia complementa o fluxo compartilhado do Spec Kit com uma estratégia
explícita de troca de modelos e sessões para equilibrar qualidade,
independência de revisão e consumo de recursos.

Ele segue a política definida em `SPEC_KIT_WORKFLOW.md`: a infraestrutura em
`.specify/` e os artefatos em `specs/` são versionados, enquanto
`.specify/feature.json` permanece local a cada checkout ou worktree.

## Estratégia de modelos e sessões

### Sessão A --- especificação, planejamento e consistência

Usar **Sol 5.6 High** na mesma sessão para:

-   `$speckit-specify`
-   `$speckit-clarify`
-   `$speckit-plan`
-   `$speckit-tasks`
-   `$speckit-analyze`
-   remediação dos findings selecionados
-   novas execuções de `$speckit-analyze`
-   checkpoint final de `tasks.md`

Não trocar para um modelo mais econômico enquanto existirem decisões
relevantes em aberto.

### Sol 5.6 Ultra --- uso excepcional

Usar **Sol 5.6 Ultra** como escalonamento, não como padrão, quando
houver:

-   contratos entre múltiplos serviços com semântica complexa;
-   compatibilidade crítica entre deploys independentes;
-   idempotência financeira/billing;
-   concorrência ou consistência distribuída complexa;
-   fan-out, retry e DLQ com semântica não trivial;
-   mudança de alto impacto operacional;
-   finding arquitetural inconclusivo com Sol 5.6 High.

Depois da investigação, registrar a conclusão nos artefatos e retornar
ao fluxo normal.

### Sessão B --- implementação

Após aprovar os artefatos:

1.  Encerrar a Sessão A.
2.  Abrir uma nova sessão.
3.  Selecionar **Terra High**.
4.  Reconstruir o contexto usando os artefatos como fonte de verdade.
5.  Executar `$speckit-implement`.

Antes de implementar, pedir:

``` text
Revise constitution.md, spec.md, plan.md, tasks.md e os demais artefatos relevantes
da feature ativa.

Confirme:
- objetivo da feature;
- ordem das tarefas;
- dependências;
- contratos afetados;
- arquivos provavelmente envolvidos;
- estratégia de testes;
- restrições arquiteturais;
- responsabilidades externas.

Use os artefatos como fonte de verdade.
Se alguma decisão necessária não estiver registrada, não a invente: informe a lacuna.
Não implemente ainda.
```

Depois:

``` text
$speckit-implement

Execute uma tarefa por vez seguindo Red-Green-Refactor.

Para cada mudança de comportamento:
1. Identifique o comportamento esperado e o contrato afetado.
2. Escreva o menor teste AAA correspondente.
3. Execute o teste e apresente a evidência RED.
4. Aguarde minha confirmação antes de alterar código de produção.
5. Faça a menor implementação necessária para chegar ao GREEN.
6. Refatore somente se necessário, preservando comportamento.
7. Execute testes focados e integrações reais quando aplicável.
8. Avise quando devemos commitar e forneça uma frase de commit.

Não realize refatorações fora do escopo.
Não implemente tarefas pertencentes a outros times.
```

**Regra:** não trocar de modelo no meio de uma task que já iniciou RED →
GREEN.

Se Terra High encontrar ambiguidade de requisito, conflito com
`plan.md`, incompatibilidade de contrato, problema de idempotência,
segurança, concorrência ou comportamento distribuído não especificado,
interromper antes de improvisar e escalar a análise para Sol 5.6 High em
uma sessão separada.

### Sessão C --- convergência independente

Após concluir `$speckit-implement`:

1.  Encerrar a Sessão B.
2.  Abrir uma nova sessão.
3.  Selecionar **Sol 5.6 High**.
4.  Confirmar a feature ativa.
5.  Executar `$speckit-converge`.

A nova sessão deve funcionar como revisão independente da implementação.

Se houver gaps obrigatórios:

-   **gap simples de implementação** → nova sessão com Terra High;
-   **gap arquitetural, contrato, segurança ou comportamento** → nova
    sessão com Sol 5.6 High;
-   **problema excepcionalmente complexo/alto risco** → considerar Sol
    5.6 Ultra.

Depois das correções, executar novamente `$speckit-converge` com Sol 5.6
High, preferencialmente em sessão limpa.

## Checkpoint antes da troca para implementação

No checkpoint final de `tasks.md`, além da revisão existente, confirmar:

-   nenhuma decisão necessária existe somente no histórico da conversa;
-   `spec.md`, `plan.md` e `tasks.md` orientam um novo agente sem
    depender da Sessão A;
-   contratos e decisões relevantes estão materializados;
-   a feature ativa está correta;
-   não existem blockers conhecidos.

Então encerrar Sol 5.6 High e abrir Terra High em nova sessão.

## Ciclo de reconvergência

``` text
converge (Sol 5.6 High)
    ↓
gap obrigatório?
├── não → finalizar
└── sim
    ├── implementação simples
    │       ↓
    │   Terra High
    │   $speckit-implement
    │
    └── arquitetura/contrato
            ↓
        Sol 5.6 High
            ↓
        corrigir/reavaliar artefatos
            ↓
        Sol 5.6 High — sessão limpa
        $speckit-converge
```

## Matriz rápida de escolha de modelo

  -----------------------------------------------------------------------
  Situação                            Modelo recomendado
  ----------------------------------- -----------------------------------
  Specify e clarify                   Sol 5.6 High

  Planejamento e arquitetura normal   Sol 5.6 High

  Tasks e análise de consistência     Sol 5.6 High

  Remediação dos artefatos            Sol 5.6 High

  Checkpoint pré-implementação        Sol 5.6 High

  Implementação bem especificada      Terra High

  Task mecânica e isolada             Modelo mais econômico, se
                                      apropriado

  Bug complexo durante implementação  Sol 5.6 High

  Contrato/arquitetura ambígua        Sol 5.6 High

  Convergência/revisão independente   Sol 5.6 High

  Billing/idempotência crítica        Sol 5.6 Ultra, excepcionalmente
  inconclusiva                        

  Consistência                        Sol 5.6 Ultra, excepcionalmente
  distribuída/concorrência muito      
  complexa                            

  Compatibilidade crítica entre       Sol 5.6 Ultra, excepcionalmente
  deploys inconclusiva                
  -----------------------------------------------------------------------

## Referência rápida

``` text
NOVA TASK
   ↓
┌──────────────────────────────────────────┐
│ SESSÃO A — SOL 5.6 HIGH                 │
│ $speckit-specify                         │
│ $speckit-clarify                         │
│ $speckit-plan                            │
│ $speckit-tasks                           │
│ $speckit-analyze                         │
│ corrigir + analisar novamente            │
│ checkpoint final                         │
└────────────────────┬─────────────────────┘
                     ↓
              ENCERRAR SESSÃO
                     ↓
┌──────────────────────────────────────────┐
│ SESSÃO B — TERRA HIGH                   │
│ reconstruir contexto pelos artefatos     │
│ $speckit-implement                       │
│ RED → GREEN → REFACTOR                   │
│ testes                                   │
└────────────────────┬─────────────────────┘
                     ↓
              ENCERRAR SESSÃO
                     ↓
┌──────────────────────────────────────────┐
│ SESSÃO C — SOL 5.6 HIGH                 │
│ $speckit-converge                        │
└────────────────────┬─────────────────────┘
                     ↓
                   gaps?
                ┌────┴────┐
               não        sim
                ↓          ├─ simples → Terra High
             FINAL         └─ arquitetura → Sol 5.6 High
                                      ↓
                               corrigir/reavaliar
                                      ↓
                               sessão limpa
                               $speckit-converge
```

## Regra de memorização

``` text
Sol 5.6 High pensa
        ↓
Terra High implementa
        ↓
Sol 5.6 High audita
```

**Sol 5.6 Ultra** é escalonamento excepcional para problemas de alta
complexidade ou risco, não uma etapa obrigatória.
