# NMR5 RTU slice

Versao C++/Qt experimental da interface NMR5.

## Objetivo

- Manter a aplicacao Python/PyQt como principal.
- Criar um slice C++ Qt 6 QML isolado em `cpp/`.
- Validar as calculadoras principais e um layout similar ao app atual.

## Requisitos por sistema

Os pacotes finais devem ser gerados no proprio sistema alvo. O script publica
artefatos em `dist/<os>/<arch>/` somente depois de build, testes e pacote
concluidos; a pasta `build/` e removida ao final.

### macOS

Instalar Command Line Tools e dependencias via Homebrew:

```bash
xcode-select --install
brew install cmake ninja qt
```

Se `qt-cmake` nao estiver no `PATH`, use o binario do Homebrew:

```bash
cd cpp
$(brew --prefix qt)/bin/qt-cmake -S . -B build -G Ninja
cmake --build build
```

### Debian

Dependencias recomendadas:

```bash
sudo apt update
sudo apt install build-essential cmake ninja-build git zip dpkg-dev \
  qt6-base-dev qt6-declarative-dev qt6-tools-dev qt6-tools-dev-tools
```

O pacote `qt6-declarative-dev` traz as dependencias Qt Quick/QML usadas pelo app,
incluindo Quick Controls nas versoes estaveis atuais do Debian.

### Artix

Dependencias recomendadas:

```bash
sudo pacman -Syu --needed base-devel cmake ninja qt6-base qt6-declarative qt6-tools
```

Em Artix, usar os mesmos pacotes quando disponiveis no repositorio habilitado.

### Windows 11

Dependencias recomendadas via `winget`:

```powershell
winget install -e --id Git.Git
winget install -e --id Kitware.CMake
winget install -e --id Ninja-build.Ninja
winget install -e --id Microsoft.VisualStudio.2022.BuildTools
```

No Visual Studio Build Tools, instalar os componentes de C++:

- MSVC v143 C++ x64/x86 build tools.
- Windows 10/11 SDK.
- C++ CMake tools for Windows.

Instalar o Qt pelo Qt Online Installer com:

- Qt 6.x MSVC 2022 64-bit.
- Qt Declarative / QML / Quick / QuickControls2.

Alternativa para instalar Qt por CLI:

```powershell
winget install -e --id miurahr.aqtinstall
aqt list-qt windows desktop
aqt install-qt windows desktop 6.8.2 win64_msvc2022_64
```

Use uma versao disponivel na saida de `aqt list-qt` se `6.8.2` nao estiver
listada.

Depois, abrir um terminal Developer PowerShell ou garantir que `cl.exe`,
`cmake`, `ninja` e `windeployqt.exe` estejam no `PATH`. Alternativamente, defina
`CMAKE_PREFIX_PATH` apontando para `C:\Qt\6.x.x\msvc2022_64`.

## Build e execucao

### macOS

```bash
cd cpp
qt-cmake -S . -B build -G Ninja
cmake --build build
./build/nmr5_rtu
```

Se `qt-cmake` nao estiver no `PATH`:

```bash
cd cpp
$(brew --prefix qt)/bin/qt-cmake -S . -B build -G Ninja
cmake --build build
./build/nmr5_rtu
```

### Build limpo e distribuivel

Os links curtos ficam na raiz de `cpp/` e chamam os scripts completos em
`cpp/scripts/`.

```bash
cd cpp
./build_macos.sh
```

O script de build publica somente depois de build, teste e empacotamento
concluidos. A pasta `build/` e removida no fim do processo; os produtos finais
ficam em `dist/<os>/<arch>/`.

Debian:

```bash
cd cpp
./build_debian.sh
```

Arch/Artix:

```bash
cd cpp
./build_arch.sh
```

Windows 11 (PowerShell):

```powershell
cd cpp
powershell -NoProfile -ExecutionPolicy Bypass -File .\build_w11.ps1
```

Para build+run, use `build_run_macos.sh`, `build_run_debian.sh`,
`build_run_arch.sh` ou `build_run_w11.ps1`.

Produtos esperados:

- macOS: `dist/macos/<amd64|arm64>/nmr5_rtu`, `NMR5 RTU.app`, `.zip` e `.dmg`.
- Debian: `dist/debian/<amd64|arm64>/nmr5_rtu`, `.zip` e `.deb`.
- Arch/Artix: `dist/arch/<amd64|arm64>/nmr5_rtu`, `.zip` e `.tar.zst`.
- Windows 11: `dist/w11/<amd64|arm64>/nmr5_rtu.exe` e `.zip`.

O `.tar.zst` de Arch/Artix e um tarball instalavel com a arvore de arquivos,
nao um pacote nativo `pacman`.

O instalador Windows ainda nao e produto esperado neste slice.

### Debian e Artix

```bash
cd cpp
cmake -S . -B build -G Ninja
cmake --build build
./build/nmr5_rtu
```

### Windows 11

```powershell
cd C:\path\Hitachi_NMR5_bibyte_java2qt6_port\cpp
C:\Qt\6.x.x\msvc2022_64\bin\qt-cmake.bat -S . -B build -G Ninja
cmake --build build
.\build\nmr5_rtu.exe
```

