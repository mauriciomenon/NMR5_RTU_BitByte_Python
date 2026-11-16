NMR5 RTU BitByte (Python) - BUILD, PRODUTOS E LIMPEZA
=====================================================
Guia pratico de build. O README.md descreve o app; este arquivo diz onde clicar e onde fica cada coisa.
Versao: pyproject.toml (fonte unica). Empacotamento: PyInstaller (Nuitka e opcional).
Nomes: todo produto comeca com nmr5-rtu-bitbyte-python (funcao + linguagem); na tela o app se chama
"NMR5 RTU BitByte (Python)". As versoes Java e C++ usam -java e -cpp e podem ficar instaladas junto.


1. REGRAS (valem para todos os comandos abaixo)
-----------------------------------------------
- Um comando por sistema e arquitetura. Ele faz tudo: baixa as ferramentas fixadas, roda o pytest,
  gera os pacotes e so no fim troca dist/<os>/<arch>/. Se algo falhar, os produtos anteriores ficam
  intactos em dist/.
- Commite antes. Com alteracao nao commitada o comando para (codigo 2) e mostra os arquivos. Ele imprime
  "Source: <tag>-<n>-g<commit>": esse e o commit que esta dentro do pacote.
- Sem build cruzado: cada pacote e gerado no proprio sistema/arquitetura.
- Debian pelo WSL: SEMPRE num clone no disco do Linux (ex.: ~/src/NMR5_RTU_BitByte_Python). Na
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
  Debian 13 amd64 a partir do Windows (WSL), um comando:
                     pwsh -NoProfile -File .\build_debian_amd64_wsl.ps1   -> dist\debian\amd64\
                     (clone em ~/src/<repo> no disco do Linux, mesmo commit, build la, copia de volta
                      conferindo o sha256 de cada arquivo; vale a ultima linha "Source:", do Windows: o
                      clone Linux so busca o commit, entao o "Source:" do meio do log pode citar uma tag velha)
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
  Windows:  .\clean.ps1          apaga build\, build.stage.*\, dist\.stage\, __pycache__\, .pytest_cache\,
                                 .ruff_cache\
            .\clean.ps1 -Dist    idem e tambem dist\ (todos os produtos, inclusive nuitka\)
  Linux/mac: ./clean.sh          idem
             ./clean.sh --dist   idem e tambem dist/
  .venv\ e .tools\ nunca sao apagados; apague a mao para recomecar do zero.
  O build completo (secao 2) ja comeca limpo e nao deixa intermediarios: depois dele, fora do git, sobram
  so dist\, .tools\ e .venv\ (git status --short --ignored). clean so e preciso para liberar espaco.


4. ONDE FICA CADA PRODUTO
-------------------------
<p> = nmr5-rtu-bitbyte-python-<versao>

Windows - dist\w11\<arch>\
  <p>-w11-<arch>.exe            EXECUTAVEL unico: duplo clique, sem instalar. Na primeira execucao extrai o
                                app para %LOCALAPPDATA%\NMR5_RTU_cache\<p>-<hash>\; nas seguintes confere a
                                pasta e abre direto. Extracoes de versoes antigas deste app e as pastas
                                dos nomes antigos (nmr5-rtu-*, nmr5-rtu-pyqt-*, BitByte-*) sao apagadas
                                sozinhas quando nao estao em uso.
                                Para liberar espaco: apagar %LOCALAPPDATA%\NMR5_RTU_cache.
  <p>-w11-<arch>-installer.exe  INSTALADOR: instala em C:\Program Files\NMR5 RTU BitByte (Python)\, cria
                                "NMR5 RTU BitByte (Python)" no menu Iniciar; desinstalar por
                                Configuracoes > Apps. Uma versao anterior e atualizada no mesmo lugar (feche o
                                app antes). Se existir a instalacao antiga (nmr5-rtu-pyqt), ela e
                                desinstalada antes.
  <p>-w11-<arch>.zip            pasta do app; executavel:
                                nmr5-rtu-bitbyte-python\nmr5-rtu-bitbyte-python.exe

Debian - dist/debian/<arch>/
  <p>-debian-<arch>.run   EXECUTAVEL unico: chmod +x e rodar. Extrai uma vez para
                          ~/.cache/nmr5_rtu/<p>-<hash>/ (para liberar espaco: apagar ~/.cache/nmr5_rtu).
  <p>-debian-<arch>.zip   launcher nmr5-rtu-bitbyte-python + pasta nmr5-rtu-bitbyte-python_runtime/.
  <p>-debian-<arch>.deb   PACOTE nmr5-rtu-bitbyte-python: sudo apt install ./<arquivo>.deb
                          instala /opt/nmr5-rtu-bitbyte-python/, o comando /usr/bin/nmr5-rtu-bitbyte-python
                          e a entrada "NMR5 RTU BitByte (Python)" no menu. Substitui o pacote antigo
                          nmr5-rtu-pyqt (Conflicts/Replaces/Provides). Nao colide com o .deb do C++
                          (nmr5-rtu-bitbyte-cpp) nem com o do Java.
  nmr5-rtu-bitbyte-python e nmr5-rtu-bitbyte-python_runtime/
                          a mesma pasta do zip, aberta (uso local; nao vai para o release).

