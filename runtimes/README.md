# Runtimes

Instaladores de runtime para quem precisa executar o NMR5 RTU BitByte (Python) a partir do
codigo fonte. Os produtos de `dist/` (`.exe`, `.zip`, `.run` e `.deb`)
sao feitos com PyInstaller e ja embutem Python e Qt: nao precisam de nada
desta pasta.

## Windows: Python 3.13.17

Serie do Python minimo suportado (3.13). A 3.13.17 e a ultima versao 3.13 com
instalador Windows publicado; a 3.13.18 saiu somente como codigo fonte.

| Arquivo | Tamanho (bytes) | SHA-256 | URL oficial |
| --- | --- | --- | --- |
| `windows-amd64/python-3.13.17-amd64.exe` | 29941280 | `5da012101ba2e17113a9a1cd901e9ce1441086f2b7ecb5de06ec94163899a190` | `https://www.python.org/ftp/python/3.13.17/python-3.13.17-amd64.exe` |
| `windows-arm64/python-3.13.17-arm64.exe` | 29247032 | `3089a1977c32b26f5078e5a7d0285b7a861b8c96250c5dac3b6af59fbe9e9a75` | `https://www.python.org/ftp/python/3.13.17/python-3.13.17-arm64.exe` |

- Origem: python.org (Python Software Foundation), baixado em 2026-11-13.
- Verificacao feita: SHA-256 local igual ao campo `sha256_sum` publicado pela
  API oficial `https://www.python.org/api/v2/downloads/release_file/?release=1167`
  e assinatura Authenticode valida, assinante
  `CN=Python Software Foundation, O=Python Software Foundation, L=Beaverton, S=Oregon, C=US`
  (thumbprint `BC3C0F36FC89EE2CAB2F6A91C724C8C0DB625032`).
- O bundle Sigstore de cada arquivo fica na mesma URL com sufixo `.sigstore`;
  nao foi verificado aqui.
- Licenca: Python Software Foundation License Version 2
  (`https://docs.python.org/3.13/license.html`).

Conferir de novo em PowerShell:

```powershell
Get-FileHash -Algorithm SHA256 runtimes\windows-amd64\python-3.13.17-amd64.exe
Get-AuthenticodeSignature runtimes\windows-amd64\python-3.13.17-amd64.exe
```

Executar do fonte depois de instalar o Python:

```powershell
py -3.13 -m pip install "PyQt6>=6.12,<7"
py -3.13 SCADA_NMR5_tool.py
```

Com `uv` instalado, `uv run python SCADA_NMR5_tool.py` dispensa o instalador:
o `uv` baixa o Python sozinho.

## Debian: pacotes apt

No Debian os runtimes sao pacotes do sistema, entao nenhum `.deb` de terceiros
e guardado aqui.

O `.deb` do app declara as dependencias em `Depends`; `sudo apt install ./<arquivo>.deb`
resolve tudo. Lista medida em Debian 13 amd64 (2026-11-13), definida em
`deb_qt_depends` de `scripts/python/lib/build_common.sh`:

```text
libc6 (>= versao do host de build), libdbus-1-3, libegl1, libfontconfig1,
libfreetype6, libgl1, libglib2.0-0t64 | libglib2.0-0, libwayland-client0,
libwayland-cursor0, libwayland-egl1, libx11-6, libx11-xcb1, libxcb1,
libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-randr0,
libxcb-render0, libxcb-render-util0, libxcb-shape0, libxcb-shm0, libxcb-sync1,
libxcb-util1, libxcb-xfixes0, libxcb-xkb1, libxkbcommon0, libxkbcommon-x11-0
```

Como a lista foi medida:

- `objdump -p` (entradas `NEEDED`) nas bibliotecas Qt e nos plugins de
  plataforma `libqxcb.so` e `libqwayland.so` dentro de
  `dist/debian/amd64/nmr5-rtu-bitbyte-python_runtime/_internal/PyQt6/Qt6/`, com cada
  biblioteca mapeada para o pacote por `dpkg -S`.
- `ldd` em todos os ELF do pacote: `libEGL`, `libGL`, `libwayland-*` e
  `libxcb.so.1` nunca sao embutidos pelo PyInstaller. As demais bibliotecas da
  lista so sao embutidas quando existem no host de build, por isso tambem
  ficam no `Depends`.

Para o `.run` ou o `.zip` (sem `.deb`) basta o que o PyInstaller nunca
embute:

```bash
sudo apt install libegl1 libgl1 libxcb1 libwayland-client0 libwayland-cursor0 libwayland-egl1
```

Executar do fonte em Debian 13:

```bash
sudo apt install python3 python3-venv libegl1 libgl1 libxkbcommon0 libfontconfig1 libglib2.0-0t64 libdbus-1-3 libxcb-cursor0 libxkbcommon-x11-0
curl -LsSf https://astral.sh/uv/install.sh | sh
uv run python SCADA_NMR5_tool.py
```
