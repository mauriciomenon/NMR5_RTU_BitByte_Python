# Recovery Backlog

- Confirmar com fonte operacional se o raw analogico deve permanecer `0..32767` para todos os equipamentos ou se precisa virar configuracao.
- Avaliar `QSortFilterProxyModel` ou carga assincrona apenas se as tabelas crescerem a ponto de causar atraso perceptivel; com o volume atual, manter caminho simples.
- Planejar migracao de `hdiutil create` para o sucessor indicado pela Apple (`diskutil image create`) nos scripts de empacotamento macOS; hoje o aviso de deprecacao e cosmetico e o `.dmg` gerado verifica com checksum valido.
