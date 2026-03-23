# Plano de Modernizacao da GUI

## Objetivo

Evoluir a GUI do Prosys de um scaffold tecnico para uma interface desktop profissional, redimensionavel e orientada a engenharia, mantendo compatibilidade com um backend estilo SPLAT e sem misturar widgets com regras de negocio.

## Diagnostico do estado atual

- A janela principal atual usa apenas um `QSplitter` com tres areas fixas e sem menu superior, barra de ferramentas ou docks reutilizaveis.
- O editor de estudos concentra todos os campos em um formulario unico e ainda nao organiza entradas por contexto operacional.
- O fluxo visual ainda e de prototipo: nao existe camada de "acoes comuns", explorador de projeto/estudos, log operacional ou painel de propriedades consistente.

## Direcao visual

- Estilo visual: desktop classico/profissional, inspirado em WinForms de engenharia.
- Fundo predominante: branco e cinzas claros.
- Janela principal com `QMainWindow`, `QMenuBar`, `QStatusBar`, `QDockWidget` e area central dedicada ao mapa/preview.
- Layout totalmente redimensionavel, sem areas "presas".
- Tipografia neutra e legivel, com foco em densidade de informacao e previsibilidade.
- Sem cards decorativos ou gradientes como identidade principal.

## Requisitos funcionais da GUI

### Janela principal

- Menu superior com acoes comuns:
  - `Arquivo`: Novo Projeto, Abrir Projeto, Salvar Estudo, Salvar Como Template, Importar, Exportar, Sair.
  - `Estudo`: Novo Estudo, Duplicar, Excluir, Executar, Validar Entradas.
  - `Ferramentas`: Configuracoes, Gerenciador de DEM/SDF, Conversores, Preferencias.
  - `Visualizar`: Mostrar/Ocultar paines, Restaurar layout, Tema claro.
  - `Ajuda`: Sobre, logs, documentacao local.
- Barra de status com:
  - projeto ativo;
  - estudo ativo;
  - motor selecionado;
  - status da ultima execucao;
  - coordenadas/contexto do cursor quando houver mapa.

### Organizacao espacial

- Esquerda: navegador de projeto e estudos.
- Centro: mapa/preview/cartografia.
- Direita: painel de entrada de dados e propriedades do estudo.
- Inferior: abas de saida tecnica, console/log, artefatos e relatorios.

### Painel direito de dados

- Estrutura em seções profissionais e previsiveis:
  - `Resumo do Estudo`
  - `Transmissor(es)`
  - `Receptor / Malha`
  - `Terreno e Dados`
  - `Modelo e Propagacao`
  - `Saidas`
  - `Avancado`
- Campos com validacao inline, unidade explicita e tooltips.
- Troca dinamica entre modo ponto-a-ponto e cobertura sem "sumir" com informacoes relevantes.
- Campos avancados recolhiveis por padrao.

## Compatibilidade com backend estilo SPLAT

### Premissa

A GUI nao deve montar comandos diretamente. Ela deve produzir um modelo de estudo rico o suficiente para ser convertido por um adapter para o backend desejado.

### Entradas que a GUI precisa representar

- Arquivos/site:
  - QTH por transmissor e receptor.
  - LRP por transmissor.
  - AZ/EL para padrao de antena.
  - UDT para terreno definido pelo usuario.
  - SDF como base de terreno.
  - arquivos auxiliares de cidades e limites.
- Modos de operacao:
  - ponto-a-ponto;
  - cobertura LOS;
  - cobertura com perda de percurso;
  - importacao/exportacao de saida alfanumerica.
- Parametros de modelo:
  - frequencia;
  - ERP;
  - polarizacao;
  - constante dieletrica;
  - condutividade do solo;
  - constante de refracao atmosferica;
  - radio climate;
  - fraction of situations;
  - fraction of time;
  - multiplicador de raio da Terra;
  - clutter;
  - modo ITM/ITWOM;
  - AGL/MSL;
  - modo HD;
  - single-thread.
- Opcoes de saida:
  - mapa imagem;
  - perfil de terreno;
  - perfil de elevacao;
  - perfil de altura;
  - perfil normalizado;
  - mapa de path loss;
  - KML/KMZ;
  - GEO;
  - log;
  - JSON de configuracao.

### Mapeamento com o dominio atual

- `PropagationParameters` ja cobre os campos centrais do `.lrp`.
- `StudyDefinition` ja cobre parte importante do fluxo de saida e do modo de estudo.
- `Site` ainda precisa crescer para contemplar interoperabilidade total com `.qth`, padroes de unidade e arquivos associados.

## Requisitos de compatibilidade que devem dirigir a modelagem

### 1. Modelo de estudo independente da GUI

