# NMR5 RTU BitByte (Python)

Versao Python/PyQt6 do NMR5 RTU BitByte (as outras duas sao `NMR5_RTU_BitByte_Java`, a origem, e
`NMR5_RTU_BitByte_Cpp`). O nome de cada produto diz a funcao e a linguagem. Usada para conversao
BitByte/PTNO, calculo analogico Raw Counts BIAS/SCALE e consulta de tabelas
de UTRs e cabos.

## Downloads prontos

O que executar em cada sistema. Nenhum dos produtos abaixo precisa de Python,
Qt ou outro runtime instalado: o PyInstaller embute tudo.

| Sistema | Arquivo em `dist/<os>/<arch>/` | Como usar | Runtime necessario |
| --- | --- | --- | --- |
| Windows 11 amd64/arm64 | `nmr5-rtu-bitbyte-python-<versao>-w11-<arch>-installer.exe` | Instalador NSIS: instala em `C:\Program Files\NMR5 RTU BitByte (Python)`, cria o atalho `NMR5 RTU BitByte (Python)` no menu Iniciar e o desinstalador. Remove antes a instalacao antiga `nmr5-rtu-pyqt`. | Nenhum |
| Windows 11 amd64/arm64 | `nmr5-rtu-bitbyte-python-<versao>-w11-<arch>.exe` | Duplo clique. Arquivo unico, sem janela de console. Na primeira execucao extrai o app para `%LOCALAPPDATA%\NMR5_RTU_cache\`; nas seguintes abre direto. | Nenhum |
| Windows 11 amd64/arm64 | `nmr5-rtu-bitbyte-python-<versao>-w11-<arch>.zip` | Extrair e abrir `nmr5-rtu-bitbyte-python\nmr5-rtu-bitbyte-python.exe`. | Nenhum |
| Debian 13 amd64/arm64 | `nmr5-rtu-bitbyte-python-<versao>-debian-<arch>.deb` | `sudo apt install ./nmr5-rtu-bitbyte-python-<versao>-debian-<arch>.deb`, depois o comando `nmr5-rtu-bitbyte-python` ou o menu de aplicativos. Substitui o pacote antigo `nmr5-rtu-pyqt`. | Nenhum: o `apt` instala as bibliotecas do `Depends` |
| Debian 13 amd64/arm64 | `nmr5-rtu-bitbyte-python-<versao>-debian-<arch>.run` | Arquivo unico: `chmod +x` e executar. Na primeira execucao extrai o app para `~/.cache/nmr5_rtu/`. | Bibliotecas graficas do sistema, ver "Runtimes" |
| Debian 13 amd64/arm64 | `nmr5-rtu-bitbyte-python-<versao>-debian-<arch>.zip` | Extrair e executar `./nmr5-rtu-bitbyte-python`. | Bibliotecas graficas do sistema, ver "Runtimes" |
| Arch/Artix amd64/arm64 | `nmr5-rtu-bitbyte-python-<versao>-arch-<arch>.run`, `.zip` ou `.tar.zst` | `.run`: `chmod +x` e executar. `.zip`: extrair e executar `./nmr5-rtu-bitbyte-python`. | Bibliotecas graficas do sistema (presentes em qualquer desktop) |
| macOS arm64/amd64 (x86_64) | `nmr5-rtu-bitbyte-python-<versao>-macos-<arch>.dmg` ou `.zip` | Abrir `NMR5 RTU BitByte (Python).app`. Sem assinatura Developer ID nem notarizacao: na primeira vez, botao direito e Abrir. | Nenhum |

Python so e necessario para executar a partir do codigo fonte
(`uv run python SCADA_NMR5_tool.py`). Todos os produtos carregam o
interpretador CPython, o PyQt6 e o Qt dentro do proprio arquivo; nao existe
variante "thin" neste repo. As bibliotecas graficas base de Linux (X11/Wayland,
OpenGL/EGL, fontconfig, glib, dbus) sao componentes do sistema operacional e
nao sao embutidas: o `Depends` do `.deb` lista todas, ver "Runtimes".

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
| Python minimo | `3.13` | Executar do fonte (o CI testa so o Python de build) | `tools/versions.env` (`PYTHON_MIN_VERSION`), `pyproject.toml:6` | Alterar os dois pontos e rodar `uv lock` |
| Python instalador Windows | 3.13.17 | Executar do fonte sem `uv` | `runtimes/README.md` | Baixar nova versao em python.org e conferir o SHA-256 |
| uv | `0.13.8` (baixado pelos atalhos para `.tools/`, SHA-256 conferido) | Ambiente, lock, download do CPython e execucao | `tools/versions.env` (`UV_VERSION`, `UV_URL_*`, `UV_SHA256_*`), `.github/workflows/ci.yml` | Alterar versao, URLs e SHA-256 (arquivos `.sha256` da release) no manifesto e a versao no workflow |
| PyQt6 | 6.12.0 (Qt 6.12.0) | Interface grafica | `pyproject.toml:8`, `uv.lock` | `uv lock --upgrade-package pyqt6` |
| PyInstaller | 6.22.3 | Pasta do app de todos os produtos (`.exe`, `.run`, zip, `.deb`, `.app`) | `pyproject.toml:14`, `uv.lock` | `uv lock --upgrade-package pyinstaller` |
| Nuitka | 4.3.5 | Build opcional `build_python_nuitka_*` | `pyproject.toml:13`, `uv.lock` | `uv lock --upgrade-package nuitka` |
| pytest | 9.2.0 | Testes | `pyproject.toml:15`, `uv.lock` | `uv lock --upgrade-package pytest` |
| ruff | 0.17.5 | Lint | `pyproject.toml:16`, `uv.lock` | `uv lock --upgrade-package ruff` |
| ty | 0.0.104 | Checagem de tipos | `pyproject.toml:17`, `uv.lock` | `uv lock --upgrade-package ty` |
| CMake | 3.31.6 (apt do Debian 13) | Gera os `.zip` em Linux (`cmake -E tar`) | Sem pin | `apt upgrade cmake` |
| dpkg-deb | dpkg do Debian 13 | Gera o `.deb` | Sem pin | `apt upgrade dpkg` |
| NSIS | `3.12` (zip oficial, baixado pelo atalho Windows para `.tools\nsis-3.12\`) | Gera o instalador Windows (`makensis`) no build local | `tools/versions.env` (`NSIS_VERSION`, `NSIS_URL`, `NSIS_SHA256`) | Alterar versao, URL e SHA-256 no manifesto |
| MSVC Build Tools | 2022, toolset v143 | Somente Nuitka em Windows | Sem pin | Visual Studio Installer |
| gcc | `build-essential` do Debian 13 | Somente Nuitka em Linux | Sem pin | `apt upgrade build-essential` |
| GitHub Actions runner | `ubuntu-26.04` | CI Python e Secret Scan | `tools/versions.env` (`CI_RUNNER_IMAGE`), `.github/workflows/ci.yml`, `.github/workflows/secret_scan.yml` | Alterar o manifesto e os dois workflows |
| actions/checkout | v7.0.1 `3d3c42e5aac5ba805825da76410c181273ba90b1` | CI e Secret Scan | `.github/workflows/ci.yml`, `.github/workflows/secret_scan.yml` | Trocar SHA e comentario da tag |
| astral-sh/setup-uv | v10.3.3 `68559e99cc807c1eb7e9238fd43a15bba460eec2` | CI | `.github/workflows/ci.yml` | Trocar SHA e comentario da tag |
| step-security/harden-runner | v2.22.4 `1d88384fd173af6ecb012dfd0264a306b711241a` | Secret Scan | `.github/workflows/secret_scan.yml:21` | Trocar SHA e comentario da tag |
| Imagem Python GitLab/Bitbucket | `ghcr.io/astral-sh/uv:0.13.8-python3.13-trixie-slim@sha256:9a9f205ad2f9aaf63597afef4042c455392f9253937028264b98226e91c09518` | Pipelines nao executados, ver abaixo | `tools/versions.env` (`CI_UV_IMAGE`), `.gitlab-ci.yml:17`, `bitbucket-pipelines.yml:11` | Alterar o manifesto e os dois pipelines |

Depois de qualquer `uv lock`, rode `uv sync` e a secao "Validacao".

### CI

Regra do repositorio: builds e pacotes sao gerados LOCALMENTE. O GitHub Actions
so roda verificacoes leves: `.github/workflows/ci.yml` (ruff, ty e pytest em
Linux, uma versao de Python) e `.github/workflows/secret_scan.yml`. Nenhum
workflow gera pacote. O repo so aceita actions do GitHub, de criadores
verificados ou de SHAs listados, sempre fixadas por SHA completo.

### Release

1. Em cada maquina alvo, rode o atalho da raiz do SO/arquitetura
   (`build_w11_amd64.ps1`, `build_w11_arm64.ps1`, `build_debian_amd64.sh`,
   `build_debian_arm64.sh`, `build_macos_arm64.sh`, `build_macos_amd64.sh`);
   os produtos ficam em `dist/<os>/<arch>/`. O PyInstaller nao faz build
   cruzado, entao cada produto e gerado na propria plataforma.
2. Crie e envie a tag `v<versao>` (a mesma do `pyproject.toml`) e o release:
   `gh release create v<versao> --notes-file <notas>`; as notas saem da secao
   da versao no `CHANGELOG.md`.
3. Anexe os produtos de cada maquina:
   `gh release upload v<versao> dist/<os>/<arch>/*-<versao>-* --clobber` (so os
   produtos; o launcher `nmr5-rtu-bitbyte-python` e a pasta `nmr5-rtu-bitbyte-python_runtime/` nao vao).
4. Os produtos nao sao assinados: macOS sem Developer ID e sem notarizacao
   (somente assinatura ad-hoc), Windows sem Authenticode.

`.gitlab-ci.yml` e `bitbucket-pipelines.yml` nao sao executados em lugar nenhum
hoje: o unico remote e o GitHub. Ficam no repo como pipelines equivalentes,
com a mesma imagem, os mesmos pacotes e os mesmos comandos do gate Python do
GitHub, e nunca foram validados depois da ultima alteracao.

## Build rapido

Um atalho por sistema e arquitetura na raiz do repo leva um clone novo ate
todos os produtos. Cada atalho:

1. Confere se o host corresponde ao nome (senao sai com codigo 2, sem build
   cruzado).
2. Faz o bootstrap a partir de `tools/versions.env`: usa `.tools/uv-<versao>/`
   se existir; senao baixa o `uv` oficial (release do GitHub `astral-sh/uv`)
   para o host, confere o SHA-256 do manifesto e extrai em `.tools/`. SHA-256
   diferente apaga o download e sai com codigo 3. O `uv` do PATH so e usado se o
   download falhar (sem rede) e ele estiver exatamente na versao fixada. Depois
   confere as ferramentas de empacotamento do sistema (Debian: `cmake`,
   `dpkg-deb`) e manda o `uv` baixar o CPython de build fixado para
   `.tools/python/`. Se faltar algo, sai com codigo 3 e imprime o comando exato
   para copiar, por exemplo `sudo apt install cmake dpkg`. Nada e instalado ou
   alterado fora da pasta do repo; PATH e variaveis `UV_*` mudam somente dentro
   do processo do script.
3. Imprime uma linha `Tool: ...` com caminho e versao de cada ferramenta usada.
4. Recusa a arvore com alteracoes nao commitadas (codigo 2) e imprime o commit
   usado, para o pacote corresponder exatamente a um commit.
5. Limpa `build/`, `build.stage.*/`, `dist/.stage/`, `__pycache__/` e caches de teste; roda sem gravar
   `__pycache__` nem `.pytest_cache`, entao no fim sobram so `dist/`, `.tools/` e `.venv/` fora do git.
6. Com `UV_LOCKED=1` (todo comando `uv` falha se o `uv.lock` nao bater com o
   `pyproject.toml`), roda `uv sync --dev` e `pytest tests`, gera todos os produtos
   PyInstaller numa pasta temporaria e so entao substitui `dist/<os>/<arch>/`
   (a subpasta opcional `nuitka/` e preservada; uma falha mantem os produtos
   anteriores). Lista os arquivos com tamanho.

Qualquer falha encerra com codigo diferente de zero.

| Atalho | Host exigido | Produtos em |
| --- | --- | --- |
| `.\build_w11_amd64.ps1` | Windows 11 amd64 | `dist\w11\amd64\`: `.exe` unico, `.zip` da pasta do app e `-installer.exe` |
| `.\build_w11_arm64.ps1` | Windows 11 arm64 | `dist\w11\arm64\`: os mesmos produtos |
| `./build_debian_amd64.sh` | Debian/Ubuntu amd64 | `dist/debian/amd64/`: `.run`, `.zip`, `.deb`, `nmr5-rtu-bitbyte-python` + `nmr5-rtu-bitbyte-python_runtime/` |
| `./build_debian_arm64.sh` | Debian/Ubuntu arm64 | `dist/debian/arm64/`: os mesmos produtos |
| `./build_arch_amd64.sh` | Arch/Artix amd64 | `dist/arch/amd64/`: `.run`, `.zip`, `.tar.zst`, `nmr5-rtu-bitbyte-python` + `nmr5-rtu-bitbyte-python_runtime/` |
| `./build_arch_arm64.sh` | Arch/Artix arm64 | `dist/arch/arm64/`: os mesmos produtos |
| `./build_macos_arm64.sh` | macOS arm64 | `dist/macos/arm64/`: `NMR5 RTU BitByte (Python).app`, `.zip`, `.dmg` |
| `./build_macos_amd64.sh` | macOS amd64 (Intel x86_64) | `dist/macos/amd64/`: os mesmos produtos |

No WSL, rode os atalhos Linux num clone no disco do Linux (ex.: `~/src/`), nunca
na pasta do Windows (`/mnt/c/...`, nem por link): todos os scripts de build Linux recusam
essa pasta e saem com codigo 2, porque misturaria `.venv`, `.tools` e `dist` com o build
Windows e o `dpkg-deb` rejeita as permissoes 777 do disco do Windows.

O atalho Windows baixa o NSIS fixado no manifesto (`NSIS_URL`, SHA-256
conferido) para `.tools\nsis-<versao>\`, confere o `makensis /VERSION` e exige o
`-installer.exe` (`NMR5_REQUIRE_INSTALLER=1`): sem NSIS o atalho falha em vez de
publicar sem instalador. Os scripts variantes `scripts\python\build_python_w11.ps1` usam o
`makensis` do PATH ou de `C:\Program Files (x86)\NSIS` e, sem ele, so avisam. O
`.dmg` do macOS so e obrigatorio com `NMR5_REQUIRE_DMG=1`.

Na raiz ficam so os atalhos `build_<os>_<arch>.*` e `clean.*`. Os scripts
variantes `build_python_*` e `build_run_python_*` (inclusive Nuitka) ficam em
`scripts/python/` e rodam de la: fazem somente o build (sem bootstrap, sem
limpeza e sem testes) e sao chamados pelos atalhos. Executados direto, usam o
`uv` e o Python que estiverem no ambiente; produtos de release devem sair dos
atalhos.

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

## Origem dos dados

| Tabela | Fonte | Verificacao |
|---|---|---|
| Codigo e cores dos cabos de UTRs | Documento Itaipu `6006-DC-7199-E R1`, "Tabla de correspondencia para diagramas de interconexiones - cables para TADMIC y SCADA", copia em `docs/6006-DC-7199-E_R1.pdf` | `tests/test_cable_table.py` fixa as linhas agrupadas do documento; em 2026-11-13 o fio do grupo II Laranja foi corrigido de 61-99 para 61-69 |
| Canais e protocolos das UTRs (menu `Tabelas > Canais e protocolos`) | Base SCADA NMR5 de 2026-07-14, `RANGER_SORTU` + `RANGER_SOPCP` (extrato em `docs/nmr5_db4_2026-07-14/`) | `data/rtu_channel_rows.csv` e gerado por `tools/gen_rtu_channel_table.py`; `tests/test_rtu_tables.py` confere 66 linhas e a copia em `bitbyte_data.py` |
| Localizacao das UTRs | Configuracao do SCADA NMR5 (UTRs e seus canais/enlaces de comunicacao); nao ha documento publicado | Logic = `RTUNUM` e Link = `PHYADD` conferidos com a base NMR5 de 2026-07-14 nas UTRs IEC 60870-5-101; UTR506 e UTR506-1 usam IEC 60870-5-104 e mantem o Link historico, com observacao abaixo da tabela |

Os dados ficam em `bitbyte_data.py`. Ao alterar uma tabela, cite a fonte aqui e atualize o teste correspondente.

CSV externo (mesmos nomes, pastas e cabecalhos da versao C++): um arquivo `data/rtu_rows.csv`,
`data/cable_rows.csv` ou `data/rtu_channel_rows.csv` valido substitui a tabela embutida. O app procura, nesta
ordem, em `<pasta do executavel>/data/`, `<pasta do executavel>/../data/`,
`<pasta do executavel>/../share/nmr5-rtu/data/` e `<pasta atual>/data/`; vale o primeiro que existir. Os
arquivos de `data/` deste repo servem de modelo (`tests/test_rtu_tables.py` confere que sao iguais as tabelas
embutidas). Cabecalho diferente, linha com numero errado de campos, arquivo sem linhas ou grupo
Laranja/Violeta com faixa invalida: o app avisa no stderr e usa a tabela embutida. Campos sao aparados e
linhas em branco ignoradas.

A tabela "Localizacao das UTRs" tem 66 linhas: 64 UTRs mais `SEMD1` e `SEMD3` (Logic e Link da base; os campos de localizacao nao existem na base e aparecem como `-`).

### Tabela de canais e protocolos

O menu `Tabelas > Canais e protocolos` abre, em janela propria, a tabela somente leitura "Canais e protocolos das UTRs" (UTR, Logic, Canal, Canal alternativo, Endereco no canal, Protocolo, Tipo do canal, Baud, IP, Porta; 66 linhas). Ela nao aparece na janela principal.

Para gerar de novo `data/rtu_channel_rows.csv` a partir do extrato da base e de `data/rtu_rows.csv` (copia em CSV da tabela de UTRs do app, conferida por `tests/test_rtu_tables.py`):

```bash
uv run --no-project python tools/gen_rtu_channel_table.py
```

Depois copie as linhas novas para `RTU_CHANNEL_DATA` em `bitbyte_data.py` (o teste falha se as duas copias divergirem). O script e identico nos tres repos; o primeiro argumento opcional e o caminho do CSV de UTRs, relativo a raiz do repo (aqui o padrao `data/rtu_rows.csv` ja serve).

### Grupos Laranja e Violeta da tabela de cabos

Cada grupo Laranja/Violeta continua sendo uma linha (pares 17-20, fios 51-59 etc.). Clicar na linha (o ponteiro vira mao sobre ela), ou Enter/Espaco com ela em foco, abre logo abaixo os 9 condutores do grupo, como no documento `6006-DC-7199-E`; clicar de novo fecha. Uma linha de ajuda abaixo da tabela explica isso. As 54 linhas sao geradas em codigo a partir da linha do grupo (`cable_group_rows` em `bitbyte_data.py`).

### Copiar e pesquisar nas tabelas

Vale para as tres tabelas (UTRs, cabos e a janela de canais e protocolos):

- Copiar: clique direito na tabela (ou menu `Editar` da janela principal e da janela de canais) > `Copiar valor` (Ctrl+C), `Copiar linha` (Ctrl+Shift+C), `Copiar linha com cabecalho` ou `Selecionar tudo` (Ctrl+A). Duplo clique numa celula copia o valor. A linha vai com TAB entre os valores (cola no Excel uma coluna por valor); com varias linhas ou celulas selecionadas, copia todas. TAB e quebra de linha dentro de um valor viram espaco. O menu `Editar` da janela principal copia da tabela em foco ou, sem foco em tabela, da ultima em que a selecao mudou (UTRs ou cabos).
- Pesquisar: o campo "Buscar nas tabelas" filtra, enquanto se digita, as linhas das tabelas de UTRs e de cabos pelo texto em qualquer coluna, sem diferenciar maiusculas nem acentos (`Força` acha `Casa de Forca`); `Ir` tambem seleciona as celulas encontradas. Com texto no campo aparece "Filtro ativo"; o `x` do campo (ou `NMR5 RTU > Limpar filtros/calculos`) limpa. Um grupo de cabos fechado aparece quando o texto esta em um dos seus condutores. A janela de canais e protocolos tem o campo `Pesquisar` proprio.
- Colunas: toda coluna fica com a largura do maior texto (ou do titulo), medida depois que a janela aparece com a fonte do `style.qss`; nada e cortado, inclusive IP e Porta da janela de canais, que abre larga o bastante para todas as colunas.

### Menus, tema e resultados

- `NMR5 RTU`: `Limpar filtros/calculos`. `Editar`: copiar e selecionar. `Tabelas`: `Canais e protocolos`.
  `Configuracoes > Tema`: Gruvbox (padrao), Escuro, Claro, Cinza, Azul, Dracula (mesmos nomes nas versoes Java
  e C++); o tema escolhido fica gravado e volta na proxima execucao (arquivo
  `%APPDATA%\NMR5\nmr5-rtu-bitbyte-python.ini` no Windows, `~/.config/NMR5/nmr5-rtu-bitbyte-python.ini` no
  Linux). A bolinha no alto da tabela continua trocando o tema. `Ajuda > Sobre`: nome, versao, numero e data do
  build, funcao, versoes de Python/PyQt6/Qt, autor e codigo.
- Os resultados do conversor e da calculadora podem ser selecionados com o mouse ou teclado e copiados (Ctrl+C
  ou clique direito). Enter no campo `Valor` calcula.
- Conversor: "Entrada invalida" para texto ou numero negativo e "Entrada fora dos intervalos validos" para um
  numero fora das faixas (mesmas mensagens da versao C++).

A logica fica em `table_copy.py` (texto copiado e filtro), usada por todas as tabelas.

## Versao

Versao atual do pacote: `1.3.0`

A versao fica definida somente em `pyproject.toml`. `APP_VERSION` em
`SCADA_NMR5_tool.py` e a linha acima devem repetir o mesmo valor;
`tests/test_version.py` falha se algum deles divergir.

## Versao C++

A versao C++/Qt QML fica no repositorio proprio
<https://github.com/mauriciomenon/NMR5_RTU_BitByte_Cpp>. A pasta `cpp/` que
existia aqui (prototipo antigo, ja migrado para la) foi removida na versao
1.1.0, junto com os jobs `cpp_gate`/`cpp-gate` dos pipelines.

## Launcher

Launcher principal:

```bash
SCADA_NMR5_tool.py
```

Comando recomendado:

```bash
uv run python SCADA_NMR5_tool.py
```

## Repos de origem

Este projeto consolida duas bases de autoria de Mauricio Menon:

- Porta PyQt6 atual:
  - Remoto: `https://github.com/mauriciomenon/NMR5_RTU_BitByte_Python`
