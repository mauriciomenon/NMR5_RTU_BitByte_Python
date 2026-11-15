# Changelog

Formato: secoes por versao, mais recente primeiro. Versao: `pyproject.toml` (fonte unica).

## Nao lancado

### Corrigido
- Instalador Windows: o atalho baixa o NSIS fixado no manifesto (SHA-256 conferido) e exige o
  `-installer.exe`; antes, sem NSIS no PC, o build terminava sem erro e sem instalador.
- Todos os scripts de build Linux (nao so os atalhos) recusam a pasta do Windows pelo WSL.
- Uma falha de build ou de teste nao apaga mais os produtos anteriores de `dist/<os>/<arch>/`.
- `.tar.zst` do Arch: arquivos gravados como root (uid/gid 0), nao com o usuario que fez o build.

### Adicionado
- Informacao de versao (Propriedades > Detalhes) no `nmr5_rtu.exe`, no exe unico e no instalador.
- `clean.ps1` / `clean.sh` (equivalente a `make clean`) e `README-BUILD.txt` com cada comando, pasta e produto.

### Alterado
- Os atalhos `build_<os>_<arch>` recusam arvore com alteracoes nao commitadas e imprimem o commit usado.
- Os atalhos rodam todo comando `uv` com `UV_LOCKED=1`: um `uv.lock` desatualizado para o build em vez de ser
  refeito no meio dele.
- README: comando de upload anexa so os produtos da versao; o Python minimo (3.13) nao e testado no CI.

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
