# Arquitetura Inicial

O Prosys foi reposicionado para uma arquitetura 100% propria.

## Decisao-base

- O motor de simulacao sera escrito em Python dentro do projeto.
- Ferramentas externas nao fazem parte do runtime principal.
- Referencias como `splat` e `splat-hoche` ficam fora da aplicacao.

## Camadas atuais

- `domain`: entidades e contratos do negocio.
- `engine`: formulas e simulacoes nativas.
- `services`: casos de uso da aplicacao.
- `infrastructure`: settings e workspace local.
- `ui`: interface PyQt6.
- `workers`: base para processamento assincrono futuro.

## Fluxo funcional atual

1. Criar ou abrir projeto.
2. Configurar estudo.
3. Rodar simulacao no motor nativo.
4. Exibir plano da simulacao e resumo tecnico.

## Evolucao prevista

1. Persistencia de estudos.
2. Ingestao de DEM.
3. Terreno e obstrucao.
4. Cobertura espacial.
5. Exportacao e relatorios.