- Origem Java BitByte/PTNO:
  - Remoto: `https://github.com/mauriciomenon/NMR5_RTU_BitByte_Java`
  - Referencia funcional: regras de conversao BitByte/PTNO e tabelas de UTRs/cabos.
  - Historico relevante: aplicacao Swing/Java com builds Ant/Gradle e releases Java.
- Origem analogica Raw Counts BIAS/SCALE:
  - Remoto: `https://github.com/mauriciomenon/RawCountsBIASscale`
  - Referencia funcional adotada neste port: `indicador_v1.12.py` (usado como base
    para os calculos e padrao de interface).
  - Observacao: no repo o launcher local principal pode ficar apontando v1.9; neste
    port a formula e formato final usam o comportamento da v1.12.

Repos relacionados ao mesmo contexto operacional:

- SCADA: `https://github.com/mauriciomenon/SCADA`
- SCADA Preventiva: `https://github.com/mauriciomenon/SCADA_Preventiva`
- SSA Consulta Rapida: `https://github.com/mauriciomenon/SSA_Consulta_Rapida`
- NMR5 DB Web: `https://github.com/mauriciomenon/nmr5dbweb`

## Remotes e verificacao

Antes de reportar estado remoto, rode:

```bash
git remote -v
git status --short --branch
git rev-list --count --left-right origin/main...HEAD
```

