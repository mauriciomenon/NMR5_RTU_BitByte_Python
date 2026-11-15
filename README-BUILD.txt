NMR5 RTU PyQt6 - BUILD, PRODUTOS E LIMPEZA
==========================================
Guia pratico de build. O README.md descreve o app; este arquivo diz onde clicar e onde fica cada coisa.
Versao: pyproject.toml (fonte unica). Empacotamento: PyInstaller (Nuitka e opcional).


1. REGRAS (valem para todos os comandos abaixo)
-----------------------------------------------
- Um comando por sistema e arquitetura. Ele faz tudo: baixa as ferramentas fixadas, roda o pytest,
  gera os pacotes e so no fim troca dist/<os>/<arch>/. Se algo falhar, os produtos anteriores ficam
  intactos em dist/.
- Commite antes. Com alteracao nao commitada o comando para (codigo 2) e mostra os arquivos. Ele imprime
  "Source: <tag>-<n>-g<commit>": esse e o commit que esta dentro do pacote.
- Sem build cruzado: cada pacote e gerado no proprio sistema/arquitetura.
- Debian pelo WSL: SEMPRE num clone no disco do Linux (ex.: ~/src/Hitachi_NMR5_bibyte_java2qt6_port). Na
  pasta do Windows (/mnt/c/..., ou ~/git, que e um link para ela) todos os scripts Linux recusam (codigo 2):
  la eles estragariam o .venv e o .tools do Windows.
- Arch: feito no proprio Arch, independente do Debian.
- Codigos de saida: 0 ok, 1 falha de build/teste, 2 maquina/pasta errada ou arvore suja,
  3 ferramenta faltando (o comando imprime a linha exata para instalar).


2. "MAKE" - BUILD COMPLETO (rodar na raiz do repo)
--------------------------------------------------
  Windows 11 amd64   .\build_w11_amd64.ps1      -> dist\w11\amd64\
  Windows 11 arm64   .\build_w11_arm64.ps1      -> dist\w11\arm64\
  Debian 13 amd64    ./build_debian_amd64.sh    -> dist/debian/amd64/
  Debian 13 arm64    ./build_debian_arm64.sh    -> dist/debian/arm64/
  macOS arm64        ./build_macos_arm64.sh     -> dist/macos/arm64/
  macOS amd64        ./build_macos_amd64.sh     -> dist/macos/amd64/
  Arch amd64/arm64   ./build_arch_amd64.sh / ./build_arch_arm64.sh -> dist/arch/<arch>/

Requisitos:
  Windows: nada instalado. uv, CPython e NSIS fixados em tools/versions.env sao baixados para .tools\
           (SHA-256 conferido).
  Debian:  cmake e dpkg-deb do apt (o comando imprime a linha "sudo apt install ..." se faltar).
  Todo comando uv roda com UV_LOCKED=1: se o uv.lock nao bater com o pyproject.toml o build para.


3. "MAKE CLEAN" - LIMPAR
------------------------
  Windows:  .\clean.ps1          apaga build\, build.stage.*\, dist\.stage\, .pytest_cache\, .ruff_cache\
            .\clean.ps1 -Dist    idem e tambem dist\ (todos os produtos, inclusive nuitka\)
  Linux/mac: ./clean.sh          idem
             ./clean.sh --dist   idem e tambem dist/
  .venv\ e .tools\ nunca sao apagados; apague a mao para recomecar do zero.
  O build completo (secao 2) ja comeca limpo; clean so e preciso para liberar espaco.


4. ONDE FICA CADA PRODUTO
-------------------------
Windows - dist\w11\<arch>\
  nmr5-rtu-pyqt-<versao>-w11-<arch>.exe            EXECUTAVEL unico: duplo clique, sem instalar.
                                                   A cada execucao o PyInstaller extrai para
                                                   %TEMP%\_MEI<numero>\ e apaga ao fechar.
  nmr5-rtu-pyqt-<versao>-w11-<arch>-installer.exe  INSTALADOR: instala em C:\Program Files\nmr5-rtu-pyqt\,
                                                   cria "NMR5 RTU" no menu Iniciar; desinstalar por
                                                   Configuracoes > Apps.
  nmr5-rtu-pyqt-<versao>-w11-<arch>.zip            pasta do app; executavel: nmr5_rtu\nmr5_rtu.exe

