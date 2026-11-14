# Extrato da base SCADA NMR5 (2026-07-14 DB4.accdb)

Tabelas exportadas sem alteracao (CSV UTF-8, separador virgula) da base `2026-07-14 DB4.accdb` do SCADA NMR5,
lida em modo somente leitura pelo provedor `Microsoft.ACE.OLEDB.16.0` em 2026-11-13. A base completa (287 tabelas,
115 MB) nao esta no repositorio.

| Arquivo | Linhas | Conteudo |
|---|---|---|
| `RANGER_SORTU.csv` | 100 | UTRs: nome (`RTUNAM`), numero logico (`RTUNUM`), canal (`CHANUM`), endereco fisico no canal (`PHYADD`), protocolo, IPs |
| `RANGER_SOPCP.csv` | 256 | Canais/portas de comunicacao (`CHANUM`) |
| `RANGER_SOIEC.csv` | 87 | Parametros IEC 60870-5-104 por UTR (`RTUNO`) |
| `RANGER_SOSCOM.csv` | 18 | Varreduras de comunicacao por UTR |
| `RANGER_SOSTAT.csv` | 36754 | Pontos digitais (status) por UTR |
| `RANGER_SOANLG.csv` | 4460 | Pontos analogicos por UTR (unidades com `°C`, `m³`) |
| `RANGER_SOACCU.csv` | 27 | Acumuladores |
| `RANGER_SOPSCT.csv` | 788 | Pontos de controle |

## Relacao com a tabela "Localizacao das UTRs" do app

- Coluna `Logic` = `RANGER_SORTU.RTUNUM` (64 de 64 UTRs conferem).
- Coluna `Link` = `RANGER_SORTU.PHYADD`, o endereco fisico da UTR no seu canal (63 de 64 conferem em 2026-11-13;
  a divergencia era a UTR506-1).
- Os campos de localizacao (painel, local, unidade, cota, eixo) nao existem na base.
