# tools/sfx - executavel de arquivo unico

Transforma a pasta do app (PyInstaller `--onedir`) em UM arquivo que abre com duplo clique.
Mesmo formato usado nos tres repositorios NMR5 RTU BitByte (Java, Python, C++).

## Windows (.exe)

Formato do arquivo final:

```
[launcher exe][zip do app][utf8 "cacheId|exeRelPath"][u32 cfgLen][u64 zipLen]["NMR5SFX1"]
```

- `cacheId` ja inclui os 12 primeiros hex do SHA-256 do zip (`<id>-<sha12>`).
- Na primeira execucao o launcher extrai o zip com `System32\tar.exe` para
  `%LOCALAPPDATA%\NMR5_RTU_cache\<cacheId>` e inicia `exeRelPath`. Nas seguintes confere se todo arquivo
  do zip existe la com o mesmo tamanho (senao extrai de novo) e inicia.
- Depois de iniciar o app, apaga `<cache>\<prefixo>*`, onde prefixo = `cacheId` sem o trecho final
  `-<versao>-<sha12>` (ex.: `nmr5-rtu-bitbyte-java-minimo` para `nmr5-rtu-bitbyte-java-minimo-7.4.0-<sha12>`):
  outras versoes do mesmo app e variante; uma variante nao apaga a outra. Apaga tambem as pastas dos nomes
  antigos (`nmr5-rtu-*`, que inclui `nmr5-rtu-pyqt-*`, e `BitByte-*`), nunca uma pasta `nmr5-rtu-bitbyte-*`
  de outro app. Nunca apaga a pasta atual, pastas em uso (o app aberto impede renomear), extracoes em
  andamento (`.tmp-`) nem links.
- Launcher e subsistema GUI: nao abre console. Argumentos sao repassados ao app.
- Para liberar espaco ou forcar nova extracao: apagar `%LOCALAPPDATA%\NMR5_RTU_cache`.

Arquivos:

| Arquivo | Funcao |
|---------|--------|
| `sfx_launcher.cpp` | Fonte do launcher (Win32, C++20, CRT estatico /MT); identico nos tres repositorios |
| `bin/nmr5_sfx_launcher-amd64.exe`, `bin/nmr5_sfx_launcher-arm64.exe` | Launcher PRE-COMPILADO com o icone do app (commitado) |
| `make_single_exe.ps1` | Junta launcher + zip + rodape. So precisa de PowerShell |
| `copy_version_resource.ps1` | Copia a informacao de versao do exe do app para o exe unico |
| `build_launcher.ps1` | Recompila o launcher com MSVC (vswhere + vcvarsall) |

Uso (feito por `scripts\python\build_python_w11.ps1`):

```powershell
pwsh -File tools\sfx\make_single_exe.ps1 -Launcher tools\sfx\bin\nmr5_sfx_launcher-amd64.exe `
  -Zip app.zip -CacheId nmr5-rtu-bitbyte-python-1.0.0 `
  -ExeRel nmr5-rtu-bitbyte-python\nmr5-rtu-bitbyte-python.exe -Out single.exe `
  -VersionFrom nmr5-rtu-bitbyte-python\nmr5-rtu-bitbyte-python.exe
```

Quando recompilar o launcher (`build_launcher.ps1 -Arch amd64` e `-Arch arm64`):

- `sfx_launcher.cpp` mudou;
- o icone `assets\process-icon1.ico` mudou;
- atualizacao de seguranca do MSVC/CRT que se queira incorporar.

Requer Visual Studio com a carga de trabalho C++ (e as ferramentas ARM64 para `-Arch arm64`).
O empacotamento normal (`build_w11_*.ps1`) NAO precisa de compilador.

## Linux (.run)

`make_run.sh <id> <exe_rel> <src_parent> <src_name> <out.run>` gera
`run_header.sh` (com `@ID@` e `@EXE_REL@` preenchidos) + payload tar.gz. O payload leva o manifesto
`.nmr5-manifest` (uma linha `<tamanho> <caminho>` por arquivo).
Na primeira execucao extrai para `${XDG_CACHE_HOME:-~/.cache}/nmr5_rtu/<id>-<sha12>` e faz `exec` do app.
Nas seguintes confere a pasta contra o manifesto (arquivo faltando ou com outro tamanho: extrai de novo) e
apaga as extracoes de outras versoes do mesmo app que nao estejam em uso.
Para forcar nova extracao: apagar `~/.cache/nmr5_rtu`.
