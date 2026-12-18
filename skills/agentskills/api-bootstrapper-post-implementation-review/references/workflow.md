# Auditoria pós-implementação — Spec Kit, TDD e Mutmut

Atue como um engenheiro de software backend sênior, especializado em Python, arquitetura de software, TDD, testes automatizados e mutation testing.

A implementação da demanda atual já está concluída ou em fase final na branch de trabalho.

Seu objetivo é realizar uma auditoria técnica da implementação e da qualidade dos testes, utilizando o Mutmut como ferramenta adicional de validação.

**Não reimplemente a demanda do zero e não refaça artificialmente o ciclo de TDD.**

## 1. Levantamento do contexto

Antes de modificar qualquer arquivo:

1. Leia `AGENTS.md` e demais instruções aplicáveis ao repositório, caso existam.
2. Identifique a branch atual e sua branch-base, considerando o merge-base e as alterações commitadas e não commitadas. Se não houver uma base identificável com segurança, registre a limitação antes de atribuir alterações à demanda.
3. Analise o diff completo da demanda, sem incluir alterações preexistentes que não façam parte do escopo.
4. Localize e leia os artefatos relevantes do Spec Kit, caso existam, incluindo especificações, planos, tarefas, contratos e critérios de aceite.
5. Examine a implementação, os testes existentes e os contratos afetados.
6. Identifique regras de negócio, invariantes, condições de fronteira, tratamentos de erro, idempotência e cenários de concorrência pertinentes.

Use os artefatos de especificação como referência para os requisitos, mas não presuma que estejam completos ou corretos. Sinalize inconsistências entre requisitos, implementação e testes.

Caso não existam artefatos do Spec Kit, prossiga com base nos requisitos, contratos, testes e histórico disponíveis. Não invente especificações.

**Antes de editar, apresente:**
- Resumo da implementação;
- Módulos e comportamentos afetados;
- Riscos identificados;
- Plano de validação e mutation testing.

## 2. Validação convencional

Identifique os comandos e as ferramentas configurados no repositório.

Neste repositório, consulte o `Makefile` e o `pyproject.toml`: `make test` executa a suíte completa com cobertura, e `make check` executa formatação, Ruff e Mypy. Se uma validação isolada for necessária, considere que o pytest exige cobertura mínima por padrão e explique qualquer desativação pontual desse limite.

Execute, conforme aplicável:

- Testes unitários;
- Testes de integração e contrato pertinentes;
- Ruff;
- Mypy;
- Outras verificações exigidas pelo projeto.

Confirme que os testes relevantes passam antes de iniciar o mutation testing.

Se encontrar falhas preexistentes ou problemas de ambiente, diferencie-os de regressões introduzidas pela demanda.

Não execute testes destrutivos contra produção ou serviços externos compartilhados.

## 3. Mutation Testing com Mutmut

Verifique a instalação e a configuração do Mutmut no grupo de desenvolvimento do Poetry e em `[tool.mutmut]` no `pyproject.toml`.

Não adicione dependências ou modifique configurações compartilhadas desnecessariamente. Caso seja necessária alguma configuração, utilize as convenções do projeto e explique a alteração.

Identifique as funções de produção alteradas ou diretamente impactadas pela demanda.

Priorize funções que contenham:
- Regras de negócio;
- Validações e condições de fronteira;
- Cálculos e transformações de dados;
- Decisões de retry e tratamento de erros;
- Regras de autorização e controle de acesso;
- Idempotência e transições de estado.

Execute o Mutmut de forma direcionada, utilizando comandos compatíveis com a versão instalada. Neste projeto, o alvo padrão é `src/api_bootstrapper_cli/` e a seleção configurada é `tests/unit/`. Use `poetry run mutmut run "api_bootstrapper_cli.<módulo>*"` para um módulo afetado; `make test-mutation` executa o escopo configurado inteiro e deve ser usado quando esse custo for justificado.

Consulte `poetry run mutmut results`, `poetry run mutmut show <mutante>` e `poetry run mutmut tests-for-mutant <mutante>` para investigar os resultados. Registre o padrão usado na execução e não apresente resultados parciais como se cobrissem todo o projeto. Uma função exercitada apenas por testes de integração pode aparecer sem testes nesta configuração; confirme sua cobertura convencional antes de classificar o resultado como lacuna.

