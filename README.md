# Bitcoin Wallet Tracker

Python приложение для отслеживания баланса и транзакций Bitcoin кошельков.

## Возможности

* Проверка баланса Bitcoin кошелька по адресу
* Отображение последних транзакций
* Поддержка трех форматов адресов: P2PKH (1...), P2SH (3...), Bech32 (bc1...)
* Три источника данных с автоматическим переключением: Blockchain.com, Blockchair.com, Mempool.space
* Отображение текущей цены Bitcoin в USD, RUB, EUR, GBP
* Конвертация сатоши в BTC

## Установка

```bash
git clone https://github.com/Porosenok2011/bitcoin-wallet-tracker.git
cd bitcoin-wallet-tracker
pip install -r requirements.txt