Build alternativo com CMake puro:

```powershell
cd C:\path\Hitachi_NMR5_bibyte_java2qt6_port\cpp
cmake -S . -B build -G Ninja -DCMAKE_PREFIX_PATH=C:\Qt\6.x.x\msvc2022_64
cmake --build build
.\build\nmr5_rtu.exe
```

## Validacao local

Rodar os testes de calculo:

```bash
cd cpp
ctest --test-dir build --output-on-failure
```

Verificar o log de inicializacao QML por erros comuns:

```bash
cd cpp
./check_runtime_log_macos.sh
```

Capturar uma imagem macOS para revisao visual antes de alterar layout:

```bash
cd cpp
./check_visual_smoke_macos.sh
```

## Temas

O tema padrao e `Gruvbox`, com acento laranja e cores aprovadas do layout atual.
Os temas disponiveis ficam no menu `Tema` da propria janela:

- `Escuro`
- `Claro`
- `Cinza`
- `Azul`
- `Gruvbox`
- `Dracula`

Novos temas devem alterar somente tokens de cor em `qml/Theme.qml`. Nao use
variavel de ambiente, flags de linha de comando ou ajustes de largura/altura
para trocar tema.

No Windows:

```powershell
cd C:\path\Hitachi_NMR5_bibyte_java2qt6_port\cpp
ctest --test-dir build --output-on-failure
```

## Gerar distribuivel

Os scripts de build sao o caminho canonico. Eles usam staging e so substituem a
pasta final depois de sucesso:

- macOS: `dist/macos/<amd64|arm64>/` com executavel, `.app`, `.zip` e `.dmg`
  quando `hdiutil` esta disponivel.
- Debian: `dist/debian/<amd64|arm64>/` com executavel, `.zip` e `.deb`.
- Arch/Artix: `dist/arch/<amd64|arm64>/` com executavel, `.zip` e
  `.tar.zst` instalavel.
- Windows 11: `dist/w11/<amd64|arm64>/` com `.exe` e `.zip`; instalador ainda
  nao e gerado neste slice.

## Conteudo

- `src/AppBackend.*`: facade C++ exposta ao QML para conversao PTNO/BitByte e calculo analogico.
- `src/AnalogCalculator.*`: regras analogicas Raw Counts BIAS/SCALE.
- `src/PointCalculator.*`: regras de conversao PTNO/BitByte.
- `src/TableData.*`: dados compilados das tabelas de UTRs e cabos.
- `src/TableProvider.*`: filtro e exposicao das tabelas para QML.
- `qml/Main.qml`: interface QML com paineis de calculadora e tabelas.
- `qml/Theme.qml`: tokens de cor e selecao interna dos temas da interface.
- `CMakeLists.txt`: projeto Qt 6 com QML module.
- `check_runtime_log_macos.sh`: smoke test local para erros comuns de runtime QML.
- `check_visual_smoke_macos.sh`: captura visual macOS para revisao manual da janela atual.
- `scripts/build_macos.sh`: build, teste, pacote e limpeza para macOS.
- `scripts/build_debian.sh`: build, teste, pacote e limpeza para Debian.
- `scripts/build_arch.sh`: build, teste, pacote e limpeza para Arch/Artix.
- `scripts/build_w11.ps1`: build, teste, pacote e limpeza para Windows 11.
- `tests/calculator_tests.cpp`: testes QtTest dos calculos principais.

## Referencias

- Qt CMake command line: https://doc.qt.io/qt-6/cmake-build-on-cmdline.html
- Qt Windows deployment: https://doc.qt.io/qt-6/windows-deployment.html
- Qt macOS deployment: https://doc.qt.io/qt-6/macos-deployment.html
- Apple Command Line Tools: https://developer.apple.com/documentation/xcode/installing-the-command-line-tools/
- Homebrew Qt: https://formulae.brew.sh/formula/qt
- Debian `qt6-declarative-dev`: https://packages.debian.org/stable/qt6-declarative-dev
- Artix `qt6-base`: https://packages.artixlinux.org/packages/world/x86_64/qt6-base/
- Artix `qt6-declarative`: https://packages.artixlinux.org/packages/world/x86_64/qt6-declarative/
- Microsoft winget: https://learn.microsoft.com/windows/package-manager/winget/

## Notas de layout

- O redimensionamento deve preservar a proporcao visual atual entre calculadoras e tabelas.
- As tabelas devem ter sobra para conforto visual, mas colunas nao devem crescer sem necessidade.
- A tabela de localizacao deve reservar espaco suficiente para `Cota [m]` e `Eixo` sem depender de esconder colunas.
- A coluna `Localizacao` deve caber nomes como `Casa de Forca` com pequena reserva, sem consumir espaco excessivo.
- A tabela de cabos inclui `Cor an.`; por isso `Anilha` deve ficar apenas com o conforto necessario para valores como `I`, `II` e `III`.
- Ajustes de largura devem manter a soma total coerente e evitar aumentar a janela inicial como solucao primaria.

Este slice nao substitui a versao PyQt. Ele existe para avaliar a direcao C++/Qt.