Debian - dist/debian/<arch>/
  nmr5-rtu-pyqt-<versao>-debian-<arch>       EXECUTAVEL unico: chmod +x e rodar (extrai em /tmp/_MEI*).
  nmr5-rtu-pyqt-<versao>-debian-<arch>.zip   launcher nmr5_rtu + pasta nmr5_rtu_runtime/.
  nmr5-rtu-pyqt-<versao>-debian-<arch>.deb   PACOTE: sudo apt install ./<arquivo>.deb
                                             instala /opt/nmr5_rtu/ e o comando /usr/local/bin/nmr5_rtu.
                                             ATENCAO: o .deb do C++ instala /usr/bin/nmr5_rtu; com os
                                             dois instalados, o comando nmr5_rtu abre este (PyQt6).
  nmr5_rtu e nmr5_rtu_runtime/               a mesma pasta do zip, aberta (uso local; nao vai para o
                                             release).

macOS - dist/macos/<arch>/   NMR5 RTU.app, .zip e .dmg (sem assinatura Developer ID).
Arch  - dist/arch/<arch>/    .zip e .tar.zst.
Nuitka (opcional, build_python_nuitka_*): dist/<os>/<arch>/nuitka/ (preservado pelo build da secao 2).


5. PASTAS DE TRABALHO (podem ser apagadas; o build recria)
----------------------------------------------------------
  .venv\                 ambiente Python do uv (dependencias do uv.lock)
  .tools\                uv, CPython de build e NSIS fixados
  build\, build.stage.<pid>\   arquivos do PyInstaller (o stage e apagado no fim)
  dist\.stage\           pacotes sendo montados antes de irem para dist\<os>\<arch>\
  cache do uv            %TEMP%\hitachi-nmr5-uv-cache (Windows), /tmp/hitachi-nmr5-uv-cache (Linux)
  cpp\                   prototipo C++ antigo; NAO faz parte destes produtos (o C++ real e o repo
                         Hitachi_NMR5_bibyte_Cpp)


6. ONDE ESTA A CHAMADA DO EMPACOTADOR (cadeia de scripts)
---------------------------------------------------------
Windows:
  build_w11_<arch>.ps1
   -> scripts\python\build_shortcut_w11.ps1   confere host e arvore, baixa uv/CPython/NSIS, limpa,
                                              uv sync, pytest
   -> scripts\python\build_python_w11.ps1     PyInstaller (onefile e onedir), zip, instalador
                                              (scripts\python\nmr5_rtu_installer.nsi)
Debian / Arch / macOS:
  build_<os>_<arch>.sh
   -> scripts/python/build_shortcut.sh        mesmo papel no Linux/mac
   -> scripts/python/build_python_<os>.sh     PyInstaller, zip, dpkg-deb (Debian), dmg (macOS)
  Funcoes comuns: scripts/python/lib/build_common.sh. Dependencias: pyproject.toml + uv.lock.
  Versoes fixadas das ferramentas: tools/versions.env. Nao ha compilador C no build PyInstaller;
  o Nuitka usa MSVC (Windows) ou gcc (Linux).


7. SCRIPTS DE DESENVOLVIMENTO (nao usar para release)
-----------------------------------------------------
  build_python_<os>.*, build_run_python_<os>.*   so o build (sem bootstrap, sem testes) / build e abrir
  build_python_nuitka_*, build_run_python_nuitka_*   variante Nuitka opcional
  uv run python SCADA_NMR5_tool.py              roda o app direto do fonte


8. RELEASE
----------
  1. Build completo em cada maquina (secao 2), a partir do mesmo commit.
  2. git tag -a v<versao> -m "<versao>" && git push origin v<versao>
  3. gh release create v<versao> --title "NMR5 RTU PyQt6 <versao>" --notes-file <secao da versao do CHANGELOG.md>
  4. gh release upload v<versao> dist/<os>/<arch>/*-<versao>-* --clobber
     (so os arquivos com a versao no nome; nmr5_rtu e nmr5_rtu_runtime/ nao vao)
  O GitHub Actions so roda verificacoes leves; nenhum pacote e gerado la.
