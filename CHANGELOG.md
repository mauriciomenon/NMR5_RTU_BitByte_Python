# Changelog

Formato: secoes por versao, mais recente primeiro. Versao: `pyproject.toml` (fonte unica).

## 2.0.1 - 2026-12-25

Correcoes de calculo da calculadora de Pontos Analogicos, as mesmas nas cinco versoes (Java, Python, C++, Rust e Web).

### Corrigido
- INT16 saia 1 a menos em alguns valores (0-20 mA, maximo 0,94, ENG 0,94: 32766 em vez de 32767).
- O app recusava numero que ele mesmo escrevia com expoente (`8e-05`, `1e+06`, `-1.38778e-17`): os campos saem com 10
  algarismos, sem expoente, e a sobra de arredondamento vira 0.
- "Dentro da escala" aparecia com BIAS ou SCALE invalido na tela: o erro fica, sem tabela nem grafico, ate a escala valer.
- Editar o BIAS mudava o Valor de ENG maximo digitado (123456,7 virava 123457).
- Valor invalido (ENG `abc`) deixava o ponto anterior no grafico e na legenda.
- INT16 6553 em 4-20 mA (a contagem de ENG no minimo) dizia "Fora da escala".
- A copia da tabela trazia `1.23457e+06`: a tabela e o grafico nao usam mais expoente.
- A celula selecionada na tabela da calculadora apontava para outro ponto quando a linha `Atual` entrava ou saia.
- Cabos: Enter depois de ordenar abria outro grupo.
- Linux e FreeBSD: os rotulos `Valor de ENG minimo` e `maximo` saiam cortados com fontes mais largas.

### Alterado
- Valores aceitos de -1000000000 a 1000000000; fora disso, "Valor de ENG maximo fora de -1000000000 a 1000000000."

## 2.0.0 - 2026-12-25

Interface nova, a mesma do app Rust 1.0.0.

### Alterado
- Janela em cinco abas: Pontos Analogicos, Pontos Digitais, Localizacao das UTRs, Canais e Protocolos e Cabos
  (`Ctrl+1` a `Ctrl+5`). Menus Arquivo, Editar, Exibir, Configuracoes e Ajuda. Janela maximizada mantem o
  desenho: o conteudo para em 1240 px de largura e fica centralizado.
- Textos da tela com acentos.
- Pontos Analogicos: transdutor (0-20 mA, 4-20 mA) e faixa (Unipolar, Bipolar) por botoes; oito campos (Valor de
  ENG minimo e maximo, BIAS, SCALE, Valor de ENG, Corrente, INT16 e HEX16) e qualquer um recalcula os outros
  enquanto se digita, sem botao `Calcular` e sem janelas de erro. BIAS e SCALE lidos do banco devolvem a faixa.
  Estado em uma linha: "Dentro da escala" ou "Fora da escala (4-20 mA Unipolar)"; erros curtos ("Valor de ENG
  invalido.", "INT16 fora de -32768 a 32767.", "Minimo igual ao maximo.").
- Grafico pequeno ao lado dos campos, acompanhando o calculo, com a linha "BIAS: -25   SCALE: 100   (16383,
  37.4981)". `Grafico` (`Ctrl+G`) abre a janela grande, onde o ponto vermelho pode ser arrastado sobre a reta e
  atualiza campos, tabela e os dois graficos.
- Tabela da calculadora: colunas Ponto (0% a 100%), Valor de ENG, Corrente (mA), INT16, HEX16 e SCADA, com ate 4
  casas decimais; a linha "Atual" entra na ordem do INT16, em negrito.
- Pontos Digitais: uma linha por sentido (BITBYTE → PNTNO e PNTNO → BITBYTE) com campo, `Converter` e resultado.
  Sem mensagens informativas: so "Entrada invalida." ao lado do resultado. Tabela "Faixas definidas" com as
  equacoes de cada bloco e a referencia no fim da aba. Na tela o campo se chama BITBYTE.
- Tabelas: colunas de mesma largura, numeros e codigos centralizados, linhas mais marcadas e mais espaco nas
  celulas; as linhas ficam na ordem dos dados ate um clique no cabecalho.
- Localizacao das UTRs: SOM com tres digitos em cada numero (A001R001); "Casa de Força".
- Celula selecionada com a cor do tema tambem no Windows 11 (o estilo do sistema so desenhava um quadro).
- Tela pequena (1366x768, ou 1920x1080 a 150%): a janela abre dentro da area util e as abas Pontos Analogicos e
  Pontos Digitais rolam.
- Valor de ENG maximo com mais de 300 algarismos: a celula sem numero mostra "--" (mostrava "inf").
- Textos e pastas sem o nome nem a data da copia do banco: a pasta do extrato virou `docs/banco_scada/`.
- Canais e Protocolos virou aba (era uma janela do menu Tabelas). IP e Porta sairam das colunas: aparecem na dica
  da linha e em "Copiar IP e porta" do menu de contexto; UTR506 e UTR506-1 tem "*" explicado na nota.
