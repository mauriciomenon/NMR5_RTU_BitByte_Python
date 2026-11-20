# NMR5 RTU BitByte (Python)

Ferramenta de mesa para o SCADA NMR5: converte pontos entre BITBYT (endereco IEC) e PNTNO (ponto NM), calcula pontos analogicos
(Raw Counts, BIAS/SCALE, INT16/HEX16) e consulta as tabelas de localizacao das UTRs, de canais e protocolos e de
codigo e cores dos cabos. Versao Python/PyQt6; as versoes Java (`NMR5_RTU_BitByte_Java`, a origem) e C++
(`NMR5_RTU_BitByte_Cpp`) fazem as mesmas contas e mostram as mesmas tabelas, e podem ficar instaladas juntas. As
versoes Web (`NMR5_RTU_BitByte_Web`) e Rust (`NMR5_RTU_BitByte_Rust`) fazem as mesmas contas.

## Baixar

Pagina de downloads: <https://github.com/mauriciomenon/NMR5_RTU_BitByte_Python/releases/latest>

Nenhum arquivo precisa de Python, Qt ou outro runtime instalado: tudo vai dentro do arquivo. Os arquivos nao sao
assinados; no Windows, se o SmartScreen avisar, use `Mais informacoes > Executar assim mesmo`.

### Qual arquivo escolher