O comando `git rev-list --count --left-right origin/<branch>...HEAD` compara
somente `HEAD` com o remote `origin`. Se retornar `0 0`, o branch local esta
sincronizado com `origin/<branch>`.

Nao confundir esse resultado com erros do GitHub CLI (`gh`) ou de outro remote
GitHub. Um HTTP 403 no `gh` pode indicar conta GitHub suspensa ou permissao
GitHub ausente, mas isso nao invalida automaticamente o sincronismo com
`origin` quando `origin` aponta para outro provedor, como GitLab.

## Requisitos

Requisitos comuns:

- Python `>=3.13`
- `uv`
- Git
- Ferramentas nativas do sistema para empacotamento

Dependencias principais:

- `PyQt6`
- `PyInstaller`
- `Nuitka`, opcional para os scripts `build_python_nuitka_*`
- `pytest`
- `ruff`
- `ty`

### macOS

Instalar Command Line Tools, Homebrew e `uv`:

```bash
xcode-select --install
brew install uv
uv sync
```

### Debian

Instalar Python, `uv` e ferramentas usadas por PyInstaller/Nuitka:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-dev build-essential patchelf \
  ccache git cmake dpkg-dev
curl -LsSf https://astral.sh/uv/install.sh | sh
uv sync
```

### Arch/Artix

Instalar Python, `uv` e ferramentas de empacotamento:

```bash
sudo pacman -Syu --needed python python-pip python-virtualenv base-devel \
  patchelf ccache git cmake zstd