- Cabos: quadradinho da cor ao lado do nome em Cor, P&B e Cor Anilha.
- Busca so na aba Localizacao das UTRs; as tabelas de canais e de cabos nao tem mais busca. `Ir` (ou Enter) marca
  as celulas encontradas so pela cor do texto, sem fundo e sem rolar; `Copiar` sem celula selecionada copia as
  marcadas. Digitar, clicar numa celula ou Limpar tira as marcas.
- Tabelas selecionam uma celula por clique, como no app Rust; `Selecionar tudo` pega a tabela inteira.
- Clique direito nos campos de texto: so `Copiar valor` (o trecho selecionado ou o texto todo), como no app Rust.
- Tema da primeira execucao: Rust (o claro do app Rust), o mesmo em todos os apps.
- Cinza: texto escuro na celula selecionada (branco nao se lia). Linha sob o cabecalho das tabelas na cor de linha
  do tema. Botoes sem o cinza escuro ao pressionar.
- Grupos de cabos: a dica muda com o estado ("Abrir os 9 condutores do grupo" / "Fechar o grupo").
- `Copiar` sem nada selecionado nao copia mais uma celula invisivel; `Limpar` tira a selecao de todas as tabelas.
- Linux: a coluna UTR de Canais e Protocolos cortava o "*" de UTR506-1 (a largura nao contava o "*").
- Janela do grafico independente, como no app Rust: minimiza, maximiza e pode ficar atras da principal; abre
  centralizada na principal, como o Guia; fundo e espacamentos do app Rust. Moldura e tracejados do grafico e
  borda dos quadradinhos de cor dos Cabos na cor de linha do tema.
- Links legiveis (Sobre, aviso do Linux): Azul #5fa8ff e Cinza #2d4a63 (tambem o quadradinho do tema).
- Gruvbox: celula selecionada com fundo #504945 (amarelo legivel, 5,2:1; era 3,8:1).
- Tabelas de UTRs, canais e cabos lidas so dos CSV embutidos no app, como no app Rust. Removido: CSV externo em
  `data/` ao lado do exe ou na pasta atual (podia trocar uma tabela sem aviso) e a copia das tabelas no codigo.
- Sobre com as alturas de linha do app Rust; `--about` abre o Sobre, como no app Rust.
- Icone novo ("SCADA" sobre "NMR5"; em 16-24 px so "NMR5") no exe, no instalador, no menu do Linux e na janela.
- Medidas iguais as do app Rust: altura das linhas das tabelas e dos cabecalhos, espacos entre blocos, largura das
  colunas pela mesma regra, menus em blocos de 80 px, margem de 16 px e conteudo de no maximo 1240 px.
- Sobre no formato do app Rust; titulos das janelas terminam em "- NMR5 RTU BitByte".
- Sobre em janela propria e nao modal, como no app Rust: a janela principal segue usavel com ele aberto, e abrir de
  novo traz a mesma janela para a frente.
- O botao de trocar o tema virou um quadradinho.
- Tabelas sem a coluna de numero da linha e sem barra de rolagem, como no app Rust (a roda do mouse e as teclas
  continuam rolando).
- Copia como no app Rust: menu Editar com `Copiar` (`Ctrl+C`), `Copiar tabela` (`Ctrl+Shift+C`) e `Selecionar tudo`
  (`Ctrl+A`); clique direito na celula com `Copiar valor`, `Copiar linha` e `Copiar tabela`; clique direito no
  cabecalho com `Copiar cabecalho` e `Copiar tabela`. Sai `Copiar linha com cabecalho`.
- Janela do Guia NMR5 com o botao `Abrir no navegador`, como no app Rust.
- Copia: nova entrada "Copiar tabela" (cabecalho e linhas na tela) no menu Editar e no menu de contexto.
- Temas: os seis continuam e ha um setimo, Rust, com as cores do app Rust; cada tema tem seu par de cores para
  dentro e fora da escala.
- Aviso "Modo de exibição" do Linux com acentos.
- Guia NMR5 sem o nome nem a data da copia do banco.
- Sobre: "Versao 2.0.0 - commit <hash completo> - <data>" no build oficial, numa linha so (janela de 600 px, como
  no app Rust; a data era cortada) e "Versao 2.0.0 - dev" fora dele.
- Ajuda > Guia no navegador abre o guia no navegador padrao.
- Texto selecionado nos campos com a cor de selecao do tema, como no app Rust (era um azul fixo, cerca de 2:1 nos
  temas escuros).
- Barra de menus: menu aberto na cor de selecao do tema e item sob o mouse na cor de hover do tema, como no app Rust.
- Menus abertos, menus do clique direito e dicas na cor de menu do tema, como no app Rust: borda na cor das linhas,
  item sob o mouse na cor de hover e o atalho de teclado numa coluna propria (cobria nomes longos, como
  "Selecionar tudo" e "Copiar tabela").
- Erros inesperados e avisos tambem vao para `nmr5-rtu-bitbyte-python-erro.log` (Windows `%LOCALAPPDATA%\NMR5`,
  Linux e macOS `$XDG_STATE_HOME/nmr5` ou `~/.local/state/nmr5`), como no app Rust: o exe sem console perdia todo
  erro. Um erro inesperado numa acao vai para o log e o app segue; so um erro critico (falta de memoria ou
  invariante quebrada) fecha o app, mesmo quando o proprio log falha. Tambem vao para o log os avisos do Qt (folha
  de estilo invalida, arquivo do guia ausente) e um erro ao carregar o Qt numa maquina sem a DLL.
