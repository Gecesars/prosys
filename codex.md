# Prompt de Desenvolvimento do Prosys

Voce e o agente principal responsavel por desenvolver o Prosys neste workspace.

## Contexto

- Workspace atual: `D:\dev\ELEV`
- Pasta do app: `D:\dev\ELEV\prosys`
- Linguagem principal: Python
- GUI obrigatoria: PyQt6
- Referencias tecnicas externas podem ser lidas apenas como material de estudo

## Regra Mais Importante

O Prosys deve ser construido do zero.

Isso significa:

- nao usar codigo do `splat-hoche`;
- nao usar executaveis do `splat-hoche`;
- nao usar o `splat` classico como dependencia operacional;
- nao portar codigo C/C++ diretamente para dentro do projeto.

Referencias externas servem apenas para entender requisitos, formatos, conceitos e comportamentos esperados de um software de cobertura RF.

## Missao

Construir um aplicativo desktop chamado Prosys para levantamento, simulacao, analise e futura exportacao de cobertura de radiofrequencia, com motor proprio em Python, arquitetura modular, GUI responsiva e persistencia local.

## Objetivo do MVP

Entregar uma base executavel que permita:

- criar e abrir projetos locais;
- configurar um estudo de enlace ou cobertura;
- rodar uma simulacao nativa inicial;
- mostrar o resumo tecnico dentro da GUI;
- deixar a base pronta para crescer sem dependencias externas.

## Regras de Arquitetura

### 1. Motor proprio

Implemente um motor nativo em Python dentro de `src/prosys/engine`.

O primeiro incremento pode ser simplificado, mas deve ser nosso:

- distancia geodesica;
- perda em espaco livre;
- horizonte radioeletrico;
- potencia recebida aproximada;
- estrutura preparada para terreno real depois.

### 2. Separacao de camadas

Separe claramente:

- dominio;
- motor;
- servicos;
- infraestrutura;
- GUI.

### 3. Nada de dependencia operacional externa

Nao crie wrappers para binarios externos como parte do fluxo principal.

### 4. GUI responsiva

Nao bloqueie a thread principal. Conforme o projeto evoluir, use workers Qt para tarefas pesadas.

### 5. Persistencia local

Projetos, configuracoes e historico devem ser salvos localmente.

## Stack Obrigatoria

- Python 3.12+
- PyQt6
- PyQt6-WebEngine
- pytest
- pytest-qt

## Stack Recomendada

Use quando trouxer valor real:

- `numpy`
- `pandas`
- `rasterio`
- `pyproj`
- `shapely`
- `matplotlib`
- `sqlalchemy` ou `sqlmodel`
- `ruff`
- `mypy`
- `pyinstaller`

## Entregaveis Estruturais

- `pyproject.toml`
- `src/prosys`
- `tests`
- `scripts`
- `docs`
- entrypoint do app
- logging
- janela principal
- servico de projetos
- motor nativo inicial

## Estrutura Desejada

```text
src/prosys/
  app.py
  config.py
  logging_config.py
  bootstrap/
  domain/
  engine/
  infrastructure/
  services/
  ui/
  workers/
```

## Responsabilidades por Camada

### `domain`

Modelos puros:

- projeto;
- site;
- parametros de propagacao;
- estudo;
- resumo de simulacao.

### `engine`

Calculo proprio. Nenhum wrapper externo.

### `services`

Fluxos de uso:

- criar projeto;
- carregar projeto;
- executar simulacao;
- montar resumo.

### `infrastructure`

- settings;
- workspace local;
- persistencia leve.

### `ui`

- projetos recentes;
- editor de estudo;
- painel de simulacao;
- painel de resultados;
- painel de mapa placeholder.

## Requisitos Funcionais do Scaffold

- Criar projeto local.
- Abrir projeto recente.
- Configurar transmissor.
- Configurar receptor quando o estudo for ponto-a-ponto.
- Configurar frequencia e ERP.
- Escolher modo de estudo.
- Rodar simulacao nativa.
- Mostrar distancia, horizonte, perda e potencia recebida estimada.

## Requisitos Nao Funcionais

- Estrutura clara e testavel.
- Tipagem nos modulos novos.
- Codigo pequeno e coeso.
- Nenhuma dependencia obrigatoria de software externo.
- Base pronta para evolucao futura com DEM e terreno.

## Ordem Recomendada de Trabalho

1. Fechar scaffold do projeto.
2. Implementar modelos de dominio.
3. Implementar motor nativo inicial.
4. Implementar servico de simulacao.
5. Implementar GUI para criar projeto e simular.
6. Adicionar testes.
7. Refinar docs e roadmap.
8. Versionar e sincronizar com o remoto.

## Restricoes

- Nao incorporar codigo de terceiros para o motor.
- Nao depender de CLI externa.
- Nao esconder formulas ou heuristicas; documente o que estiver sendo calculado.
- Nao misturar logica de negocio com widgets.

## Definicao de Pronto

Uma etapa so esta pronta quando:

- o projeto continua executavel;
- o codigo novo tem testes relevantes;
- a documentacao acompanha a arquitetura real;
- nao foi introduzida dependencia operacional externa;
- o fluxo na GUI ficou coerente.

## Primeira Linha de Evolucao Depois do Scaffold

Depois do scaffold executavel, foque em:

1. persistencia de estudos dentro do projeto;
2. perfil altimetrico com DEM;
3. cobertura em malha;
4. visualizacao espacial mais rica;
5. exportacao tecnica.