curl -LsSf https://astral.sh/uv/install.sh | sh
uv sync
```

### Windows 11

Instalar Git, Python e `uv` com `winget` em PowerShell:

```powershell
winget install -e --id Git.Git
winget install -e --id Python.Python.3.13
winget install -e --id astral-sh.uv
uv sync
```

Para Nuitka no Windows, instalar tambem o compilador C++:

```powershell
winget install -e --id Microsoft.VisualStudio.2022.BuildTools
```

No Visual Studio Build Tools, selecionar MSVC v143 e Windows 10/11 SDK.

## Setup

```bash
uv sync
```

O ambiente local fica em `.venv/`.

## Build executavel Python

Os scripts variantes (em `scripts/python/`; os atalhos `build_<os>_<arch>.*` da raiz chamam os mesmos) geram artefatos finais fora de `build/`,
preservam `dist/` antigo ate o build novo terminar com sucesso e publicam em
`dist/<os>/<arch>/`.

Cada pacote deve ser gerado no proprio sistema alvo. Em macOS arm64, por
exemplo, o script produz `dist/macos/arm64/`; em Windows amd64, produz
`dist/w11/amd64/`.

### macOS

```bash
./scripts/python/build_python_macos.sh
```

Build e execucao:

```bash
./scripts/python/build_run_python_macos.sh
```

### Debian

```bash
./scripts/python/build_python_debian.sh
```

Build e execucao:

```bash
./scripts/python/build_run_python_debian.sh
```

Produtos esperados:

- `dist/debian/<arch>/nmr5-rtu-bitbyte-python-<version>-debian-<arch>.run`: arquivo unico (pasta `--onedir` + `tools/sfx/make_run.sh`).
- `dist/debian/<arch>/nmr5-rtu-bitbyte-python` e `dist/debian/<arch>/nmr5-rtu-bitbyte-python_runtime/`: launcher e pasta do app.
- `dist/debian/<arch>/nmr5-rtu-bitbyte-python-<version>-debian-<arch>.zip`
- `dist/debian/<arch>/nmr5-rtu-bitbyte-python-<version>-debian-<arch>.deb`: instala `/opt/nmr5-rtu-bitbyte-python/`, o comando `/usr/bin/nmr5-rtu-bitbyte-python` e a entrada de menu `/usr/share/applications/nmr5-rtu-bitbyte-python.desktop`; `Conflicts`/`Replaces`/`Provides: nmr5-rtu-pyqt` (o pacote antigo sai na instalacao).

O `Depends` do `.deb` foi medido em Debian 13 (`objdump -p` e `ldd` sobre as
bibliotecas Qt e os plugins xcb/wayland do pacote, mapeados com `dpkg -S`) e
fica em `deb_qt_depends` de `scripts/python/lib/build_common.sh`.

### Arch/Artix

```bash
./scripts/python/build_python_arch.sh
```

Build e execucao:

```bash
./scripts/python/build_run_python_arch.sh
```

Produtos esperados:

- `dist/arch/<arch>/nmr5-rtu-bitbyte-python` e `dist/arch/<arch>/nmr5-rtu-bitbyte-python_runtime/`
- `dist/arch/<arch>/nmr5-rtu-bitbyte-python-<version>-arch-<arch>.run`
- `dist/arch/<arch>/nmr5-rtu-bitbyte-python-<version>-arch-<arch>.zip`
- `dist/arch/<arch>/nmr5-rtu-bitbyte-python-<version>-arch-<arch>.tar.zst`

O `.tar.zst` de Arch/Artix e um tarball instalavel com a arvore de arquivos,
nao um pacote nativo `pacman`.

### Windows 11 PowerShell

```powershell
.\scripts\python\build_python_w11.ps1
```

Build e execucao:

```powershell
.\scripts\python\build_run_python_w11.ps1
```

Produtos esperados:

- `dist/w11/<arch>/nmr5-rtu-bitbyte-python-<version>-w11-<arch>.exe`: arquivo unico, launcher de `tools/sfx` + o zip abaixo (mesmo launcher dos repos Java e C++).
- `dist/w11/<arch>/nmr5-rtu-bitbyte-python-<version>-w11-<arch>.zip`: pasta `nmr5-rtu-bitbyte-python\` completa (PyInstaller `--onedir --noconsole`).
- `dist/w11/<arch>/nmr5-rtu-bitbyte-python-<version>-w11-<arch>-installer.exe`: instalador NSIS da mesma pasta (`scripts/python/nmr5_rtu_installer.nsi`), somente quando o `makensis` existe.

O icone do executavel vem de `assets/process-icon1.ico` (o `.png` e o icone do menu no Linux), o mesmo da versao Java.

### Opcao Nuitka

```bash
./scripts/python/build_python_nuitka_macos.sh
./scripts/python/build_python_nuitka_debian.sh
./scripts/python/build_python_nuitka_arch.sh
```

Windows 11 PowerShell com Nuitka:

```powershell
.\scripts\python\build_python_nuitka_w11.ps1
```

Os scripts build+run Nuitka seguem o mesmo padrao:

```bash
./scripts/python/build_run_python_nuitka_debian.sh
./scripts/python/build_run_python_nuitka_arch.sh
```

```powershell
.\scripts\python\build_run_python_nuitka_w11.ps1
```

No macOS, os produtos esperados sao:

- `dist/macos/<arch>/nmr5-rtu-bitbyte-python`
- `dist/macos/<arch>/nmr5-rtu-bitbyte-python_runtime/`
- `dist/macos/<arch>/NMR5 RTU BitByte (Python).app`
- `dist/macos/<arch>/nmr5-rtu-bitbyte-python-<version>-macos-<arch>.zip`
- `dist/macos/<arch>/nmr5-rtu-bitbyte-python-<version>-macos-<arch>.dmg`, quando `hdiutil` estiver disponivel e funcional.

Os produtos Nuitka ficam em `dist/<os>/<arch>/nuitka/` para nao sobrescrever o
build PyInstaller validado.

Observacao: Nuitka bloqueia builds standalone de PyQt6 no macOS. Nesse OS, use
o build PyInstaller validado. A opcao Nuitka fica disponivel para Debian,
Arch/Artix e Windows 11.

## Validacao

Comandos usados para validar este slice:

```bash
uv run python -m py_compile SCADA_NMR5_tool.py bitbyte_logic.py bitbyte_data.py analog_logic.py table_copy.py
uv run ruff check .
uv run ty check .
QT_QPA_PLATFORM=offscreen uv run pytest tests
```

`tests/test_ui_smoke.py` abre a janela em modo offscreen e cobre o smoke da
interface. Os mesmos comandos rodam no GitHub Actions
(`.github/workflows/ci.yml`).

## Arquivos principais

- `SCADA_NMR5_tool.py`: launcher e interface PyQt6.
- `bitbyte_logic.py`: regras de conversao compativeis com a base Java.
- `analog_logic.py`: regras analogicas Raw Counts BIAS/SCALE baseadas na v1.12.
- `bitbyte_data.py`: dados das tabelas de UTRs, canais/protocolos e cabos.
- `table_copy.py`: copiar valor/linha e filtro de pesquisa, comuns a todas as tabelas.
- `data/rtu_rows.csv`, `data/cable_rows.csv`, `data/rtu_channel_rows.csv`: CSV das tabelas de UTRs (entrada do gerador), cabos e canais (saida do gerador), iguais as copias em `bitbyte_data.py` e aos CSV da versao C++; modelo para o CSV externo.
- `tools/gen_rtu_channel_table.py`: gera `data/rtu_channel_rows.csv` a partir de `docs/nmr5_db4_2026-07-14/`.
- `tests/test_calculos.py`: testes focados na logica BitByte/PTNO.
- `tests/test_analog_logic.py`: testes focados na logica analogica.
- `tests/test_input_grammar.py`: gramatica dos campos numericos (mesma tabela de casos nos tres repos).
- `tests/test_rtu_tables.py`: tabelas de UTRs e de canais contra os CSV; linhas abertas dos grupos de cabos.
- `tests/test_ui_smoke.py`: smoke da interface em modo offscreen.
- `tests/test_table_copy.py`: texto copiado (TAB, cabecalho, varias linhas) e filtro das tabelas.
- `tests/test_version.py`: confere a versao unica (`pyproject.toml`, `APP_VERSION`, README) e o manifesto `tools/versions.env` contra README e CI.
- `scripts/python/`: scripts de build; `build_shortcut.sh` e `build_shortcut_w11.ps1` sao a base dos atalhos da raiz.
- `tools/versions.env`: manifesto das versoes de ferramentas do build e do CI.
- `tools/sfx/`: launcher do arquivo unico (`.exe` no Windows, `.run` no Linux), igual nos tres repos; ver `tools/sfx/README.md`.
- `runtimes/`: instaladores de runtime e `runtimes/README.md`.
- `assets/process-icon1.ico` e `.png`: icone do executavel Windows e do menu no Linux.
- `historico_codigo/`: versoes antigas preservadas por nome, fora do caminho funcional.
- `RECOVERY_BACKLOG.md`: itens nao bloqueantes para revisar depois.

## Observacoes

- Os arquivos historicos foram movidos para `historico_codigo/`:
  - `pyqt6_v0_import_sys.py`
  - `tkinter_v0_import_tkinter.py`
  - `pyqt6_v1_teste.py`
- A faixa de PseudoPoint segue o comportamento Java e retorna `0`.
- O campo `Link` da `UTR506` foi mantido como `1`, igual ao Java, ate confirmacao operacional.
- O painel analogico usa a v1.12 do `RawCountsBIASscale` como referencia funcional.
- O grafico analogico foi redesenhado em Qt nativo, sem depender de `tk_tools`.
