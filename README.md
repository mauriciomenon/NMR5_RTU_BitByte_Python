# NMR5 RTU BitByte (Python)

Ferramenta de mesa para o SCADA NMR5: converte pontos entre BITBYTE (endereco IEC) e PNTNO (ponto NM), calcula pontos analogicos
(BIAS/SCALE, INT16/HEX16) e consulta as tabelas de localizacao das UTRs, de canais e protocolos e de
codigo e cores dos cabos. Versao Python/PyQt6; as versoes Java (`NMR5_RTU_BitByte_Java`, a origem) e C++
(`NMR5_RTU_BitByte_Cpp`) fazem as mesmas contas e mostram as mesmas tabelas, e podem ficar instaladas juntas. As
versoes Web (`NMR5_RTU_BitByte_Web`) e Rust (`NMR5_RTU_BitByte_Rust`) fazem as mesmas contas.

## Build rapido

Na raiz do repo, com tudo commitado (com alteracao nao commitada o comando para e lista os arquivos). Um comando
por sistema: confere as ferramentas, roda os testes, gera os pacotes e so no fim troca a pasta de produtos.

| Sistema | Comando | Produtos | Ultima conferencia |
|---|---|---|---|
| Windows 11 amd64 | `pwsh -NoProfile -File .\build_w11_amd64.ps1` | `dist\w11\amd64\`: `.exe` unico, `.zip`, instalador | 2026-11-26, 1 min 51 s |
| Windows 11 arm64 | `pwsh -NoProfile -File .\build_w11_arm64.ps1` | `dist\w11\arm64\` | so em maquina arm64 |
| Debian 13 amd64 (do Windows, via WSL) | `pwsh -NoProfile -File .\build_debian_amd64_wsl.ps1` | `dist\debian\amd64\`: `.deb`, `.run`, `.zip` | 2026-11-18 (1.6.0) |
| Debian 13 amd64 / arm64 | `./build_debian_amd64.sh` / `./build_debian_arm64.sh` | `dist/debian/<arch>/` | amd64 2026-11-18 |
| macOS arm64 / amd64 | `./build_macos_arm64.sh` / `./build_macos_amd64.sh` | `dist/macos/<arch>/` | nao testado (sem Mac) |
| Arch amd64 / arm64 | `./build_arch_amd64.sh` / `./build_arch_arm64.sh` | `dist/arch/<arch>/` | nao testado |

Limpar: `pwsh -NoProfile -File .\clean.ps1`. Ferramentas, codigos de saida e o que cada pacote leva:
`README-BUILD.txt`.

## Baixar

Pagina de downloads: <https://github.com/mauriciomenon/NMR5_RTU_BitByte_Python/releases/latest>

Nenhum arquivo precisa de Python, Qt ou outro runtime instalado: tudo vai dentro do arquivo. Os arquivos nao sao
assinados; no Windows, se o SmartScreen avisar, use `Mais informacoes > Executar assim mesmo`.

### Qual arquivo escolher

| Sistema | Arquivo | Para quem | Como usar |
| --- | --- | --- | --- |
| Windows 11 x64 | `nmr5-rtu-bitbyte-python-<versao>-w11-amd64.exe` | Recomendado: um arquivo so, sem instalar e sem administrador | Duplo clique. A primeira execucao demora uns 20 s (extrai o app para `%LOCALAPPDATA%\NMR5_RTU_cache\`); as seguintes abrem direto. Pode ficar em qualquer pasta, inclusive com espaco ou acento no nome. |
| Windows 11 x64 | `nmr5-rtu-bitbyte-python-<versao>-w11-amd64.zip` | Quem prefere uma pasta | Extrair e abrir `nmr5-rtu-bitbyte-python\nmr5-rtu-bitbyte-python.exe`. Sem administrador. |
| Windows 11 x64 | `nmr5-rtu-bitbyte-python-<versao>-w11-amd64-installer.exe` | Quem quer atalho no menu Iniciar e desinstalador | Pede administrador. Instala em `C:\Program Files\NMR5 RTU BitByte (Python)\` e cria o atalho `NMR5 RTU BitByte (Python)`. Uma versao anterior e atualizada no mesmo lugar (feche o programa antes). Desinstalar em `Configuracoes > Aplicativos`. |
| Debian 13 amd64 | `nmr5-rtu-bitbyte-python-<versao>-debian-amd64.deb` | Recomendado no Debian/Ubuntu | `sudo apt install ./nmr5-rtu-bitbyte-python-<versao>-debian-amd64.deb`; depois o menu de aplicativos ou o comando `nmr5-rtu-bitbyte-python`. Substitui o pacote antigo `nmr5-rtu-pyqt`. |
| Debian 13 amd64 | `nmr5-rtu-bitbyte-python-<versao>-debian-amd64.run` | Um arquivo so, sem instalar | `chmod +x` e executar. Extrai uma vez para `~/.cache/nmr5_rtu/`. Precisa das bibliotecas graficas do sistema (ver "Runtimes"). |
| Debian 13 amd64 | `nmr5-rtu-bitbyte-python-<versao>-debian-amd64.zip` | Pasta do app | Extrair e executar `./nmr5-rtu-bitbyte-python`. Mesmas bibliotecas do `.run`. |

Builds para Windows arm64, Debian arm64, Arch/Artix e macOS existem nos scripts do repo (secao "Gerar o build"),
mas so sao publicados quando gerados na propria maquina; a release atual traz os arquivos da tabela acima.

## Como usar

A janela tem cinco abas: `Pontos Analogicos`, `Pontos Digitais`, `Localizacao das UTRs`, `Canais e Protocolos` e
`Cabos` (`Ctrl+1` a `Ctrl+5`, ou o menu `Exibir`). Na tela os textos tem acentos. Com a janela maximizada o
conteudo para em 1240 px de largura e fica centralizado.

### Pontos Analogicos (calculadora BIAS/SCALE)

1. `Transdutor`: `0-20 mA` ou `4-20 mA`. `Faixa`: `Unipolar` ou `Bipolar`. Bipolar e sempre o tipo 0-20 mA em
   -20..+20 mA (escolher Bipolar marca `0-20 mA`; escolher `4-20 mA` volta para Unipolar); o valor minimo e o de
   -20 mA, BIAS o de 0 mA e INT16 vai de -32768 a 32767.
2. `Escala (UTR → SCADA)`: `Valor de ENG minimo`, `Valor de ENG maximo`, `BIAS` e `SCALE` (ENG = unidades de
   engenharia). Digitar minimo e maximo calcula BIAS e SCALE; digitar BIAS e SCALE, como lidos do banco, devolve
   minimo e maximo (4-20 mA: min = (4 x BIAS + SCALE) / 5; 0-20 mA: min = BIAS; Bipolar: min = 2 x BIAS - SCALE;
   max = SCALE).
3. `Valor`: `Valor de ENG`, `Corrente (mA)`, `INT16` (-32768 a 32767) e `HEX16` (0x0000 a 0xffff, com ou sem
   `0x`). Qualquer um dos quatro recalcula os outros tres.
4. Cada campo editado recalcula o resto enquanto se digita, sem apagar o que foi digitado e sem janelas de
   erro. A linha abaixo dos campos mostra "Dentro da escala", "Fora da escala (4-20 mA Unipolar)" ou o motivo de
   um numero invalido ("Valor de ENG invalido.", "Corrente (mA) invalida.", "INT16 fora de -32768 a 32767.",
   "HEX16 fora de 0x0000 a 0xffff.", "Minimo igual ao maximo.", "BIAS igual a SCALE.", "Valor de ENG maximo fora de
   -1000000000 a 1000000000."). Com a escala invalida nao ha tabela nem grafico. Aceita virgula ou ponto
   decimal.
5. Grafico pequeno, ao lado dos campos: a reta do SCADA com os 5 pontos da tabela e o valor calculado, sempre
   atualizado. Embaixo dele, "BIAS: -25   SCALE: 100   (16383, 37.4981)" (INT16 e Valor de ENG calculados).
6. `Tabela`: os pontos 0%, 25%, 50%, 75% e 100% da faixa com Valor de ENG, Corrente (mA), INT16, HEX16 e SCADA (o
   que o SCADA le para aquele INT16), com ate 4 casas decimais. A linha `Atual` e o valor calculado, em negrito,
   na ordem do INT16; quando ele cai num dos cinco pontos a linha vira `Atual (50%)`.
7. `Grafico` (ou `Exibir > Grafico da escala`, `Ctrl+G`): janela com o grafico grande, a faixa, minimo, maximo,
   BIAS, SCALE e o valor calculado (INT16, HEX16 e SCADA). O ponto vermelho pode ser arrastado sobre a reta: anda
   contagem a contagem e atualiza os campos, a tabela e os dois graficos.

INT16 = parte inteira de (corrente / 20) x 32767 (sem arredondar, igual as versoes Java e C++); em Bipolar o lado
negativo usa x 32768 arredondado para zero, como a planilha original. Fora da escala: corrente fora da faixa do
transdutor, ou INT16 digitado fora das contagens da faixa (6553 a 32767 em 4-20 mA, 0 a 32767 em 0-20 mA). Fora de 16
bits o HEX16 mostra `--`.

BIAS e SCALE sao os valores do SCADA NMR5 (tabela RANGER_SOANLG): `eng = BIAS + (SCALE - BIAS) x INT16 / 32767`.
BIAS e o valor de engenharia em INT16 = 0 e SCALE o valor em INT16 = 32767 (fundo de escala, nao a inclinacao).
Exemplo: 4-20 mA, 0..100 -> BIAS -25, SCALE 100. O SCALE e o proprio valor maximo, exato mesmo com faixas extremas
(4-20 mA, -1e16..0.1 -> SCALE 0.1).

### Pontos Digitais (conversor BITBYTE/PNTNO)

Uma linha por sentido: `BITBYTE → PNTNO` (o numero digitado e o BITBYTE, o endereco IEC) e `PNTNO → BITBYTE` (o
numero digitado e o PNTNO, o ponto NM). Digite o numero e clique em `Converter` (ou Enter); o resultado aparece no
campo ao lado e pode ser selecionado e copiado. A unica mensagem e "Entrada invalida.", ao lado do resultado, para
texto, numero negativo ou fora das faixas. Na tela o campo se chama BITBYTE; a coluna do banco e BITBYT.

Regra da Secao 21 do SDRM (IEC-870-5 nao balanceado). Vale para as UTRs padrao. Nao vale para SEMD1, SEMD3, SEMD4, CAG60 e UTRCLP (numeracao propria: consultar o banco), nem para UTRs pseudo (CCR*, UTRRTC*, UTRDTS*, UTRCMD, UTRDUP, UTRIDB, UTRIBCAL, AGC*, STAUTR: BITBYT = 0). Nas UTRs CD01, ECCANDE (em parte), 765kV-P e 765kV-A os pontos 4WAY usam PNTNO = 4096 + 2 x (BITBYT - 25000). Na faixa de pseudoponto, SEMD1, SEMD3 e SEMD4 tem pontos reais com BITBYT preenchido: so o banco responde. No fim da aba, `Referencia` traz a fonte e a lista das excecoes.

`Faixas definidas`, com d = BITBYTE - S_F (S_F e o inicio da faixa do bloco) e div/mod = quociente e resto da
divisao inteira:

| Tipo | S_F | BITBYTE | PNTNO | Equacao |
| --- | --- | --- | --- | --- |
| Analogico | | 0-2047 | 0-2047 | PNTNO = BITBYTE |
| 2WAY sem timestamp | 10000 | 10000-11023 | 0-2046 | PNTNO = 2·d |
| 2WAY com timestamp | 15000 | 15000-16023 | 2048-4094 | PNTNO = 2048 + 2·d |
| 4WAY sem timestamp | 20000 | 20000-20255 | 4096-4599 | PNTNO = 4096 + 16·(d div 8) + (d mod 8) |
| 4WAY com timestamp | 25000 | 25000-25255 | 4608-5111 | PNTNO = 4608 + 16·(d div 8) + (d mod 8) |
| LACH sem timestamp | 33000 | 33000-33255 | 5120-5623 | PNTNO = 5120 + 16·(d div 8) + (d mod 8) |
| LACH com timestamp | 36000 | 36000-36255 | 5632-6135 | PNTNO = 5632 + 16·(d div 8) + (d mod 8) |
| Pseudoponto | | - | 7000-8192 | PNTNO → BITBYTE e 0 |

Com/sem timestamp: nome do bloco no SDRM (o SOETYP do ponto esta no banco). Na volta (PNTNO → BITBYTE), PNTNO
impar em 0-4095 e os restos 8 a 15 de cada grupo de 16 dos blocos 4WAY e LACH nao existem ("Entrada invalida.");
PNTNO 0-2046 par e lido como 2WAY sem timestamp.

### Tabelas e busca

- `Localizacao das UTRs` (66 linhas: 64 UTRs, `SEMD1` e `SEMD3`): UTR, SOM, Logic, Link, localizacao, unidade,
  cota e eixo. O SOM tem tres digitos em cada numero (A001R001).
- `Canais e Protocolos`: canal, canal alternativo, endereco no canal, protocolo, tipo do canal e baud de cada UTR.
  IP e porta das UTRs IEC 60870-5-104 (UTR506 e UTR506-1, marcadas com `*`) aparecem na dica da linha e em
  `Copiar IP e porta` do clique direito.
- `Cabos`, `Codigo e Cores dos Cabos de UTRs (6006-DC-7199-E R1)`: um quadradinho da cor ao lado de cada nome; as
  linhas Laranja e Violeta sao grupos, e um clique na linha (ou Enter/Espaco nela) abre e fecha os 9 condutores.
- As linhas ficam na ordem dos dados; clique no titulo de uma coluna para ordenar (numeros em ordem numerica).
  As colunas tem a mesma largura e nenhuma fica cortada.
- Busca: so a aba `Localizacao das UTRs` tem o campo `Buscar na tabela`, que filtra a tabela enquanto se digita,
  por qualquer coluna, sem diferenciar maiusculas nem acentos (`forca` acha `Casa de Força`). Aparece "Filtro
  ativo"; o `x` do campo limpa. `Ir` (ou Enter) tambem seleciona as celulas encontradas.
- Copiar, como no app Rust: clique direito numa celula > `Copiar valor`, `Copiar linha` ou `Copiar tabela`
  (cabecalho e linhas na tela); clique direito no cabecalho > `Copiar cabecalho` ou `Copiar tabela`. Duplo clique
  copia a celula. Os valores vao separados por TAB (colam no Excel uma coluna por valor). Vale tambem para a tabela
  da calculadora e a das faixas.

### Menus

- `Arquivo > Limpar filtros/calculos`: limpa o conversor, a calculadora (volta a 4-20 mA, 0..100, valor 0), as
  buscas e as selecoes. `Arquivo > Sair` (`Ctrl+Q`).
- `Editar`, como no app Rust: `Copiar` (`Ctrl+C`: o texto do campo em foco, senao as celulas selecionadas, ou a
  tabela inteira depois de `Selecionar tudo`), `Copiar tabela` (`Ctrl+Shift+C`, a tabela da aba aberta) e
  `Selecionar tudo` (`Ctrl+A`: o texto do campo em foco, senao a tabela da aba).
- `Exibir`: as cinco abas (`Ctrl+1` a `Ctrl+5`) e `Grafico da escala` (`Ctrl+G`).
- `Configuracoes > Tema`: Gruvbox, Escuro, Claro, Cinza, Azul e Dracula (mesmos nomes nas versoes Java e
  C++) e Rust (as cores do app Rust, padrao da primeira execucao). O tema fica gravado em `%APPDATA%\NMR5\nmr5-rtu-bitbyte-python.ini` (Windows) ou
  `~/.config/NMR5/nmr5-rtu-bitbyte-python.ini` (Linux) e volta na proxima vez. O quadradinho colorido a direita
  das abas tambem troca o tema.
- `Ajuda > Guia NMR5` (`F1`): janela propria, nao modal (minimizar, maximizar, fechar), com o guia de pontos
  analogicos e digitais do SCADA NMR5 (mesmo texto nos 5 apps, pasta `guia/`). A janela principal continua usavel;
  abrir de novo traz a mesma janela para frente. `Ajuda > Guia no navegador`, ou o botao `Abrir no navegador` no
  alto da janela do guia, abre o mesmo guia no navegador padrao.
- `Ajuda > Sobre`: como no app Rust, nome, versao, commit e data do build ("dev" fora do build oficial), funcao,
  versoes de Python/PyQt6/Qt, autor, licenca e, em `Codigo`, os links clicaveis do GitHub e do GitLab. O titulo da
  janela principal e curto (`NMR5 RTU BitByte 2.0.1 - Python`); as outras terminam em `- NMR5 RTU BitByte`
  (`Sobre - NMR5 RTU BitByte`). O nome do pacote e da pasta de instalacao continua `NMR5 RTU BitByte (Python)`.

### Tabelas

As tabelas de UTRs, canais/protocolos e cabos sao os arquivos de `data/` embutidos no app, como no app Rust:
uma fonte so, sem copia no codigo e sem arquivo lido de outra pasta.

## Linux: X11 e Wayland

O programa abre em X11 sempre que houver servidor X (`DISPLAY`), inclusive num desktop Wayland (via XWayland).
Sem servidor X, ou sem uma biblioteca X11 que o pacote nao leva, usa Wayland como reserva e mostra na abertura o
aviso "Modo de exibição" com a causa e o comando de instalacao da distro (o mesmo texto vai para o terminal). Sem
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
| `.exe` unico 2.0.0 | Windows 11 Pro 10.0.26300 amd64 | 2026-11-26 | Build oficial bf11804 com os 100 testes passando. Capturas nativas por PrintWindow (cliente 1060 x 760) nos 7 temas com `Editar`, `Configurações > Tema` e o clique direito abertos, e de `Sobre`, aviso "Modo de exibição", `Gráfico da escala`, `Guia NMR5` e `Cabos`. Uma copia do app sem `Qt6Core.dll` grava o `ImportError` no log de erro |
| Testes automatizados 2.0.1 | Windows 11 | 2026-12-25 | 108 testes `pytest`: conversor com os vetores 6.2/6.3 e a ida e volta dos 3072 enderecos, gramatica dos campos, BIAS/SCALE contra o SCADA NMR5 e a planilha original, tabela da calculadora, CSV de canais contra o extrato do banco (`RANGER_SORTU` + `RANGER_SOPCP`), Logic e Link contra `RANGER_SORTU`, cabos contra o documento 6006-DC-7199-E, busca, copia, temas e contraste, log de erro, interface offscreen |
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

- Produtos sem assinatura digital (Windows sem Authenticode, macOS sem notarizacao).
- A data do build no `Sobre` e a data UTC (um build feito a noite no Brasil pode mostrar o dia seguinte).
- Desinstalar nao apaga o arquivo do tema (`%APPDATA%\NMR5\`) nem o cache do `.exe` unico
  (`%LOCALAPPDATA%\NMR5_RTU_cache\`); podem ser apagados a mao.

## Origem dos dados

| Tabela | Fonte | Verificacao |
|---|---|---|
| Codigo e cores dos cabos de UTRs | Documento Itaipu `6006-DC-7199-E R1`, "Tabla de correspondencia para diagramas de interconexiones - cables para TADMIC y SCADA", copia em `docs/6006-DC-7199-E_R1.pdf` | `tests/test_cable_table.py` fixa as linhas agrupadas do documento; em 2026-11-13 o fio do grupo II Laranja foi corrigido de 61-99 para 61-69 |
| Canais e Protocolos | Banco do SCADA NMR5, `RANGER_SORTU` + `RANGER_SOPCP` (extrato em `docs/banco_scada/`) | `data/rtu_channel_rows.csv` e gerado por `tools/gen_rtu_channel_table.py`; `tests/test_rtu_tables.py` compara as 66 linhas com a juncao do extrato (`rows_from_db` do mesmo script) |
| Localizacao das UTRs | Configuracao do SCADA NMR5 (UTRs e seus canais/enlaces de comunicacao); nao ha documento publicado | Logic = `RTUNUM` e Link = `PHYADD` do extrato `RANGER_SORTU`, conferidos por `tests/test_rtu_tables.py`; UTR506 e UTR506-1 usam IEC 60870-5-104 e mantem o Link historico (1 e 48, como na versao Java), com observacao abaixo da tabela de Canais e Protocolos |

Os dados ficam em `data/*.csv` (lidos por `data.py`). Ao alterar uma tabela, cite a fonte aqui e atualize o teste
correspondente.
Para gerar de novo `data/rtu_channel_rows.csv` a partir do extrato da base e de `data/rtu_rows.csv`:

```bash
uv run --no-project python tools/gen_rtu_channel_table.py
```
O app le `data/rtu_channel_rows.csv` direto (embutido no pacote): nao ha copia das linhas no codigo.
O teste usa a mesma juncao do script (`rows_from_db`): uma edicao a mao do CSV ou um extrato novo sem gerar de novo
falha no teste.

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
raiz leem esse arquivo; `tests/test_version.py` falha se este README ou os
workflows divergirem dele. `uv.lock` fixa as versoes exatas e os
hashes dos pacotes Python; `pyproject.toml` define as faixas aceitas.

| Ferramenta | Versao | Uso | Onde esta fixada | Como atualizar |
| --- | --- | --- | --- | --- |
| Windows 11 | amd64 e arm64 | Build e uso do `.exe` | Host de build, sem pin | Atualizacao do sistema |
| Debian | 13 (trixie), WSL2 distro `Debian` | Build do binario, zip e `.deb` | Host de build, sem pin | `apt full-upgrade`; refazer a medicao do `Depends` |
| Python de build | `3.15.2` (CPython gerenciado pelo uv, igual em Windows e Debian) | Interpretador embutido em todos os produtos | `tools/versions.env` (`PYTHON_BUILD_VERSION`), `.github/workflows/ci.yml` | Alterar o manifesto e o `python-version` do CI; rodar o atalho e os testes |
| Python minimo | `3.13` | Executar do fonte (o CI testa so o Python de build) | `tools/versions.env` (`PYTHON_MIN_VERSION`), `pyproject.toml:7` | Alterar os dois pontos e rodar `uv lock` |
| uv | `0.13.8` (baixado pelos atalhos para `.tools/`, SHA-256 conferido) | Ambiente, lock, download do CPython e execucao | `tools/versions.env` (`UV_VERSION`, `UV_URL_*`, `UV_SHA256_*`), `.github/workflows/ci.yml` | Alterar versao, URLs e SHA-256 (arquivos `.sha256` da release) no manifesto e a versao no workflow |
| PyQt6 | 6.12.0 (Qt 6.12.0) | Interface grafica | `pyproject.toml:9`, `uv.lock` | `uv lock --upgrade-package pyqt6` |
| PyInstaller | 6.22.3 | Pasta do app de todos os produtos (`.exe`, `.run`, zip, `.deb`, `.app`) | `pyproject.toml:14`, `uv.lock` | `uv lock --upgrade-package pyinstaller` |
| pytest | 9.2.0 | Testes | `pyproject.toml:15`, `uv.lock` | `uv lock --upgrade-package pytest` |
| ruff | 0.17.5 | Lint | `pyproject.toml:16`, `uv.lock` | `uv lock --upgrade-package ruff` |
| ty | 0.0.104 | Checagem de tipos | `pyproject.toml:17`, `uv.lock` | `uv lock --upgrade-package ty` |
| CMake | 3.31.6 (apt do Debian 13) | Gera os `.zip` em Linux (`cmake -E tar`) | Sem pin | `apt upgrade cmake` |
| dpkg-deb | dpkg do Debian 13 | Gera o `.deb` | Sem pin | `apt upgrade dpkg` |
| NSIS | `3.12` (zip oficial, baixado pelo atalho Windows para `.tools\nsis-3.12\`) | Gera o instalador Windows (`makensis`) no build local | `tools/versions.env` (`NSIS_VERSION`, `NSIS_URL`, `NSIS_SHA256`) | Alterar versao, URL e SHA-256 no manifesto |
| GitHub Actions runner | `ubuntu-26.04` | CI Python e Secret Scan | `tools/versions.env` (`CI_RUNNER_IMAGE`), `.github/workflows/ci.yml`, `.github/workflows/secret_scan.yml` | Alterar o manifesto e os dois workflows |
| actions/checkout | v7.0.1 `3d3c42e5aac5ba805825da76410c181273ba90b1` | CI e Secret Scan | `.github/workflows/ci.yml`, `.github/workflows/secret_scan.yml` | Trocar SHA e comentario da tag |
| astral-sh/setup-uv | v10.3.3 `68559e99cc807c1eb7e9238fd43a15bba460eec2` | CI | `.github/workflows/ci.yml` | Trocar SHA e comentario da tag |
| step-security/harden-runner | v2.22.4 `1d88384fd173af6ecb012dfd0264a306b711241a` | Secret Scan | `.github/workflows/secret_scan.yml:21` | Trocar SHA e comentario da tag |
Depois de qualquer `uv lock`, rode `uv sync` e a secao "Validacao".

### CI

Builds e pacotes sao gerados LOCALMENTE. O GitHub Actions so roda verificacoes leves:
`.github/workflows/ci.yml` (ruff, ty e pytest em Linux, uma versao de Python),
`.github/workflows/publication_check.yml` (autoria, segredos e caminhos pessoais) e
`.github/workflows/secret_scan.yml`. Nenhum workflow gera pacote. O repo so aceita actions do GitHub, de criadores
verificados ou de SHAs listados, sempre fixadas por SHA completo. O repositorio tem espelho no GitLab
(`nmr5_rtu_bitbyte_python`), sem pipeline.

## Runtimes

Os produtos do Windows nao precisam de nada instalado. No Debian os runtimes sao pacotes `apt`: o `.deb` declara
tudo em `Depends`. Para o `.run` ou o `.zip`, em um Debian sem ambiente grafico instalado:

```bash
sudo apt install libegl1 libgl1 libxcb1 libwayland-client0 libwayland-cursor0 libwayland-egl1
```

## Requisitos para desenvolver

- Python `>=3.13` (o build usa o CPython fixado em `tools/versions.env`, baixado pelo `uv`)
- `uv` (os atalhos de build baixam o seu; para uso manual: `winget install -e --id astral-sh.uv` no Windows,
  `curl -LsSf https://astral.sh/uv/install.sh | sh` no Linux, `brew install uv` no macOS)
- Git
- Debian: `sudo apt install cmake dpkg-dev` (empacotamento)

```bash
uv sync
uv run python SCADA_NMR5_tool.py
```

Scripts variantes (so build, sem bootstrap nem testes) ficam em `scripts/python/`; produtos de
release saem sempre dos atalhos da raiz.

## Validacao

```bash
uv run python -m py_compile *.py
uv run ruff check .
uv run ty check .
uv run pytest tests
```

`tests/conftest.py` poe o Qt em modo offscreen; `tests/test_ui_smoke.py` abre a janela (menus, abas, temas, calculadora, grafico, conversor,
tabelas, copiar, busca); `tests/test_theme.py` confere as paletas e o contraste dos 7 temas. Os mesmos comandos rodam no GitHub Actions (`.github/workflows/ci.yml`).

## Versao

Versao atual do pacote: `2.0.1`

A versao fica definida somente em `pyproject.toml`. `APP_VERSION` em
`app_info.py` e a linha acima devem repetir o mesmo valor;
`tests/test_version.py` falha se algum deles divergir. Historico em `CHANGELOG.md`.

## Arquivos principais

Os modulos tem os nomes dos arquivos do app Rust (`src/<nome>.rs`):

- `SCADA_NMR5_tool.py` (Rust `main.rs`): janela principal PyQt6 (menus, temas, as cinco abas, tabelas).
- `app_info.py` (Rust `lib.rs`): nome, versao, links, rotulo do build e log de erro.
- `analog.py`: calculadora analogica BIAS/SCALE (base: `indicador_v1.12.py` do repo
  `RawCountsBIASscale`).
- `bitbyte.py`: regras e textos do conversor BITBYTE/PNTNO (SDRM Secao 21), iguais nos 5 apps.
- `chart.py`: grafico da escala (o pequeno da aba e a janela grande).
- `data.py`: leitura das tabelas de `data/`, cabecalhos, cores, grupos de cabos e ordenacao das linhas.
- `display.py`: modo de exibicao no Linux (X11 primeiro, Wayland como reserva) e o texto do aviso.
- `search.py`: busca da tabela de UTRs (sem diferenca de maiusculas e acentos).
- `theme.py`: os 7 temas (paleta com os papeis do app Rust) e o tema na tela.
- `about.py`, `guide_window.py`, `notice.py`: janelas Sobre, Guia NMR5 e aviso do Linux.
- `ui.py`: funcoes de widget comuns a essas janelas e a principal (no Rust ficam em `main.rs`).
- `table_copy.py`: copiar valor, linha ou tabela, comum a todas as tabelas.
- `style.qss`: folha de estilo do app, preenchida com as cores da paleta do tema.
- `data/*.csv`: as tabelas, embutidas no app (iguais aos CSV dos apps Rust e C++).
- `tests/`: testes (`pytest`); `test_version.py` confere versao, nomes e manifesto de ferramentas.
- `scripts/python/`: scripts de build; `tools/sfx/`: launcher do arquivo unico (igual nos tres repos);
  `tools/versions.env`: versoes fixadas.
- `assets/`: icones; `docs/`: fontes dos dados.

## Repos relacionados

- Java (origem das regras BITBYT/PNTNO e das tabelas): <https://github.com/mauriciomenon/NMR5_RTU_BitByte_Java>
- C++/Qt QML: <https://github.com/mauriciomenon/NMR5_RTU_BitByte_Cpp>
- Web: <https://github.com/mauriciomenon/NMR5_RTU_BitByte_Web>
- Rust: <https://github.com/mauriciomenon/NMR5_RTU_BitByte_Rust>
- Calculadora analogica original: <https://github.com/mauriciomenon/RawCountsBIASscale>

## Licenca

Licenca: GPL v2 ou posterior (`GPL-2.0-or-later`, texto em `LICENSE`).
Os componentes de terceiros dentro dos produtos (Python, Qt, PyQt6) mantem as licencas deles.
