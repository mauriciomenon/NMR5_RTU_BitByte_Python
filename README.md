# Hitachi NMR5 BiByte Java to PyQt6 Port

Porta PyQt6 do utilitario Java `BiByte_java`, usada para conversao
BitByte/PTNO, calculo analogico Raw Counts BIAS/SCALE e consulta de tabelas
de UTRs e cabos.

## Versao

Versao atual do pacote: `0.2.0`

A versao fica definida em `pyproject.toml`.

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
  - Remoto: `https://github.com/mauriciomenon/Hitachi_NMR5_bibyte_java2qt6_port`
- Origem Java BitByte/PTNO:
  - Remoto: `https://github.com/mauriciomenon/BiByte_java`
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
  ccache git zip dpkg-dev
curl -LsSf https://astral.sh/uv/install.sh | sh
uv sync
```

### Arch/Artix

Instalar Python, `uv` e ferramentas de empacotamento:

```bash
sudo pacman -Syu --needed python python-pip python-virtualenv base-devel \
  patchelf ccache git zip fakeroot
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

Os scripts de build da versao PyQt6 geram artefatos finais fora de `build/`,
preservam `dist/` antigo ate o build novo terminar com sucesso e publicam em
`dist/<os>/<arch>/`.

Cada pacote deve ser gerado no proprio sistema alvo. Em macOS arm64, por
exemplo, o script produz `dist/macos/arm64/`; em Windows amd64, produz
`dist/w11/amd64/`.

### macOS

```bash
./build_python_macos.sh
```

Build e execucao:

```bash
./build_run_python_macos.sh
```

### Debian

```bash
./build_python_debian.sh
```

Build e execucao:

```bash
./build_run_python_debian.sh
```

Produtos esperados:

- `dist/debian/<arch>/nmr5_rtu`
- `dist/debian/<arch>/nmr5-rtu-pyqt-<version>-debian-<arch>.zip`
- `dist/debian/<arch>/nmr5-rtu-pyqt-<version>-debian-<arch>.deb`

### Arch/Artix

```bash
./build_python_arch.sh
```

Build e execucao:

```bash
./build_run_python_arch.sh
```

Produtos esperados:

- `dist/arch/<arch>/nmr5_rtu`
- `dist/arch/<arch>/nmr5-rtu-pyqt-<version>-arch-<arch>.zip`
- `dist/arch/<arch>/nmr5-rtu-pyqt-<version>-arch-<arch>.tar.zst`

O `.tar.zst` de Arch/Artix e um tarball instalavel com a arvore de arquivos,
nao um pacote nativo `pacman`.

### Windows 11 PowerShell

```powershell
.\build_python_w11.ps1
```

Build e execucao:

```powershell
.\build_run_python_w11.ps1
```

Produtos esperados:

- `dist/w11/<arch>/nmr5_rtu.exe`
- `dist/w11/<arch>/nmr5-rtu-pyqt-<version>-w11-<arch>.zip`

### Opcao Nuitka

```bash
./build_python_nuitka_macos.sh
./build_python_nuitka_debian.sh
./build_python_nuitka_arch.sh
```

Windows 11 PowerShell com Nuitka:

```powershell
.\build_python_nuitka_w11.ps1
```

Os scripts build+run Nuitka seguem o mesmo padrao:

```bash
./build_run_python_nuitka_debian.sh
./build_run_python_nuitka_arch.sh
```

```powershell
.\build_run_python_nuitka_w11.ps1
```

No macOS, os produtos esperados sao:

- `dist/macos/<arch>/nmr5_rtu`
- `dist/macos/<arch>/nmr5_rtu_runtime/`
- `dist/macos/<arch>/NMR5 RTU.app`
- `dist/macos/<arch>/nmr5-rtu-pyqt-<version>-macos-<arch>.zip`
- `dist/macos/<arch>/nmr5-rtu-pyqt-<version>-macos-<arch>.dmg`, quando `hdiutil` estiver disponivel e funcional.

Os produtos Nuitka ficam em `dist/<os>/<arch>/nuitka/` para nao sobrescrever o
build PyInstaller validado.

Observacao: Nuitka bloqueia builds standalone de PyQt6 no macOS. Nesse OS, use
o build PyInstaller validado. A opcao Nuitka fica disponivel para Debian,
Arch/Artix e Windows 11.

## Validacao

Comandos usados para validar este slice:

```bash
uv run python -m py_compile SCADA_NMR5_tool.py bitbyte_logic.py bitbyte_data.py analog_logic.py tests/test_calculos.py tests/test_analog_logic.py
uv run ruff check .
uv run ty check . --exclude 'historico_codigo/**'
uv run pytest tests/test_calculos.py tests/test_analog_logic.py
QT_QPA_PLATFORM=offscreen uv run python - <<'PY'
from PyQt6.QtWidgets import QApplication
from SCADA_NMR5_tool import App
from analog_logic import calculate_analog
from bitbyte_data import CABLE_COLOR_DATA, RTU_DATA
from bitbyte_logic import bitbyte_from_ptno, ptno_from_bitbyte

app = QApplication([])
window = App()
assert window.table.rowCount() == len(RTU_DATA)
assert window.second_table.rowCount() == len(CABLE_COLOR_DATA)
assert bitbyte_from_ptno("15100") == 2248
assert ptno_from_bitbyte("2248") == 15100
assert calculate_analog(4, 20, 0, 10, 5).raw_hex16 == "0x4ccc"
window.analog_panel.calculate_analog()
assert window.analog_panel.analog_raw_hex.text() == "0x4ccc"
window.close()
app.quit()
print("pyqt analog smoke ok")
PY
```

## Arquivos principais

- `SCADA_NMR5_tool.py`: launcher e interface PyQt6.
- `bitbyte_logic.py`: regras de conversao compativeis com a base Java.
- `analog_logic.py`: regras analogicas Raw Counts BIAS/SCALE baseadas na v1.12.
- `bitbyte_data.py`: dados das tabelas de UTRs e cabos.
- `tests/test_calculos.py`: testes focados na logica BitByte/PTNO.
- `tests/test_analog_logic.py`: testes focados na logica analogica.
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