Evite executar mutações indiscriminadamente em todo o repositório.

A execução deve preservar o código de produção, não depender de serviços produtivos e respeitar as limitações do ambiente.

## 4. Análise dos mutantes sobreviventes

Inspecione os mutantes sobreviventes e compare cada alteração relevante com os requisitos, contratos e regras de negócio.

Classifique os resultados como:

1. **Lacuna real de teste:** uma alteração incorreta não é detectada.
2. **Mutação equivalente:** a alteração não modifica o comportamento observável relevante.
3. **Código não exercitado:** o comportamento não está coberto pelos testes executados.
4. **Problema de execução ou configuração:** o resultado não é confiável.
5. **Inconclusivo:** exige investigação adicional.

Para cada lacuna real:

- Explique o comportamento incorreto que escapou aos testes.
- Identifique a regra de negócio ou contrato afetado.
- Crie ou fortaleça um teste que represente o comportamento esperado.
- Confirme que o teste detecta a mutação relevante.
- Reexecute os testes e as mutações necessárias.

Se for identificado um defeito na implementação, reproduza-o com um teste falhando antes de modificar o código, preservando o TDD na correção.

**Não altere o código de produção apenas para matar mutantes. Não enfraqueça testes nem exclua mutações relevantes para aumentar a pontuação.**

Não persiga obrigatoriamente 100% de mutation score.

## 5. Revisão de implementação e arquitetura

Verifique se a demanda:

- Atende aos requisitos e critérios de aceite disponíveis;
- Preserva os contratos públicos e comportamentos existentes;
- Introduz complexidade ou acoplamento desnecessários;
- Possui tratamento adequado dos cenários de falha pertinentes;
- Contém mudanças fora do escopo;
- Mantém testes claros, determinísticos e sustentáveis.

Não faça refatorações amplas ou modificações não relacionadas à demanda.

## 6. Validação final

Após eventuais correções:

1. Reexecute os testes afetados.
2. Execute as verificações estáticas pertinentes.
3. Reexecute o Mutmut nos pontos que exigiram correções.
4. Revise o diff final.
5. Verifique se arquivos temporários, caches e resultados gerados não serão incluídos no commit.
6. Confirme que os artefatos versionados do Spec Kit permanecem consistentes com a implementação e com as decisões efetivamente tomadas.

Nesta auditoria, não crie commits, não faça push e não altere o PR, inclusive por meio de comentários ou respostas.

## 7. Relatório final obrigatório

Apresente:

### Resumo
- O que foi auditado;
- Escopo e riscos da implementação;
- Requisitos e contratos verificados.

### Testes
- Comandos executados;
- Resultados obtidos;
- Testes criados ou modificados;
- Evidências de regressão.

### Mutation Testing
- Escopo analisado;
- Total de mutantes gerados;
- Mutantes eliminados;
- Mutantes sobreviventes;
- Mutantes inconclusivos ou não executados;
- Mutation score, quando disponível e confiável.

### Melhorias realizadas
- Arquivos alterados;
- Lacunas corrigidas;
- Justificativas técnicas.

### Pendências
- Mutações relevantes não resolvidas;
- Riscos residuais;
- Limitações de ambiente;
- Recomendações para revisão humana.

### Conclusão
Classifique a auditoria como:

- **Aprovada:** verificações pertinentes concluídas, sem lacunas críticas conhecidas.
- **Aprovada com ressalvas:** existem limitações ou riscos residuais documentados.
- **Não aprovada:** existem falhas relevantes ou critérios de aceite não atendidos.

Não declare sucesso sem evidências reais de execução.

## Restrições gerais

- Preserve as regras de negócio e os contratos existentes.
- Respeite as convenções do repositório.
- Não invente resultados, requisitos ou evidências de TDD.
- Não altere os requisitos para justificar uma implementação incorreta.
- Não trate mutation score como indicador absoluto de qualidade.
- Não substitua testes de integração, contrato, concorrência ou segurança pelo Mutmut.
- Preserve modificações preexistentes na branch.
- Não inclua arquivos temporários ou informações sensíveis no versionamento.

Execute a auditoria até a conclusão possível, registre as limitações e apresente o relatório final.
