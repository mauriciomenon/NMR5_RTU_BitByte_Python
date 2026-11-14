## Downloads

Todos os arquivos embutem o CPython, o PyQt6 e o Qt: nao e preciso instalar Python.

| Sistema | Arquivo | Como usar |
| --- | --- | --- |
| Windows 11 amd64/arm64 | `...-w11-<arch>-installer.exe` | Instala em Arquivos de Programas, cria atalho no menu Iniciar e desinstalador. |
| Windows 11 amd64/arm64 | `...-w11-<arch>.exe` | Arquivo unico, duplo clique. |
| Windows 11 amd64/arm64 | `...-w11-<arch>.zip` | Extrair e abrir `nmr5_rtu\nmr5_rtu.exe`. |
| Debian 13 amd64/arm64 | `...-debian-<arch>.deb` | `sudo apt install ./<arquivo>.deb`, depois `nmr5_rtu`. |
| Debian 13 amd64/arm64 | `...-debian-<arch>` | Arquivo unico: `chmod +x` e executar. |
| Debian 13 amd64/arm64 | `...-debian-<arch>.zip` | Extrair e executar `./nmr5_rtu`. |
| macOS arm64/amd64 (x86_64) | `...-macos-<arch>.dmg` ou `.zip` | Abrir `NMR5 RTU.app`. |

Confira os downloads com `SHA256SUMS` (`sha256sum -c SHA256SUMS --ignore-missing`).

## Assinatura

- macOS: o app tem somente assinatura ad-hoc, nao e assinado com Developer ID nem notarizado pela Apple.
  Na primeira abertura o Gatekeeper bloqueia: clique com o botao direito em `NMR5 RTU.app` e escolha Abrir,
  ou rode `xattr -dr com.apple.quarantine "/Applications/NMR5 RTU.app"`.
- Windows: os `.exe` nao tem assinatura Authenticode; o SmartScreen pode pedir "Mais informacoes" e
  "Executar assim mesmo".