macOS - dist/macos/<arch>/   NMR5 RTU BitByte (Python).app, .zip e .dmg (sem assinatura Developer ID).
Arch  - dist/arch/<arch>/    .run, .zip e .tar.zst (mesma arvore /opt, /usr/bin e menu do .deb).
Nuitka (opcional, scripts/python/build_python_nuitka_*): dist/<os>/<arch>/nuitka/ (preservado pelo build da secao 2);
  nomes nmr5-rtu-bitbyte-python-nuitka*.


5. PASTAS DE TRABALHO (podem ser apagadas; o build recria)
----------------------------------------------------------
  .venv\                 ambiente Python do uv (dependencias do uv.lock)
  .tools\                uv, CPython de build e NSIS fixados
  build\, build.stage.<pid>\   arquivos do PyInstaller (apagados no fim do build)
  dist\.stage\           pacotes sendo montados antes de irem para dist\<os>\<arch>\ (apagada no fim)
  cache do uv            %TEMP%\hitachi-nmr5-uv-cache (Windows), /tmp/hitachi-nmr5-uv-cache (Linux)

  A versao C++ nao fica mais neste repo (pasta cpp\ removida na 1.1.0):
  https://github.com/mauriciomenon/NMR5_RTU_BitByte_Cpp


6. ONDE ESTA A CHAMADA DO EMPACOTADOR (cadeia de scripts)
---------------------------------------------------------
Windows:
  build_w11_<arch>.ps1
   -> scripts\python\build_shortcut_w11.ps1   confere host e arvore, baixa uv/CPython/NSIS, limpa,
                                              uv sync, pytest
   -> scripts\python\build_python_w11.ps1     PyInstaller (onedir), zip, exe unico
                                              (tools\sfx\make_single_exe.ps1 + launcher pronto em
                                              tools\sfx\bin\), instalador
                                              (scripts\python\nmr5_rtu_installer.nsi)
Debian / Arch / macOS:
  build_<os>_<arch>.sh
   -> scripts/python/build_shortcut.sh        mesmo papel no Linux/mac
   -> scripts/python/build_python_<os>.sh     PyInstaller (onedir), .run (tools/sfx/make_run.sh), zip,
                                              dpkg-deb (Debian), dmg (macOS)
  Funcoes comuns: scripts/python/lib/build_common.sh. Dependencias: pyproject.toml + uv.lock.
  Versoes fixadas das ferramentas: tools/versions.env. Nao ha compilador C no build PyInstaller;
  o Nuitka usa MSVC (Windows) ou gcc (Linux).
  tools/sfx/ e o launcher de arquivo unico, igual nos tres repos (Java, Python, C++). O launcher Windows
  ja vem compilado; so recompilar (tools\sfx\build_launcher.ps1, precisa do Visual Studio) se o
  sfx_launcher.cpp ou o icone mudar. Detalhes: tools/sfx/README.md.


7. SCRIPTS DE DESENVOLVIMENTO (nao usar para release)
-----------------------------------------------------
  Ficam em scripts/python/ (na raiz so os atalhos da secao 2 e clean.*); rodar de la, a partir de
  qualquer pasta (cada script acha a raiz do repo sozinho):
  scripts/python/build_python_<os>.*, build_run_python_<os>.*   so o build (sem bootstrap, sem testes) /
                                                                build e abrir
  scripts/python/build_python_nuitka_*, build_run_python_nuitka_*   variante Nuitka opcional
  uv run python SCADA_NMR5_tool.py              roda o app direto do fonte (Sobre mostra "build dev")

  Numero e data do build: os scripts de build gravam build_info.json ({"build": N, "date": AAAA-MM-DD})
  ao lado do app empacotado; N = git rev-list --count HEAD, data em UTC. O Sobre mostra
  "Versao <x.y.z> - build N (AAAA-MM-DD)"; sem esse arquivo, "build dev". No Windows N tambem e o 4o
  numero da versao do exe (Propriedades > Detalhes).


8. RELEASE
----------
  1. Build completo em cada maquina (secao 2), a partir do mesmo commit.
  2. git tag -a v<versao> -m "<versao>" && git push origin v<versao>
  3. gh release create v<versao> --title "NMR5 RTU BitByte (Python) <versao>" --notes-file <secao da versao do CHANGELOG.md>
  4. gh release upload v<versao> dist/<os>/<arch>/*-<versao>-* --clobber
     (so os arquivos com a versao no nome; o launcher e a pasta _runtime/ nao vao)
  O GitHub Actions so roda verificacoes leves; nenhum pacote e gerado la.