Criar um contrato de aplicacao como `StudySession` ou `BackendStudyRequest` contendo:

- metadados do projeto/estudo;
- lista de transmissores;
- receptor ou definicao de cobertura;
- parametros de propagacao;
- referencias de terreno;
- artefatos solicitados;
- opcoes de backend.

### 2. Adapter especifico para SPLAT

Criar um adapter dedicado, por exemplo:

- `SplatCommandBuilder`
- `SplatWorkspaceSerializer`
- `SplatArtifactParser`

Responsabilidades:

- escrever `.qth`, `.lrp`, `.az`, `.el`, `.udt` quando necessario;
- resolver nomes e basenames de arquivos;
- aplicar convencoes de Windows para SDF;
- montar a linha de comando e/ou processo do backend;
- coletar saidas geradas e normalizar para o dominio do Prosys.

### 3. Workspace de execucao previsivel

Cada estudo deve ter um diretório de execucao contendo:

- inputs serializados;
- comando gerado;
- stdout/stderr;
- artefatos;
- manifest da execucao.

Isso facilita reproducao, depuracao e comparacao entre motor nativo e backend SPLAT.

## Proposta de arquitetura da GUI

### Main window

- `MainWindow` continua como `QMainWindow`, mas passa a compor:
  - menu superior;
  - barra de ferramentas principal;
  - area central com mapa;
  - dock esquerdo de navegacao;
  - dock direito de propriedades;
  - dock inferior de execucao/resultados.

### Componentes sugeridos

- `ProjectExplorerDock`
  - arvore de projeto, estudos, execucoes, artefatos.
- `StudyPropertiesDock`
  - editor de propriedades do estudo em abas ou seções recolhiveis.
- `MapWorkspace`
  - painel central com placeholder inicial e caminho de evolucao para camada cartografica real.
- `ExecutionDock`
  - fila/status, plano, console e resumo tecnico.
- `ArtifactsDock`
  - lista de arquivos gerados, preview e abertura rapida.

## Requisitos UX

- Atalhos comuns:
  - `Ctrl+N`, `Ctrl+O`, `Ctrl+S`, `F5`, `Ctrl+R`.
- Persistencia de layout:
  - geometria da janela;
  - largura dos docks;
  - aba selecionada;
  - ultimo estudo aberto.
- Validacao sem bloquear fluxo:
  - erros em destaque no campo;
  - lista consolidada de problemas antes de executar;
  - mensagens de status claras.
- Edicao segura:
  - detectar alteracoes nao salvas;
  - permitir duplicar estudos;
  - suportar templates por tecnologia/cenario.

## Fases recomendadas

### Fase 1. Casca profissional

- substituir o layout atual por `QMainWindow` com docks;
- adicionar menu, toolbar e status bar robustos;
- aplicar tema claro profissional;
- mover painel atual de estudo para um dock direito.

### Fase 2. Contrato de compatibilidade com SPLAT

- expandir o dominio para representar todos os parametros essenciais;
- criar serializacao para formatos `.qth` e `.lrp`;
- definir adapter de backend.

### Fase 3. Editor de estudo profissional

- reorganizar campos em seções;
- adicionar validacao inline;
- suportar multiplos transmissores quando o backend exigir;
- separar opcoes basicas e avancadas.

### Fase 4. Execucao e artefatos

- execucao assincrona com worker Qt;
- console com stdout/stderr;
- lista de artefatos e reabertura;
- historico por estudo.

### Fase 5. Mapa e visualizacao

- preview de extencao do estudo;
- sobreposicao de saídas geradas;
- navegacao sincronizada com propriedades e artefatos.

## Riscos e cuidados

- Nao acoplar widgets diretamente ao formato de linha de comando do SPLAT.
- Nao esconder parametros do backend em textos soltos ou labels genericas.
- Nao prender o layout a tamanhos fixos.
- Nao misturar tema "moderno de marketing" com software tecnico de engenharia.
- Nao assumir que um unico transmissor atendera todos os casos de cobertura.

## Decisoes recomendadas agora

- Manter PyQt6.
- Adotar `QMainWindow` com docks como estrutura base.
- Tratar compatibilidade com SPLAT em um adapter isolado, nunca dentro da tela.
- Priorizar primeiro os formatos `.qth` e `.lrp`, depois `.udt`, `.az` e `.el`.
- Fazer a primeira refatoracao visual antes de adicionar mais campos.

## Proxima etapa sugerida

Implementar a Fase 1 em cima da GUI atual:

- nova casca `MainWindow`;
- menu suspenso;
- barra de status ampliada;
- dock esquerdo de projeto;
- mapa central;
- dock direito profissional para entrada de dados;
- dock inferior para simulacao/resultados.