| Sistema | Arquivo | Para quem | Como usar |
| --- | --- | --- | --- |
| Windows 11 x64 | `nmr5-rtu-bitbyte-python-<versao>-w11-amd64.exe` | Recomendado: um arquivo so, sem instalar e sem administrador | Duplo clique. A primeira execucao demora uns 20 s (extrai o app para `%LOCALAPPDATA%\NMR5_RTU_cache\`); as seguintes abrem direto. Pode ficar em qualquer pasta, inclusive com espaco ou acento no nome. |
| Windows 11 x64 | `nmr5-rtu-bitbyte-python-<versao>-w11-amd64.zip` | Quem prefere uma pasta (ou quer usar CSV externo, ver abaixo) | Extrair e abrir `nmr5-rtu-bitbyte-python\nmr5-rtu-bitbyte-python.exe`. Sem administrador. |
| Windows 11 x64 | `nmr5-rtu-bitbyte-python-<versao>-w11-amd64-installer.exe` | Quem quer atalho no menu Iniciar e desinstalador | Pede administrador. Instala em `C:\Program Files\NMR5 RTU BitByte (Python)\` e cria o atalho `NMR5 RTU BitByte (Python)`. Uma versao anterior e atualizada no mesmo lugar (feche o programa antes). Desinstalar em `Configuracoes > Aplicativos`. |
| Debian 13 amd64 | `nmr5-rtu-bitbyte-python-<versao>-debian-amd64.deb` | Recomendado no Debian/Ubuntu | `sudo apt install ./nmr5-rtu-bitbyte-python-<versao>-debian-amd64.deb`; depois o menu de aplicativos ou o comando `nmr5-rtu-bitbyte-python`. Substitui o pacote antigo `nmr5-rtu-pyqt`. |
| Debian 13 amd64 | `nmr5-rtu-bitbyte-python-<versao>-debian-amd64.run` | Um arquivo so, sem instalar | `chmod +x` e executar. Extrai uma vez para `~/.cache/nmr5_rtu/`. Precisa das bibliotecas graficas do sistema (ver "Runtimes"). |
| Debian 13 amd64 | `nmr5-rtu-bitbyte-python-<versao>-debian-amd64.zip` | Pasta do app | Extrair e executar `./nmr5-rtu-bitbyte-python`. Mesmas bibliotecas do `.run`. |

Builds para Windows arm64, Debian arm64, Arch/Artix e macOS existem nos scripts do repo (secao "Gerar o build"),
mas so sao publicados quando gerados na propria maquina; a release atual traz os arquivos da tabela acima.

## Como usar

A janela tem, a esquerda, o conversor de pontos e a calculadora analogica e, a direita, as tabelas de UTRs e de
cabos com o campo de pesquisa.

### Conversor BITBYT/PNTNO (Conversao de Pontos SCADA)

Um campo so, `BITBYT (endereco IEC) ou PNTNO (ponto NM)`, com os nomes das colunas do banco e do SDRM. Digite o
numero e clique em `BITBYT → PNTNO` (o numero digitado e o BITBYT; Enter faz o mesmo) ou em `PNTNO → BITBYT` (o
numero digitado e o PNTNO). `Limpar` limpa. O resultado aparece como "PNTNO do BITBYT 36086: 5798" (rotulo e
numero) e pode ser selecionado e copiado.

Ate a 1.4.0 a tela chamava o BITBYT de "PTNO" e o PNTNO de "BitByte"; os numeros sao os mesmos.

Regra da Secao 21 do SDRM (IEC-870-5 nao balanceado). Vale para as UTRs padrao. Nao vale para SEMD1, SEMD3, SEMD4, CAG60 e UTRCLP (numeracao propria: consultar o banco), nem para UTRs pseudo (CCR*, UTRRTC*, UTRDTS*, UTRCMD, UTRDUP, UTRIDB, UTRIBCAL, AGC*, STAUTR: BITBYT = 0). Nas UTRs CD01, ECCANDE (em parte), 765kV-P e 765kV-A os pontos 4WAY usam PNTNO = 4096 + 2 x (BITBYT - 25000). Na faixa de pseudo ponto, SEMD1, SEMD3 e SEMD4 tem pontos reais com BITBYT preenchido: so o banco responde.

Na tela fica uma linha, "Regra do SDRM Secao 21. Para um ponto especifico, o banco e a referencia.", e o `?` ao lado mostra as excecoes: "Excecoes: SEMD1, SEMD3, SEMD4, CAG60, UTRCLP, UTRs pseudo e 4WAY de CD01, ECCANDE e 765kV. Ha pontos divergentes tambem em UTRs padrao (ex.: UTR670-1)."

Faixas aceitas pelo conversor:

| Tipo | BITBYT (endereco IEC) | PNTNO (ponto NM) | Regra |
| --- | --- | --- | --- |
| Analogico | 0-2047 | 0-2047 | PNTNO = BITBYT (so BITBYT → PNTNO) |
| 2WAY sem timestamp | 10000-11023 | 0-2046 | PNTNO = (BITBYT - 10000) x 2 |
| 2WAY com timestamp | 15000-16023 | 2048-4094 | PNTNO = (BITBYT - 15000) x 2 + 2048 |
| 4WAY sem timestamp | 20000-20255 | 4096-4599 | d = BITBYT - 20000; PNTNO = int(d/8) x 16 + d mod 8 + 4096 |
| 4WAY com timestamp | 25000-25255 | 4608-5111 | d = BITBYT - 25000; PNTNO = int(d/8) x 16 + d mod 8 + 4608 |
| LACH sem timestamp | 33000-33255 | 5120-5623 | d = BITBYT - 33000; PNTNO = int(d/8) x 16 + d mod 8 + 5120 |
| LACH com timestamp | 36000-36255 | 5632-6135 | d = BITBYT - 36000; PNTNO = int(d/8) x 16 + d mod 8 + 5632 |
| Pseudo ponto | - | 7000-8192 | PNTNO → BITBYT da 0 |

Com/sem timestamp: nome do bloco no SDRM (o SOETYP do ponto esta no banco).

Na volta (PNTNO → BITBYT), PNTNO impar em 0-4095 e os restos 8 a 15 de cada grupo de 16 dos blocos 4WAY e LACH
nao existem. Mensagens ("Titulo: texto"):

| Caso | Numero | Mensagem |
| --- | --- | --- |
| Entrada nao inteira, negativa ou fora das faixas | `--` | Erro: Entrada invalida ou fora das faixas do SDRM. |
| BITBYT → PNTNO, BITBYT 0-2047 | o mesmo numero | Resultado: Faixa 0-2047: mesmo numero (analogico, SOANLG). |
| PNTNO → BITBYT, PNTNO 0-2046 par | 10000 + PNTNO / 2 | Resultado: Bloco 2WAY sem timestamp (Secao 21). Se for analogico (SOANLG): BITBYT = PNTNO. |
| PNTNO → BITBYT, PNTNO 7000-8192 | 0 | Aviso: Faixa de pseudo ponto: BITBYT 0 nas UTRs padrao. SEMD1, SEMD3 e SEMD4 tem pontos reais aqui. |
| Qualquer outro resultado valido | o numero | nenhuma |

Ate a 1.4.0 o app so conhecia parte dos blocos 4WAY e LACH (25000-25063, 36000-36063 e 36088-36095) e respondia
"Entrada invalida" para enderecos validos que existem no banco, como 36086/5798 e 25133/4869. Nenhum resultado que
ja era numero mudou.

### Conversao Raw Counts - Bias/Scale (calculadora analogica)

1. `Limite inferior` e `Limite superior`: corrente do transdutor em mA. Os botoes `0-20 mA` e `4-20 mA` trocam so
   esses dois limites (range, entrada e valor ficam como estao).
2. `Faixa`: `Unipolar` (monopolo, do limite inferior ao superior) ou `Bipolar` (dipolo, como a planilha
   original). Bipolar e sempre o tipo 0-20 mA em -20..+20 mA: os limites viram -20 e 20 (nao editaveis), Range inf
   e o valor em -20 mA, Range sup o valor em +20 mA e BIAS o valor em 0 mA (o meio); INT16 vai de -32768 a 32767.
   O botao `4-20 mA` volta para Unipolar; ao sair do Bipolar os limites de antes voltam.
3. `Range inf` e `Range sup`: escala do equipamento (unidade de engenharia).
4. `Entrada`: o que o campo `Valor` contem - `Medido` (unidade de engenharia), `mA`, `INT16` (-32768 a 32767) ou
   `HEX16` (0x0000 a 0xffff, com ou sem `0x`). Trocar a entrada converte o valor para a nova unidade (mesmo ponto).
5. Cada campo editado recalcula o resto na hora, como a planilha, sem apagar o que foi digitado. Numero incompleto
   mostra o motivo na linha de estado. `Calcular` (ou Enter no campo `Valor`) abre uma mensagem se houver erro.
6. Caminho inverso: `BIAS (banco)` e `SCALE (banco)` + `Range pelo BIAS/SCALE` preenchem Range inf e Range sup
   (4-20 mA: min = (4 x BIAS + SCALE) / 5; 0-20 mA: min = BIAS; Bipolar: min = 2 x BIAS - SCALE; max = SCALE).
   Com outros limites de corrente nao e feito: o mesmo BIAS/SCALE da outra faixa com outro transdutor.
7. `Grafico`: janela com a reta do SCADA, os 5 pontos da planilha (min, 25%, 50%, 75%, max; no bipolar -20, -10,
   0, +10 e +20 mA) com ENG no eixo vertical, INT16 e mA no horizontal, BIAS e SCALE marcados, o valor atual em destaque e a tabela
   engenharia / mA / INT16 / HEX16 / o que o SCADA le. Acompanha a calculadora enquanto aberta.

O quadro `Resultado` mostra HEX16 e INT16 em destaque e, abaixo, Medido, mA, BIAS, SCALE, INT16 e HEX16. INT16
= parte inteira de (corrente / limite superior) x 32767 (sem arredondar, igual as versoes Java e C++); em Bipolar
o lado negativo usa x 32768 arredondado para zero, como a planilha. A linha de baixo mostra corrente, % do range e % do raw; `FORA ESCALA`
aparece quando a corrente sai dos limites ou o INT16 sai da faixa (negativo em Unipolar; fora de 16 bits, INT16 e
HEX16 mostram `--`). Aceita virgula ou ponto decimal.

BIAS e SCALE sao os valores do SCADA NMR5 (tabela RANGER_SOANLG): `eng = BIAS + (SCALE - BIAS) x INT16 / 32767`.
BIAS e o valor de engenharia em INT16 = 0 e SCALE o valor em INT16 = 32767 (fundo de escala, nao a inclinacao).
Exemplo: 4-20 mA, 0..100 -> BIAS -25, SCALE 100. Ate a 1.3.2 o SCALE saia errado sempre que BIAS != 0 (ex.: todo
4-20 mA); veja `CHANGELOG.md`. Desde a 1.6.0 o SCALE e o proprio Range sup (Unipolar e Bipolar), exato mesmo com
faixas extremas (4-20 mA, Range -1e16..0.1 -> SCALE 0.1).

### Tabelas e pesquisa

- `Localizacao das UTRs` (66 linhas: 64 UTRs, `SEMD1` e `SEMD3`): UTR, SOM, Logic, Link, localizacao, unidade,
  cota e eixo. A observacao abaixo da tabela explica o Link das UTR506 e UTR506-1 (IEC 60870-5-104).
- `Codigo e Cores dos Cabos de UTRs (6006-DC-7199-E R1)`: as linhas Laranja e Violeta sao grupos; clique na linha
  (ou Enter/Espaco nela) abre e fecha os 9 condutores.
- `Tabelas > Canais e protocolos`: janela propria com canal, canal alternativo, endereco, protocolo, tipo do canal,
  baud, IP e porta de cada UTR, com campo `Pesquisar` proprio.
- Clique no titulo de uma coluna para ordenar (numeros em ordem numerica). Nenhuma coluna fica cortada.
- Pesquisa: o campo `Buscar nas tabelas` filtra, enquanto se digita, as tabelas de UTRs e de cabos por qualquer
  coluna, sem diferenciar maiusculas nem acentos (`Força` acha `Casa de Forca`); um grupo de cabos fechado aparece
  se o texto estiver num dos seus condutores. Aparece "Filtro ativo"; o `x` do campo limpa. `Ir` tambem seleciona
  as celulas encontradas.
- Copiar: clique direito na tabela > `Copiar valor` (Ctrl+C), `Copiar linha` (Ctrl+Shift+C),
  `Copiar linha com cabecalho` ou `Selecionar tudo` (Ctrl+A); duplo clique copia a celula. Os atalhos valem com a
  tabela em foco. Os valores vao separados por TAB (colam no Excel uma coluna por valor).

### Menus

- `NMR5 RTU > Limpar filtros/calculos`: limpa conversor, calculadora (volta a 4-20 mA, 0-10, valor 5), pesquisa e
  selecoes.
- `Editar`: as mesmas acoes de copiar do clique direito, sobre a tabela em foco (ou a ultima usada).
- `Tabelas > Canais e protocolos`.
- `Configuracoes > Tema`: Gruvbox (padrao), Escuro, Claro, Cinza, Azul e Dracula (mesmos nomes nas versoes Java e
  C++). O tema fica gravado em `%APPDATA%\NMR5\nmr5-rtu-bitbyte-python.ini` (Windows) ou
  `~/.config/NMR5/nmr5-rtu-bitbyte-python.ini` (Linux) e volta na proxima vez. A bolinha colorida ao lado do
  `Ir` tambem troca o tema.
- `Ajuda > Guia NMR5`: janela propria, nao modal (minimizar, maximizar, fechar), com o guia de pontos analogicos e
  digitais do SCADA NMR5 (mesmo texto nos 5 apps, pasta `guia/`). A janela principal continua usavel; abrir de novo
  traz a mesma janela para frente.
- `Ajuda > Sobre`: nome, versao, numero e data do build, funcao, versoes de Python/PyQt6/Qt, autor, licenca e links
  clicaveis do codigo no GitHub e no GitLab. O titulo da janela e curto (`NMR5 RTU BitByte 1.6.0 - Python`); o
  nome do pacote e da pasta de instalacao continua `NMR5 RTU BitByte (Python)`.

### CSV externo (opcional)

Um arquivo valido `data/rtu_rows.csv`, `data/cable_rows.csv` ou `data/rtu_channel_rows.csv` substitui a tabela
embutida (mesmos nomes, pastas e cabecalhos da versao C++; os arquivos de `data/` deste repo sao o modelo). O app
procura, nesta ordem, em `<pasta do executavel>/data/`, `<pasta do executavel>/../data/`,
`<pasta do executavel>/../share/nmr5-rtu/data/` e `<pasta atual>/data/`; vale o primeiro que existir. Use o `.zip`
(pasta `data\` ao lado de `nmr5-rtu-bitbyte-python.exe`) ou o instalador (`C:\Program Files\NMR5 RTU BitByte
(Python)\data\`). Arquivo com cabecalho diferente, linha com numero errado de campos, sem linhas ou com grupo
Laranja/Violeta de faixa invalida e ignorado: o app usa a tabela embutida e so avisa no stderr (sem janela).

## Linux: X11 e Wayland

O programa abre em X11 sempre que houver servidor X (`DISPLAY`), inclusive num desktop Wayland (via XWayland).
Sem servidor X, ou sem uma biblioteca X11 que o pacote nao leva, usa Wayland como reserva e mostra na abertura o
aviso "Modo de exibicao" com a causa e o comando de instalacao da distro (o mesmo texto vai para o terminal). Sem
X11 e sem Wayland: mensagem no terminal e saida com codigo 2.

Para escolher o modo: `QT_QPA_PLATFORM=xcb` ou `QT_QPA_PLATFORM=wayland` (sem aviso).

| Distro | Bibliotecas X11 do programa | Servidor X num desktop Wayland |
|---|---|---|
| Debian / Ubuntu | `sudo apt install libxcb1 libx11-6 libx11-xcb1 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-util1 libxcb-randr0 libxcb-render0 libxcb-shape0 libxcb-shm0 libxcb-sync1 libxcb-xfixes0 libxcb-xkb1` | `sudo apt install xwayland` |
| Fedora / RHEL | `sudo dnf install libxcb libX11 libX11-xcb libxkbcommon-x11 xcb-util-cursor xcb-util-wm xcb-util-image xcb-util-keysyms xcb-util-renderutil xcb-util` | `sudo dnf install xorg-x11-server-Xwayland` |
| Arch | `sudo pacman -S libxcb libx11 libxkbcommon-x11 xcb-util-cursor xcb-util-wm xcb-util-image xcb-util-keysyms xcb-util-renderutil xcb-util` | `sudo pacman -S xorg-xwayland` |
| openSUSE | `sudo zypper install libxcb1 libX11-6 libX11-xcb1 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-util1 libxcb-randr0 libxcb-render0 libxcb-shape0 libxcb-shm0 libxcb-sync1 libxcb-xfixes0 libxcb-xkb1` | `sudo zypper install xwayland` |

O `.deb` ja instala as bibliotecas; o `.zip` e o `.run` usam as do sistema. O aviso nomeia so as que faltam.

## Versoes testadas

| O que | Onde | Data | Resultado |
| --- | --- | --- | --- |
| `.exe` unico 1.6.0 | Windows 11 Pro 10.0.26300 amd64 | 2026-11-18 | Build 9f612a9 acionado por UI Automation, capturas por PrintWindow: BITBYT 36086 -> PNTNO 5798 com o novo tooltip do `?`; PNTNO 2 -> BITBYT 10001 com "Bloco 2WAY sem timestamp (Secao 21). Se for analogico (SOANLG): BITBYT = PNTNO."; 4-20 mA, 0..100, valor 50 -> BIAS -25, SCALE 100, INT16 19660, 0x4ccc; `Grafico` com ENG no eixo; `Ajuda > Guia NMR5`; janela maximizada (Gruvbox) e padrao (Claro); tabelas com numeros a direita e faixas centralizadas |
| `.deb`/`.run`/`.zip` 1.6.0 | Debian 13.7 amd64 (WSL2, WSLg) | 2026-11-18 | Build oficial 9f612a9 com os 442 testes passando. Abre em X11 sem aviso; `env -u DISPLAY` cai no Wayland com o aviso "Modo de exibicao" no terminal; dialogo do aviso conferido sobre X11 com `NMR5_DISPLAY_WARNING_PREVIEW=1`; sem `DISPLAY` e sem `WAYLAND_DISPLAY` sai com codigo 2. Janela do modo Wayland nao conferida na tela |
| `.exe` unico 1.5.0 | Windows 11 Pro 10.0.26300 amd64 | 2026-11-17 | Campo e botoes acionados por UI Automation, capturas por PrintWindow nos temas Claro e Gruvbox: BITBYT 36086 -> PNTNO 5798 (rotulo "PNTNO do BITBYT 36086") e o `?` com as excecoes; app do zip (build 596e8d1) aberto por UI Automation: janela padrao e maximizada, `Ajuda > Guia NMR5` nao modal com a janela principal usavel, processo DPI per-monitor, captura tambem com QT_SCALE_FACTOR=1.5 |
| `.deb`/`.run`/`.zip` 1.5.0 | Debian 13.7 amd64 (WSL2) | 2026-11-17 | Build oficial com os 426 testes passando; `LICENSE`, pasta `guia/` (22 figuras) e `copyright` em texto simples no `.deb` conferidos. Nao testado num Debian com tela |
| `.exe` unico 1.4.0 | Windows 11 Pro 10.0.26300 amd64 | 2026-11-17 | Campos preenchidos por UI Automation, capturas por PrintWindow: 4-20 mA, 0..100, valor 50 -> BIAS -25, SCALE 100, 12 mA, INT16 19660, HEX16 0x4ccc (igual ao banco NMR5, RANGER_SOANLG); Bipolar -100..100, valor -50 -> -10 mA, INT16 -16384, 0xc000, BIAS 0, SCALE 100; `Range pelo BIAS/SCALE` com BIAS -20, SCALE 80 (4-20 mA) -> range 0..80; janela `Grafico` (unipolar e bipolar) e `Sobre` com os links GitHub e GitLab |
| `.deb`/`.run`/`.zip` 1.4.0 | Debian 13.7 amd64 (WSL2) | 2026-11-17 | Build oficial com os 297 testes passando. Nao testado num Debian com tela |
| `.exe` unico 1.3.2 | Windows 11 Pro 10.0.26300 amd64, tela 1920 x 1200 | 2026-11-16 | Escala 100%: mesma janela da 1.3.1 (1737 x 823, captura igual pixel a pixel fora do numero da versao no titulo). Com `QT_SCALE_FACTOR=1.4` (area util 1371 x 823): a janela cabe na tela, a calculadora ganha barra de rolagem e rolada ate o fim mostra a linha de estado. Conversor (PTNO 25063 -> BitByte 4727) e calculadora conferidos nas capturas |
| `.exe` unico 1.3.1 | Windows 11 Pro 10.0.26300 amd64, usuario sem administrador; `.exe` numa pasta com espaco e acento e cache num `%LOCALAPPDATA%` com acento | 2026-11-15 | Abre (primeira vez em ~20 s); conversor (PTNO 25063 -> BitByte 4727 -> PTNO 25063, 10005 -> 10, avisos SOSTAT e PseudoPoint, erro para texto), calculadora (normal e `FORA ESCALA`), os seis temas, pesquisa, `Canais e protocolos` e `Sobre` conferidos em capturas; a extracao da versao anterior foi apagada sozinha |
| Instalador 1.3.0 | Windows 11 Pro 10.0.26300 amd64 | 2026-11-15 | Atualiza a 1.2.0 instalada (mesma pasta e mesma entrada em Aplicativos), abre de `C:\Program Files\NMR5 RTU BitByte (Python)\`, desinstala sem deixar pasta, chave de registro nem atalho. O instalador 1.3.1 usa o mesmo script e nao foi reinstalado |
| `.deb`/`.run`/`.zip` 1.3.2 | Debian 13.7 amd64 (WSL2) | 2026-11-16 | Build oficial com os 249 testes passando. Nao testado num Debian com tela |
| Testes automatizados | Windows 11 e Debian 13 | 2026-11-18 | 442 testes `pytest` (CSV de cabos com faixas de grupo erradas, Guia NMR5 (janela, figuras, links), fonte unica nos 6 temas, calculos, conversor BITBYT/PNTNO com os vetores 6.2/6.3 e a varredura de nao-regressao, BIAS/SCALE contra o SCADA NMR5 e a planilha original, unipolar/bipolar e inverso com os vetores de paridade dos 5 apps, tabelas contra as fontes, interface offscreen, contraste dos temas, janela em tela pequena) |

Runtime dentro dos produtos: Python 3.15.2, PyQt6 6.12.0, Qt 6.12.0.

## Limitacoes conhecidas

- O `.exe` unico roda de uma copia em `%LOCALAPPDATA%\NMR5_RTU_cache\`: uma pasta `data\` ao lado do `.exe` nao e
  lida. Para CSV externo use o `.zip` ou o instalador.
- CSV externo invalido so e avisado no stderr, que o app de janela nao mostra: confira as tabelas depois de trocar
  um CSV.
- Produtos sem assinatura digital (Windows sem Authenticode, macOS sem notarizacao).
- A data do build no `Sobre` e a data UTC (um build feito a noite no Brasil pode mostrar o dia seguinte).
- Desinstalar nao apaga o arquivo do tema (`%APPDATA%\NMR5\`) nem o cache do `.exe` unico
  (`%LOCALAPPDATA%\NMR5_RTU_cache\`); podem ser apagados a mao.

## Origem dos dados

| Tabela | Fonte | Verificacao |
|---|---|---|
| Codigo e cores dos cabos de UTRs | Documento Itaipu `6006-DC-7199-E R1`, "Tabla de correspondencia para diagramas de interconexiones - cables para TADMIC y SCADA", copia em `docs/6006-DC-7199-E_R1.pdf` | `tests/test_cable_table.py` fixa as linhas agrupadas do documento; em 2026-11-13 o fio do grupo II Laranja foi corrigido de 61-99 para 61-69 |
| Canais e protocolos das UTRs (menu `Tabelas > Canais e protocolos`) | Base SCADA NMR5 de 2026-07-14, `RANGER_SORTU` + `RANGER_SOPCP` (extrato em `docs/nmr5_db4_2026-07-14/`) | `data/rtu_channel_rows.csv` e gerado por `tools/gen_rtu_channel_table.py`; `tests/test_rtu_tables.py` confere 66 linhas e a copia em `bitbyte_data.py` |
| Localizacao das UTRs | Configuracao do SCADA NMR5 (UTRs e seus canais/enlaces de comunicacao); nao ha documento publicado | Logic = `RTUNUM` e Link = `PHYADD` conferidos com a base NMR5 de 2026-07-14 nas UTRs IEC 60870-5-101; UTR506 e UTR506-1 usam IEC 60870-5-104 e mantem o Link historico (1 e 48, como na versao Java), com observacao abaixo da tabela |

Os dados ficam em `bitbyte_data.py`. Ao alterar uma tabela, cite a fonte aqui e atualize o teste correspondente.
Para gerar de novo `data/rtu_channel_rows.csv` a partir do extrato da base e de `data/rtu_rows.csv`:

```bash
uv run --no-project python tools/gen_rtu_channel_table.py
```

Depois copie as linhas novas para `RTU_CHANNEL_DATA` em `bitbyte_data.py` (o teste falha se as duas copias
divergirem). O script e identico nos tres repos.

## Gerar o build e limpar

Guia completo (comandos, produtos, pastas, limpeza, release): `README-BUILD.txt`. Resumo:

| Comando (na raiz, arvore commitada) | Host | Produtos |
| --- | --- | --- |
| `.\build_w11_amd64.ps1` | Windows 11 amd64 | `dist\w11\amd64\`: `.exe` unico, `.zip` e `-installer.exe` |
| `.\build_w11_arm64.ps1` | Windows 11 arm64 | `dist\w11\arm64\`: os mesmos |
| `pwsh -NoProfile -File .\build_debian_amd64_wsl.ps1` | Windows com WSL (Debian) | `dist\debian\amd64\`: `.run`, `.zip`, `.deb` (build num clone em `~/src/` do Linux, copia conferida por sha256) |
| `./build_debian_amd64.sh` / `./build_debian_arm64.sh` | Debian 13 | `dist/debian/<arch>/`: `.run`, `.zip`, `.deb` |
| `./build_arch_amd64.sh` / `./build_arch_arm64.sh` | Arch/Artix | `dist/arch/<arch>/`: `.run`, `.zip`, `.tar.zst` |
| `./build_macos_arm64.sh` / `./build_macos_amd64.sh` | macOS | `dist/macos/<arch>/`: `.app`, `.zip`, `.dmg` |
| `.\clean.ps1` / `./clean.sh` | qualquer | apaga intermediarios (`build\`, `build.stage.*\`, `dist\.stage\`, caches); `-Dist` / `--dist` apaga tambem `dist\` |

Cada atalho confere o host, baixa as ferramentas fixadas em `tools/versions.env` para `.tools/` (SHA-256
conferido), recusa arvore com alteracoes nao commitadas, imprime `Source: <tag>-<n>-g<commit>`, roda o `pytest` e
so no fim troca `dist/<os>/<arch>/`. Qualquer falha sai com codigo diferente de zero e mantem os produtos
anteriores. Sem build cruzado: cada produto e gerado no proprio sistema. No WSL, os scripts Linux recusam a pasta
do Windows (`/mnt/c/...`); use o `build_debian_amd64_wsl.ps1` ou um clone em `~/src/`.

Executar do fonte: `uv run python SCADA_NMR5_tool.py` (o `Sobre` mostra "build dev").

## Ferramentas e versoes

`tools/versions.env` e o manifesto unico das versoes de ferramentas que o build
e o CI usam (uv, CPython de build, CPython minimo, imagens de CI). Os atalhos da
raiz leem esse arquivo; `tests/test_version.py` falha se este README, os
workflows ou os pipelines divergirem dele. `uv.lock` fixa as versoes exatas e os
hashes dos pacotes Python; `pyproject.toml` define as faixas aceitas.

| Ferramenta | Versao | Uso | Onde esta fixada | Como atualizar |
| --- | --- | --- | --- | --- |
| Windows 11 | amd64 e arm64 | Build e uso do `.exe` | Host de build, sem pin | Atualizacao do sistema |
| Debian | 13 (trixie), WSL2 distro `Debian` | Build do binario, zip e `.deb` | Host de build, sem pin | `apt full-upgrade`; refazer a medicao do `Depends` |
| Python de build | `3.15.2` (CPython gerenciado pelo uv, igual em Windows e Debian) | Interpretador embutido em todos os produtos | `tools/versions.env` (`PYTHON_BUILD_VERSION`), `.github/workflows/ci.yml` | Alterar o manifesto e o `python-version` do CI; rodar o atalho e os testes |
| Python minimo | `3.13` | Executar do fonte (o CI testa so o Python de build) | `tools/versions.env` (`PYTHON_MIN_VERSION`), `pyproject.toml:7` | Alterar os dois pontos e rodar `uv lock` |
| Python instalador Windows | 3.13.17 | Executar do fonte sem `uv` | `runtimes/README.md` | Baixar nova versao em python.org e conferir o SHA-256 |
| uv | `0.13.8` (baixado pelos atalhos para `.tools/`, SHA-256 conferido) | Ambiente, lock, download do CPython e execucao | `tools/versions.env` (`UV_VERSION`, `UV_URL_*`, `UV_SHA256_*`), `.github/workflows/ci.yml` | Alterar versao, URLs e SHA-256 (arquivos `.sha256` da release) no manifesto e a versao no workflow |
| PyQt6 | 6.12.0 (Qt 6.12.0) | Interface grafica | `pyproject.toml:9`, `uv.lock` | `uv lock --upgrade-package pyqt6` |
| PyInstaller | 6.22.3 | Pasta do app de todos os produtos (`.exe`, `.run`, zip, `.deb`, `.app`) | `pyproject.toml:15`, `uv.lock` | `uv lock --upgrade-package pyinstaller` |
| Nuitka | 4.3.5 | Build opcional `build_python_nuitka_*` | `pyproject.toml:14`, `uv.lock` | `uv lock --upgrade-package nuitka` |
| pytest | 9.2.0 | Testes | `pyproject.toml:16`, `uv.lock` | `uv lock --upgrade-package pytest` |
| ruff | 0.17.5 | Lint | `pyproject.toml:17`, `uv.lock` | `uv lock --upgrade-package ruff` |
| ty | 0.0.104 | Checagem de tipos | `pyproject.toml:18`, `uv.lock` | `uv lock --upgrade-package ty` |
| CMake | 3.31.6 (apt do Debian 13) | Gera os `.zip` em Linux (`cmake -E tar`) | Sem pin | `apt upgrade cmake` |
| dpkg-deb | dpkg do Debian 13 | Gera o `.deb` | Sem pin | `apt upgrade dpkg` |
| NSIS | `3.12` (zip oficial, baixado pelo atalho Windows para `.tools\nsis-3.12\`) | Gera o instalador Windows (`makensis`) no build local | `tools/versions.env` (`NSIS_VERSION`, `NSIS_URL`, `NSIS_SHA256`) | Alterar versao, URL e SHA-256 no manifesto |
| MSVC Build Tools | 2022, toolset v143 | Somente Nuitka em Windows | Sem pin | Visual Studio Installer |
| gcc | `build-essential` do Debian 13 | Somente Nuitka em Linux | Sem pin | `apt upgrade build-essential` |
| GitHub Actions runner | `ubuntu-26.04` | CI Python e Secret Scan | `tools/versions.env` (`CI_RUNNER_IMAGE`), `.github/workflows/ci.yml`, `.github/workflows/secret_scan.yml` | Alterar o manifesto e os dois workflows |
| actions/checkout | v7.0.1 `3d3c42e5aac5ba805825da76410c181273ba90b1` | CI e Secret Scan | `.github/workflows/ci.yml`, `.github/workflows/secret_scan.yml` | Trocar SHA e comentario da tag |
| astral-sh/setup-uv | v10.3.3 `68559e99cc807c1eb7e9238fd43a15bba460eec2` | CI | `.github/workflows/ci.yml` | Trocar SHA e comentario da tag |
| step-security/harden-runner | v2.22.4 `1d88384fd173af6ecb012dfd0264a306b711241a` | Secret Scan | `.github/workflows/secret_scan.yml:21` | Trocar SHA e comentario da tag |
| Imagem Python GitLab/Bitbucket | `ghcr.io/astral-sh/uv:0.13.8-python3.13-trixie-slim@sha256:9a9f205ad2f9aaf63597afef4042c455392f9253937028264b98226e91c09518` | Pipelines espelho, ver "CI" | `tools/versions.env` (`CI_UV_IMAGE`), `.gitlab-ci.yml:17`, `bitbucket-pipelines.yml:10` | Alterar o manifesto e os dois pipelines |

Depois de qualquer `uv lock`, rode `uv sync` e a secao "Validacao".

### CI

Builds e pacotes sao gerados LOCALMENTE. O GitHub Actions so roda verificacoes leves:
`.github/workflows/ci.yml` (ruff, ty e pytest em Linux, uma versao de Python),
`.github/workflows/publication_check.yml` (autoria, segredos e caminhos pessoais) e
`.github/workflows/secret_scan.yml`. Nenhum workflow gera pacote. O repo so aceita actions do GitHub, de criadores
verificados ou de SHAs listados, sempre fixadas por SHA completo. O repositorio tem espelho no GitLab
(`nmr5_rtu_bitbyte_python`); `.gitlab-ci.yml` e `bitbucket-pipelines.yml` repetem o gate Python do GitHub com a
mesma imagem e os mesmos comandos, e nao foram validados depois da ultima alteracao.

## Runtimes

A pasta `runtimes/` guarda instaladores para quem precisa executar a partir do
codigo fonte. Detalhes, URLs, SHA-256 e licenca em `runtimes/README.md`.

- `runtimes/windows-amd64/python-3.13.17-amd64.exe` e
  `runtimes/windows-arm64/python-3.13.17-arm64.exe`: instalador oficial do
  Python (python.org). Necessario apenas para rodar `SCADA_NMR5_tool.py` do
  fonte. O `.exe` e o `.zip` de `dist/` nao precisam dele.
- Debian: os runtimes sao pacotes `apt`. O `.deb` declara tudo em `Depends`.
  Para o `.run` ou o `.zip`, em um Debian sem ambiente grafico
  instalado:

```bash
sudo apt install libegl1 libgl1 libxcb1 libwayland-client0 libwayland-cursor0 libwayland-egl1
```

- Nenhum arquivo acima de 90 MB; nada precisa de link externo.

## Requisitos para desenvolver

- Python `>=3.13` (o build usa o CPython fixado em `tools/versions.env`, baixado pelo `uv`)
- `uv` (os atalhos de build baixam o seu; para uso manual: `winget install -e --id astral-sh.uv` no Windows,
  `curl -LsSf https://astral.sh/uv/install.sh | sh` no Linux, `brew install uv` no macOS)
- Git
- Debian: `sudo apt install cmake dpkg-dev` (empacotamento); Nuitka opcional: `build-essential patchelf ccache`
- Windows, so para Nuitka: Visual Studio 2022 Build Tools com MSVC v143 e Windows SDK

```bash
uv sync
uv run python SCADA_NMR5_tool.py
```

Scripts variantes (so build, sem bootstrap nem testes; inclusive Nuitka) ficam em `scripts/python/`; produtos de
release saem sempre dos atalhos da raiz. Os produtos Nuitka ficam em `dist/<os>/<arch>/nuitka/`; no macOS o Nuitka
nao faz build standalone de PyQt6.

## Validacao

```bash
uv run python -m py_compile SCADA_NMR5_tool.py bitbyte_logic.py bitbyte_data.py analog_logic.py table_copy.py display_mode.py
uv run ruff check .
uv run ty check .
QT_QPA_PLATFORM=offscreen uv run pytest tests
```

`tests/test_ui_smoke.py` abre a janela em modo offscreen (menus, temas e contraste, calculos, tabelas, copiar,
pesquisa). Os mesmos comandos rodam no GitHub Actions (`.github/workflows/ci.yml`).

## Versao

Versao atual do pacote: `1.6.0`

A versao fica definida somente em `pyproject.toml`. `APP_VERSION` em
`SCADA_NMR5_tool.py` e a linha acima devem repetir o mesmo valor;
`tests/test_version.py` falha se algum deles divergir. Historico em `CHANGELOG.md`.

## Arquivos principais

- `SCADA_NMR5_tool.py`: janela PyQt6 (menus, temas, painel de calculo, tabelas).
- `bitbyte_logic.py`: regras e textos do conversor BITBYT/PNTNO (SDRM Secao 21), iguais nos 5 apps.
- `analog_logic.py`: calculadora analogica Raw Counts BIAS/SCALE (base: `indicador_v1.12.py` do repo
  `RawCountsBIASscale`).
- `bitbyte_data.py`: tabelas de UTRs, canais/protocolos e cabos; leitura do CSV externo.
- `table_copy.py`: copiar valor/linha e filtro de pesquisa, comuns a todas as tabelas.
- `display_mode.py`: modo de exibicao no Linux (X11 primeiro, Wayland como reserva) e o texto do aviso.
- `style.qss`: folha de estilo base da janela; cada tema troca as cores por cima dela.
- `data/*.csv`: as tabelas em CSV (modelo do CSV externo; iguais as copias em `bitbyte_data.py` e aos CSV da
  versao C++).
- `tests/`: testes (`pytest`); `test_version.py` confere versao, nomes e manifesto de ferramentas.
- `scripts/python/`: scripts de build; `tools/sfx/`: launcher do arquivo unico (igual nos tres repos);
  `tools/versions.env`: versoes fixadas.
- `runtimes/`: instaladores de runtime; `assets/`: icones; `docs/`: fontes dos dados.
- `historico_codigo/`: versoes antigas preservadas, fora do caminho funcional.

## Repos relacionados

- Java (origem das regras BITBYT/PNTNO e das tabelas): <https://github.com/mauriciomenon/NMR5_RTU_BitByte_Java>
- C++/Qt QML: <https://github.com/mauriciomenon/NMR5_RTU_BitByte_Cpp>
- Web: <https://github.com/mauriciomenon/NMR5_RTU_BitByte_Web>
- Rust: <https://github.com/mauriciomenon/NMR5_RTU_BitByte_Rust>
- Calculadora analogica original: <https://github.com/mauriciomenon/RawCountsBIASscale>

## Licenca

Licenca: GPL v2 ou posterior (`GPL-2.0-or-later`, texto em `LICENSE`).
Os componentes de terceiros dentro dos produtos (Python, Qt, PyQt6) mantem as licencas deles.
