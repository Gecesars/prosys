# Prosys

Aplicacao desktop para levantamento, simulacao e analise de cobertura de radiofrequencia, desenvolvida do zero em Python com PyQt6.

## Visao

O Prosys sera um ambiente de engenharia para estudos de cobertura RF com arquitetura propria. O objetivo e construir um produto tecnico utilizavel, com GUI, persistencia local, motor de simulacao nativo, camadas de dados, comparacao de cenarios e exportacao de resultados.

O repositorio `splat-hoche` continua util apenas como referencia tecnica para requisitos, fluxos de engenharia e validacao conceitual. O Prosys nao deve reutilizar codigo, binarios ou qualquer dependencia operacional daquele projeto.

## Principio Central

- O Prosys nasce com motor proprio.
- Nenhum executavel externo e necessario para o fluxo principal.
- Nenhum codigo do `splat-hoche` sera incorporado.
- Referencias externas servem apenas para estudo e comparacao tecnica.

## Objetivos do Produto

- Centralizar em uma GUI os fluxos de estudo ponto-a-ponto e cobertura regional.
- Manter projetos, cenarios, entradas, resultados e historico localmente.
- Desenvolver uma base tecnica propria para modelos de propagacao.
- Permitir evolucao gradual do motor: espaco livre, linha de visada, terreno, clutter, batch e exportacao.
- Entregar uma arquitetura clara e testavel desde o inicio.

## Escopo do Scaffold Atual

- Projeto Python com `pyproject.toml`, `src/`, `tests/`, `scripts/` e `docs/`.
- App PyQt6 com janela principal.
- Criacao e abertura de projetos locais.
- Persistencia minima de configuracoes.
- Motor nativo inicial em Python com:
  - distancia geodesica;
  - perda em espaco livre;
  - horizonte radioeletrico;
  - resumo tecnico de enlace e borda de cobertura.
- Painel de estudo, painel de simulacao e painel de resultados.

## Fora do Escopo Imediato

- Integracao com executaveis externos.
- Reaproveitamento de codigo C/C++ de terceiros.
- Calculo completo com terreno real no primeiro incremento.
- SaaS, multiusuario remoto ou sincronizacao em nuvem.

## Stack

- Python 3.12+
- PyQt6
- PyQt6-WebEngine
- SQLite ou persistencia equivalente nas proximas fases
- pytest
- pytest-qt

## Arquitetura Atual

```text
prosys/
  README.md
  codex.md
  pyproject.toml
  docs/
  scripts/
  src/
    prosys/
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
  tests/
```

## Camadas

### `domain`

Modelos tipados para projeto, site, propagacao, estudo e resumo de simulacao.

### `engine`

Motor proprio do Prosys. No scaffold atual ele executa calculos iniciais de:

- distancia geodesica;
- perda em espaco livre;
- horizonte radioeletrico;
- potencia recebida aproximada.

### `services`

Casos de uso de aplicacao:

- criacao e carga de projetos;
- execucao de simulacao nativa;
- geracao de planos e resumos.

### `infrastructure`

Persistencia leve de configuracoes e organizacao de workspace por projeto.

### `ui`

GUI em PyQt6 para:

- projetos recentes;
- configuracao de estudo;
- execucao de simulacao;
- visualizacao de resultados.

## Roadmap Tecnico

### Fase 1. Scaffold executavel

- projeto inicial;
- GUI basica;
- motor nativo simples;
- testes fundamentais.

### Fase 2. Persistencia de estudos

- salvar estudos no projeto;
- historico de simulacoes;
- configuracoes por projeto.

### Fase 3. Terreno real

- ingestao de DEM/GeoTIFF;
- perfis altimetricos;
- primeira heuristica de obstrucao e LOS com terreno.

### Fase 4. Cobertura espacial

- malha regular de pontos;
- raster interno;
- renderizacao visual no painel de mapa;
- exportacao de artefatos.

### Fase 5. Motor avancado

- modelos mais sofisticados de propagacao;
- calibracao;
- batch;
- comparacao entre cenarios.

## Estado Atual do Motor

O motor nativo ainda e inicial, mas ja e proprio. Ele nao depende de bibliotecas externas de propagacao nem de executaveis de terceiros. Isso e intencional: o scaffold privilegia independencia arquitetural e um caminho limpo para evolucao.

## Criterios de Aceitacao do Scaffold

- O app inicia com PyQt6.
- O usuario consegue criar um projeto local.
- O usuario consegue configurar um estudo simples.
- O app roda a simulacao nativa basica.
- O app mostra um resumo tecnico do resultado.
- O repositorio fica pronto para continuar evoluindo sem dependencia externa.

## Relacao com o Workspace Atual

O workspace ainda contem `splat` e `splat-hoche`, mas o Prosys nao depende deles para compilar, iniciar ou simular. Esses repositorios ficam apenas como material de referencia tecnica fora da aplicacao.

## Proximo Passo Recomendado

Continuar a implementacao do Prosys sobre o motor nativo, adicionando persistencia de estudos, ingestao de terreno e primeira visualizacao de cobertura espacial real.