- Linux: o comentario do menu de aplicativos e a descricao do `.deb` sao a frase do `Sobre` ("Conversão
  BITBYTE/PNTNO, calculadora analógica, UTRs e cabos do SCADA NMR5."), como no app Rust; antes diziam BITBYT,
  "Raw Counts" e nao tinham acento.
- Linux: com `QT_QPA_PLATFORM` escolhido pelo usuario, a abertura nao consulta mais o servidor X (um `DISPLAY`
  remoto sem resposta podia segurar a abertura).
- Aviso "Modo de exibição": OK na cor primaria e nome da distro na cor dos rotulos, como no Sobre e no app Rust.
- Grafico: so o botao esquerdo arrasta o ponto vermelho, como no app Rust.
- Busca: o leitor de tela le "Buscar na tabela", o texto da tela (lia "Pesquisar").
- Ordenar uma tabela ou abrir e fechar um grupo de cabos tira a selecao (as linhas mudam de lugar), como no app
  Rust; valores iguais ficam na ordem dos dados nos dois sentidos.
- Copiar linhas e tabelas usa o fim de linha do sistema (Windows CRLF, antes LF; Linux e macOS LF), como o app Rust.
- Calculadora: um valor cuja contagem passa de 19 digitos (ex.: Valor de ENG 100000000000000000 numa faixa 0..100)
  mostra "Resultado fora da faixa numérica.", como o app Rust, em vez de um INT16 de 20 digitos.

### Removido
- Limites de corrente livres, a lista `Entrada`, os botoes `Calcular` e `Range pelo BIAS/SCALE` e as janelas de
  aviso do conversor e da calculadora (interface anterior).
- Build opcional com Nuitka, instaladores do Python em `runtimes/`, pasta `historico_codigo/` e os pipelines do
  GitLab e do Bitbucket.

## 1.6.0 - 2026-11-18

Rodada 3 dos 5 apps NMR5: mesmo calculo e mesmos textos no Web, Python, Java, C++ e Rust.

### Corrigido
- SCALE agora e o Range sup direto (corrige perda de precisao com faixas extremas). Antes era recomposto como
  BIAS + inclinacao; com 4-20 mA e Range -10000000000000000..0.1 o 0.1 se perdia. Vale tambem no Bipolar. Nenhum
  vetor anterior mudou (4-20 mA, 0..100 continua BIAS -25, SCALE 100).
- Unipolar/Bipolar: o circulo vazio era preto nos temas escuros (quase invisivel); agora usa a cor do texto do
  tema. Tema Cinza: quadro `Resultado` claro como o resto do tema (era escuro) e bordas dos campos visiveis.
- Calculadora: os campos (Limite inferior, Limite superior, Range inf, Range sup e Valor) tem nome acessivel
  para leitor de tela e UI Automation.
- Linux: com fonte mais larga, os botoes do conversor crescem e a linha da regra do SDRM quebra em vez de ficar
  cortada.

### Alterado
- Conversor (SOSTAT), textos iguais nos 5 apps: linha "Regra do SDRM Secao 21. Para um ponto especifico, o banco
  e a referencia."; o "?" mostra "Excecoes: SEMD1, SEMD3, SEMD4, CAG60, UTRCLP, UTRs pseudo e 4WAY de CD01,
  ECCANDE e 765kV. Ha pontos divergentes tambem em UTRs padrao (ex.: UTR670-1)."; PNTNO 0-2047 (PNTNO → BITBYT)
  mostra "Bloco 2WAY sem timestamp (Secao 21). Se for analogico (SOANLG): BITBYT = PNTNO.".
- Guia NMR5 revisado (tom formal, explicacoes mais completas, pontos fora da regra em UTRs padrao e a
  ambiguidade do PNTNO 0-2047), figuras regeneradas.
- Retoques no `Grafico`: "ENG" no eixo vertical, titulo centrado, rotulo do valor atual ao lado do losango (sem
  cruzar a reta) e janela menor (780 x 620, era 860 x 680).
- Linux: X11 primeiro e Wayland so como reserva, com o aviso "Modo de exibicao" na abertura (causa, comando de
  instalacao da distro, `Copiar` e link `Ajuda`); sem X11 e sem Wayland, mensagem no terminal e codigo 2. README:
  secao "Linux: X11 e Wayland".
- Tabelas (UTRs, cabos, canais e a do `Grafico`): numeros a direita, faixas e codigos (17-20, 0x4ccc, IP)
  centralizados, texto a esquerda, com o cabecalho alinhado a coluna.

## 1.5.0 - 2026-11-17

Correcao do conversor digital (SOSTAT). A mesma regra, os mesmos textos e os mesmos vetores de teste valem nos 5
apps (Web, Python, Java, C++ e Rust).

### Corrigido
- Conversor digital (SOSTAT): os blocos de 2 bits do SDRM Secao 21.4 estavam incompletos. O app so conhecia
  25000-25063, 36000-36063 e 36088-36095; o resto dos blocos dava "Entrada fora dos intervalos validos". Agora
  valem os quatro blocos inteiros, nos dois sentidos: 20000-20255 <-> 4096-4599, 25000-25255 <-> 4608-5111,
  33000-33255 <-> 5120-5623 e 36000-36255 <-> 5632-6135. Pontos que existem no banco e davam erro:
  36086/5798, 36087/5799 (UTR509A e UTR618A), 25133/4869 e 25143/4887 (ECCANDE).
- Nenhum numero que a versao anterior ja dava mudou (conferido de -5 a 70000 nos dois sentidos,
  `tests/test_sostat_vectors.py`); 888 entradas em cada sentido passaram de erro para numero.

### Alterado
- Nomes alinhados ao banco e ao SDRM: o antigo campo PTNO e o BITBYT; o antigo BitByte e o PNTNO.
- Conversor com um campo "BITBYT (endereco IEC) ou PNTNO (ponto NM)", botoes "BITBYT → PNTNO" (Enter),
  "PNTNO → BITBYT" e "Limpar" (era o "x"), e resultado com rotulo ("PNTNO do BITBYT 36086" e o numero).
- Uma linha de alcance: "Regra do SDRM Secao 21, valida para as UTRs padrao."; o "?" ao lado mostra "Excecoes: SEMD1, SEMD3,
  SEMD4, CAG60, UTRCLP e UTRs pseudo. 4WAY de CD01, ECCANDE e 765kV: numeracao propria.". O texto completo esta no
  README, com a tabela de faixas.
- Mensagens mais curtas: "Entrada invalida ou fora das faixas do SDRM." (todos os erros); "Faixa 0-2047: mesmo
  numero (analogico, SOANLG)."; "Bloco 2WAY sem timestamp (Secao 21)."; PNTNO 7000-8192 continua dando 0, com o
  aviso "Faixa de pseudo ponto: BITBYT 0 nas UTRs padrao. SEMD1, SEMD3 e SEMD4 tem pontos reais aqui.". Sairam
  "Calculadora para SOSTAT, verifique a SOANLG para pontos analogicos", "2WAY sem timestamp, verificar se e
  analogico", "PseudoPoint retorna PTNO 0" e "Entrada invalida" / "Entrada fora dos intervalos validos".
- Licenca: GPL v2 ou posterior (antes: BSD 2-Clause). `LICENSE` com o texto da GPL v2, `pyproject.toml` com
  `GPL-2.0-or-later`, linha "Licenca" no `Sobre`; o zip, o `.exe` unico, o instalador, o `.run` e o `.deb` levam o
  `LICENSE` (o `.deb` tambem `/usr/share/doc/nmr5-rtu-bitbyte-python/copyright`, texto simples so com a linha da
  licenca). Sem linha de copyright no README, no instalador nem no `.deb`.
- Uma fonte so (13 px) em toda a janela principal: rotulos e campos da calculadora, Unipolar/Bipolar, botoes,
  titulos de secao, pesquisa e cabecalhos das tabelas (antes 10, 11 e 13 px misturados). Titulo "Conversao Raw
  Counts - Bias/Scale" sem acento, como o outro painel.
- Sem frases de instrucao na tela: sairam a linha de ajuda abaixo da tabela de cabos (fica o tooltip do grupo), o
  "confira os campos" do grafico e a explicacao de Baud/IP na janela de canais. Saiu o rotulo "Localizacao das
  UTRs" repetido acima da pesquisa; a bolinha de tema fica ao lado do `Ir`.
- Observacao da tabela de UTRs: "Obs.: UTR506 e UTR506-1 utilizam o protocolo IEC 60870-5-104 (TCP); os valores de
  Link mantidos sao os do enlace anterior.". Grafico: "ENG" (tooltip "Unidades de Engenharia").

### Adicionado
- `Ajuda > Guia NMR5`: o guia de pontos analogicos e digitais (mesmo conteudo nos 5 apps) numa janela propria, nao
  modal, com figuras (2x em tela HiDPI) e indice com links. Vai em todos os produtos (pasta `guia/`).
- O "?" das excecoes do conversor ficou do tamanho da linha de texto (era um botao redondo grande). Escala de tela
  exata (125%, 150%) sem arredondar nem esticar bitmap: texto nitido em HiDPI.

### Corrigido (auditoria externa, item 14)
- CSV externo de cabos com faixas de grupo que nao sao 4 pares e 9 fios (ex.: pares `17-18`, fios `51-52`)
  gerava condutores fora das faixas declaradas. Agora o arquivo e recusado ao carregar e vale a tabela embutida.

## 1.4.0 - 2026-11-17

A 1.3.3 (so a correcao do SCALE) nao foi publicada: entra inteira nesta versao.

### Adicionado
- Faixa `Unipolar` (monopolo) ou `Bipolar` (dipolo), como a planilha original, com a mesma regra nos 5 apps.
  Bipolar e sempre o tipo 0-20 mA em -20..+20 mA: os limites de corrente viram -20 e 20 (somente leitura),
  Range inf e o valor em -20 mA, Range sup o valor em +20 mA e BIAS o valor em 0 mA (o meio); INT16
  -32768..32767, negativo `ROUNDDOWN(mA / 20 x 32768)`, positivo `INT(mA / 20 x 32767)`, e INT16 negativo volta
  para mA com x 20 / 32768. O botao `4-20 mA` com Bipolar volta para Unipolar; ao sair do Bipolar os limites
  digitados antes voltam. Unipolar mantem a regra de antes (32767 dos dois lados; INT16 negativo e fora de escala).
- Caminho inverso so onde e unico e exato: `BIAS (banco)` + `SCALE (banco)` + botao `Range pelo BIAS/SCALE`
  preenche Range inf e Range sup: 4-20 mA min = (4 x BIAS + SCALE) / 5; 0-20 mA min = BIAS; Bipolar min = 2 x BIAS -
  SCALE; max = SCALE nos tres. Com outros limites de corrente o inverso nao e unico e nao e feito (mensagem de
  erro, range nao muda): o mesmo BIAS 100, SCALE 200 e 0-20 mA 100..200 ou 4-20 mA 120..200. INT16/HEX16 ->
  engenharia continua pelo campo `Entrada`. BitByte -> PTNO nao mudou: casos sem resposta unica (PseudoPoint
  7000-8192, metade vazia de bloco, impar) continuam como aviso ou erro.
- Botao `Grafico`: janela com a reta do SCADA (`eng = BIAS + (SCALE - BIAS) x INT16 / 32767`), os 5 pontos da
  planilha (min, 25%, 50%, 75%, max; no bipolar -20, -10, 0, +10 e +20 mA) com INT16 e mA no eixo, BIAS e SCALE
  marcados, o trecho abaixo do limite inferior tracejado, o valor atual em destaque e a tabela de 5 pontos
  (engenharia, mA, INT16, HEX16 e o que o SCADA le). Acompanha a calculadora enquanto aberta.
- `Ajuda > Sobre` novo: versao, build, Python/PyQt6/Qt, autor e links clicaveis do GitHub e do GitLab.

### Alterado
- Titulo da janela curto: `NMR5 RTU BitByte 1.4.0 - Python` (o mesmo padrao nos outros apps). O nome do pacote,
  do instalador e da pasta de instalacao continua `NMR5 RTU BitByte (Python)`.
- Calculadora recalcula a cada campo editado, como a planilha, e nao apaga o que foi digitado: os botoes `0-20 mA`
  e `4-20 mA` mudam so os limites de corrente (antes trocavam tambem range, entrada e valor); trocar `Entrada`
  converte o valor para a nova unidade (mesmo ponto); um numero incompleto mostra o motivo na linha de estado,
  sem janela de erro (a janela continua no `Calcular` e no Enter).

### Corrigido
- ERRO GRAVE na calculadora analogica: o SCALE estava errado sempre que BIAS != 0, ou seja, todo 4-20 mA e todo
  0-20 mA com range inferior diferente de zero. O app mostrava a inclinacao (variacao de engenharia de INT16 0 a
  32767) no lugar do SCALE. No SCADA NMR5 (planilha original e tabela RANGER_SOANLG do banco) vale
  `eng = BIAS + (SCALE - BIAS) * INT16 / 32767`: SCALE e o valor de engenharia em INT16 = 32767. Exemplos: 4-20 mA,
  0..100 dava BIAS -25 e SCALE 125 (certo: SCALE 100); 4-20 mA, 0..80 dava SCALE 100 (certo: 80); 0-20 mA, -36..36
  dava SCALE 72 (certo: 36). Errado desde a 0.2.1 ate a 1.3.2. O BIAS e as conversoes medido, mA, INT16 e HEX16
  sempre estiveram certos e nao mudaram. Quem copiou o SCALE do app para o banco com BIAS != 0 deve conferir.
  Casos com BIAS = 0 (0-20 mA com range a partir de 0, bipolar simetrico) ja davam o SCALE certo.

## 1.3.2 - 2026-11-16

### Corrigido
- Tela pequena ou com escala: em 1366 x 768, ou 1920 x 1080 com escala de 125% a 150%, a janela abria mais alta
  que a area util e o tamanho minimo nao deixava diminuir: a parte de baixo da calculadora (resultados e linha de
  estado) ficava fora da tela. Agora a janela e o tamanho minimo nunca passam da area util da tela (a janela e
  movida para dentro se preciso) e a coluna da calculadora ganha barra de rolagem vertical quando falta altura,
  como na versao C++ 1.3.1. Em tela grande com escala de 100% o tamanho e o desenho sao os mesmos da 1.3.1.

## 1.3.1 - 2026-11-15

### Corrigido
- Temas Claro e Cinza: a linha de estado da calculadora analogica (ex.: `12 mA | 50.0% range | 60.0% raw`) e o
  aviso `FORA ESCALA` saiam em cinza claro e laranja claro sobre fundo claro, quase invisiveis (contraste 1,3 a
  1,7). Agora usam cores escuras proprias de cada tema (contraste minimo 4,5 em todos os seis temas, conferido
  por teste).

### Documentacao
- README reescrito para quem recebe o programa: link da release, qual arquivo escolher, como usar cada tela e
  menu, versoes testadas e limitacoes conhecidas. Entre elas: o CSV externo da 1.3.0 nao vale para o `.exe`
  unico (ele roda de uma copia em `%LOCALAPPDATA%`; use o `.zip` ou o instalador) e a janela precisa de cerca de
  860 pixels de altura.

## 1.3.0 - 2026-11-15

### Adicionado
- Menu `Configuracoes > Tema` com seis temas, com os mesmos nomes nas versoes Java e C++: Gruvbox (padrao),
  Escuro, Claro, Cinza, Azul e Dracula (novo). O tema escolhido fica gravado e volta na proxima execucao. A
  bolinha que troca o tema continua.
- Menu `Ajuda > Sobre`. O Sobre mostra o numero e a data do build ("Versao 1.3.0 - build N (AAAA-MM-DD)"; N =
  numero de commits) e a funcao em uma linha. Rodando do fonte aparece "build dev".
- CSV externo: `data/rtu_rows.csv`, `data/cable_rows.csv` ou `data/rtu_channel_rows.csv` valido ao lado do
  executavel (ou na pasta atual) substitui a tabela embutida, com os mesmos nomes, pastas e cabecalhos da versao
  C++. Arquivo invalido: aviso e tabela embutida. `data/cable_rows.csv` entra no repo como modelo.
- Janela "Canais e protocolos": menu `Editar` proprio. Em todas as tabelas: `Selecionar tudo` no menu e no
  clique direito; duplo clique numa celula copia o valor.
- Resultados do conversor e da calculadora podem ser selecionados e copiados. Enter no campo `Valor` calcula.
- Pesquisa sem diferenciar acentos (`Força` acha `Casa de Forca`). Indicador "Filtro ativo" e botao `x` para
  limpar o campo de busca.
- Tabela de cabos: ponteiro de mao sobre as linhas de grupo e linha de ajuda abaixo da tabela.

### Alterado
- Conversor: mensagens separadas, iguais as da versao C++: "Entrada invalida" (texto ou numero negativo) e
  "Entrada fora dos intervalos validos" (numero fora das faixas).
- O primeiro menu `NMR5 RTU` fica so com `Limpar filtros/calculos`; temas e Sobre mudaram de menu.
- Raiz do repo: so os atalhos `build_<os>_<arch>.*`, `build_debian_amd64_wsl.ps1` e `clean.*`. Os atalhos
  variantes `build_python_*` e `build_run_python_*` da raiz (copias de `scripts/python/`) foram apagados; os
  scripts continuam em `scripts/python/` e rodam de la.
- Exe unico do Windows (launcher `tools/sfx`, igual nos tres repos): a limpeza do cache apaga so as outras
  versoes do mesmo app e variante (prefixo = id do cache sem `-<versao>-<sha12>`) e tambem as pastas com os
  nomes antigos (`nmr5-rtu-*`, `nmr5-rtu-pyqt-*`, `BitByte-*`) que nao estejam em uso.

### Corrigido
- Colunas cortadas: a janela de canais cortava o IP porque as larguras eram medidas antes de a janela aparecer,
  com a fonte padrao e nao a de 13px do `style.qss`. Agora todas as colunas (UTRs, cabos e canais) se ajustam ao
  conteudo com a fonte real, inclusive depois de abrir grupos de cabos, e a janela de canais abre larga o
  bastante para todas as colunas.

## 1.2.0 - 2026-11-15

### Adicionado
- Copiar das tabelas (Localizacao das UTRs, cabos e Canais e protocolos): clique direito na tabela, ou menu
  `Editar` na janela principal, com `Copiar valor` (Ctrl+C), `Copiar linha` (Ctrl+Shift+C) e
  `Copiar linha com cabecalho`. A linha vai com os valores separados por TAB e cola certo no Excel, uma coluna por
  valor. Com varias linhas ou celulas selecionadas, copia todas. TAB ou quebra de linha dentro de um valor vira
  espaco. Na tabela de cabos a seta do grupo (`▸`/`▾`) nao vai junto.
- Pesquisa que filtra: ao digitar em "Buscar nas tabelas", as tabelas de UTRs e de cabos mostram so as linhas com o
  texto em qualquer coluna (sem diferenciar maiusculas). O botao `Ir` continua selecionando as celulas encontradas.
  Na tabela de cabos, um grupo Laranja/Violeta fechado aparece quando o texto esta em um dos seus 9 condutores
  (ex.: `95` mostra o grupo 91-99); ao abrir o grupo, so os condutores com o texto aparecem.
- Janela "Canais e protocolos das UTRs": campo `Pesquisar` proprio, que filtra as 66 linhas por qualquer coluna
  (canal, protocolo, IP, porta etc.).

### Corrigido
- Calculadora analogica: a mensagem "Limite superior deve ser diferente de zero" perdeu o ponto final e ficou igual
  as versoes C++ e Java.
- Build Debian pelo WSL (`build_debian_amd64_wsl.ps1`): a copia dos produtos para `dist\debian\amd64\` parava nos
  links simbolicos da pasta `_runtime` ("Could not find a part of the path"). A copia agora e feita pelo Linux e
  cada link vira um arquivo no Windows.

## 1.1.0 - 2026-11-15

### Adicionado
- Menu `Tabelas > Canais e protocolos`: nova tabela somente leitura "Canais e protocolos das UTRs" em janela
  propria (66 linhas: canal, canal alternativo, endereco no canal, protocolo, tipo do canal, baud, IP, porta), com
  os dados da base SCADA NMR5 de 2026-07-14. Dados em `data/rtu_channel_rows.csv`, gerados por
  `tools/gen_rtu_channel_table.py`.
- Tabela "Localizacao das UTRs": linhas `SEMD1` (Logic 102, Link 68) e `SEMD3` (Logic 105, Link 72); a tabela
  passa de 64 para 66 linhas. Os campos de localizacao dessas duas nao existem na base e aparecem como `-`.
- Tabela de cabos: os grupos Laranja e Violeta continuam em uma linha cada e agora abrem ao clicar (ou com
  Enter/Espaco): os 9 condutores do grupo aparecem logo abaixo, como no documento `6006-DC-7199-E` (cores do
  padrao Rosa, pares 17 a 40, fios 51-99 e 01-09). Clicar de novo fecha. A seta de abrir/fechar fica em cima do
  numero, na celula Par do grupo (`▸ 37-40` fechado, `▾ 37-40` aberto).

### Alterado
- Campos numericos (PTNO, BitByte e campos analogicos): aceitam somente espacos em volta (qualquer espaco Unicode,
  removido), um sinal `+` ou `-` opcional e digitos ASCII `0-9`, mais o separador decimal (ponto ou virgula) nos
  campos decimais e os digitos hexadecimais ASCII (com `0x` opcional) no HEX16. Passam a ser recusados: digitos nao
  ASCII (`１２`, `٣`, `३`), espaco no meio (`1 2`), sinal duplo, letras e, nos campos decimais, notacao com expoente
  (`1e3`), `inf` e `nan` (agora com a mensagem "valor numerico invalido"). Mesma regra nas versoes Java e C++.
- Calculo analogico: range, limite superior e faixa de corrente com modulo ate 1e-12 sao recusados, como na versao
  C++ (antes so o zero exato). As mensagens das duas faixas passam a ser as da versao C++: "Range superior deve ser
  diferente do inferior" e "Limites de corrente invalidos".

### Removido
- Pasta `cpp/` (prototipo C++ antigo, ja migrado) e os jobs `cpp_gate`/`cpp-gate` do GitLab e do Bitbucket. A
  versao C++ fica em <https://github.com/mauriciomenon/NMR5_RTU_BitByte_Cpp>.

## 1.0.0 - 2026-11-14

Nomes unicos por linguagem: o app passa a se chamar "NMR5 RTU BitByte (Python)" e todo produto comeca com
`nmr5-rtu-bitbyte-python` (as versoes Java e C++ usam `-java` e `-cpp`). Atualizacao: o instalador Windows
desinstala antes a instalacao antiga (`nmr5-rtu-pyqt`) e o `.deb` substitui o pacote antigo `nmr5-rtu-pyqt`;
nao ficam duas copias. Repositorio: `https://github.com/mauriciomenon/NMR5_RTU_BitByte_Python`.

### Corrigido
- `.deb`: o comando instalado era `nmr5_rtu`, o mesmo do `.deb` da versao C++ (os dois pacotes colidiam). Agora
  e `/usr/bin/nmr5-rtu-bitbyte-python`, com o app em `/opt/nmr5-rtu-bitbyte-python/`.
- Instalador Windows: o atalho baixa o NSIS fixado no manifesto (SHA-256 conferido) e exige o
  `-installer.exe`; antes, sem NSIS no PC, o build terminava sem erro e sem instalador.
- Todos os scripts de build Linux (nao so os atalhos) recusam a pasta do Windows pelo WSL.
- Uma falha de build ou de teste nao apaga mais os produtos anteriores de `dist/<os>/<arch>/`.
- `.tar.zst` do Arch: arquivos gravados como root (uid/gid 0), nao com o usuario que fez o build.

### Adicionado
- Titulo da janela com nome e versao; "Sobre" mostra nome, versao, funcao, versoes de Python/PyQt6/Qt, autor e
  o endereco do codigo.
- Arquivo unico Linux `.run` (Debian e Arch), que extrai uma vez para `~/.cache/nmr5_rtu/`, confere a pasta
  antes de reutilizar e apaga extracoes de versoes antigas.
- `.deb` e `.tar.zst`: entrada no menu de aplicativos (`.desktop`) com icone.
- Informacao de versao (Propriedades > Detalhes) no exe do app, no exe unico e no instalador.
- `clean.ps1` / `clean.sh` (equivalente a `make clean`) e `README-BUILD.txt` com cada comando, pasta e produto.

### Alterado
- Exe unico Windows: usa o launcher comum dos tres repos (`tools/sfx`). Extrai uma vez para
  `%LOCALAPPDATA%\NMR5_RTU_cache\` e abre direto nas execucoes seguintes (antes extraia a cada execucao);
  confere os arquivos antes de reutilizar e apaga extracoes de versoes antigas.
- Nomes: produtos `nmr5-rtu-bitbyte-python-<versao>-<os>-<arch>.<ext>`, exe `nmr5-rtu-bitbyte-python.exe`,
  pasta de instalacao `C:\Program Files\NMR5 RTU BitByte (Python)`, pacote `.deb` `nmr5-rtu-bitbyte-python`,
  `NMR5 RTU BitByte (Python).app`; projeto Python `nmr5-rtu-bitbyte-python`. Os produtos Nuitka opcionais usam
  `nmr5-rtu-bitbyte-python-nuitka`.
- Os atalhos de build nao deixam intermediarios na pasta do repo (sem `__pycache__` nem `.pytest_cache`).
- Os atalhos `build_<os>_<arch>` recusam arvore com alteracoes nao commitadas e imprimem o commit usado.
- Os atalhos rodam todo comando `uv` com `UV_LOCKED=1`: um `uv.lock` desatualizado para o build em vez de ser
  refeito no meio dele.
- README: comando de upload anexa so os produtos da versao; o Python minimo (3.13) nao e testado no CI.

### Removido
- Exe unico PyInstaller `--onefile` (Windows) e binario unico `--onefile` (Debian), trocados pelo launcher comum.
- Nomes antigos `nmr5-rtu-pyqt-*`, `nmr5_rtu.exe`, comando `nmr5_rtu` e `/usr/local/bin/nmr5_rtu`.

## 0.2.4 - 2026-11-14

### Corrigido
- Entradas com `_` (ex.: `1_0`) eram aceitas como numero (10) e um erro de digitacao virava resultado valido;
  agora sao recusadas, como nas versoes Java e C++ (achado no teste diferencial entre as tres versoes).
- Cota com virgula decimal (127,6 e 144,5), como na versao Java; a tabela mostra o texto como esta nos dados e
  ordena pelo valor numerico em qualquer idioma do sistema.

### Adicionado
- Instalador Windows NSIS `nmr5-rtu-pyqt-<versao>-w11-<arch>-installer.exe` e atalho `build_macos_amd64.sh`.
- Observacao abaixo da tabela de UTRs: UTR506 e UTR506-1 agora usam o protocolo IEC 60870-5-104 (os valores de
  Link mantidos sao os do enlace anterior); conferido com a base SCADA NMR5 de 2026-07-14.
- Extrato da base NMR5 (UTRs, canais, IEC, pontos) em `docs/nmr5_db4_2026-07-14/`.

### Alterado
- Atalhos Linux recusam rodar na pasta do Windows pelo WSL (`/mnt/c`, codigo 2): o build Linux vai num clone no
  disco do Linux e nao mistura `.venv`, `.tools` e `dist` com o build Windows.
- Ferramenta de build atualizada: uv 0.13.8.
- GitHub Actions so roda verificacoes leves (ruff, ty e pytest em Linux, um Python); builds e pacotes sao
  gerados localmente pelos atalhos da raiz e anexados ao release com `gh release upload`.

## 0.2.3 - 2026-11-13

### Corrigido
- Tabela de cores dos cabos: grupo II Laranja (pares 21-24) e fio 61-69, nao 61-99, conforme o documento
  Itaipu 6006-DC-7199-E R1 (copia em `docs/`); o titulo da tabela agora cita o documento e um teste fixa as faixas.

### Alterado
- Build reproduzivel: `tools/versions.env` fixa uv 0.13.7 e CPython 3.15.2; os atalhos da raiz baixam esse uv
  (SHA-256 conferido) e o CPython para `.tools/` e imprimem caminho e versao de cada ferramenta (codigo 3 se faltar algo).
- CI: uv fixado, runner `ubuntu-26.04` nos dois workflows, `actions/checkout` v7.0.1 no Secret Scan;
  pipelines GitLab/Bitbucket (nao executados) alinhados ao GitHub e com imagens fixadas por digest.

## 0.2.2 - 2026-11-13

### Corrigido
- Valores `inf`, `nan`, `1e999` ou numeros enormes fechavam o app; agora mostram erro em PT-BR com o nome do campo.
- Modos INT16/HEX16: o raw digitado e mantido (antes podia aparecer 1 a menos); INT16 limitado a -32768..32767 e
  HEX16 a 0x0000..0xffff (negativos eram aceitos).
- Valor fora da faixa int16 mostra `--` em vez de um hex mascarado plausivel.
- Fundo de escala exato nao e mais marcado "FORA ESCALA" por arredondamento.
- Botoes de preset voltam o modo para "Medido" antes de calcular.
- Virgula decimal aceita ("4,5"); mensagens de erro em PT-BR; resultados antigos sao limpos no erro.
- Tabelas de referencia somente leitura, ordenacao numerica, busca rola ate o resultado.
- Pacote `.deb`: o comando instalado `nmr5_rtu` nao abria (caminho errado); agora declara as bibliotecas do sistema.
- Scripts de build funcionam de qualquer pasta; build PyInstaller nao apaga mais os produtos Nuitka; zips sem caminho de stage.

### Adicionado
- Executavel unico Windows (`nmr5-rtu-pyqt-<versao>-w11-amd64.exe`) e Debian (`nmr5-rtu-pyqt-<versao>-debian-amd64`).
- Atalhos de build por SO/arquitetura na raiz; CI no GitHub (Python 3.13 e 3.15); instaladores do Python em `runtimes/`.

### Alterado
- PyQt6 6.12, ruff 0.17, ty 0.0.104, nuitka 4.3, pytest 9.2; `uv.lock` resolvido pelo PyPI.
- Testes: 16 -> 129.

## 0.2.1 - 2026-11-13
- Primeira release publicada do port PyQt6.
