"""
Bitcoin Wallet Tracker
"""

import requests
import json
from typing import Dict, Optional, List
from datetime import datetime
import sys
import time


class BitcoinWalletTracker:

    def __init__(self):
        self.apis = [
            self._get_balance_blockchain,
            self._get_balance_blockchair,
            self._get_balance_mempool
        ]
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        self.timeout = 10

    def validate_address(self, address: str) -> bool:
        if not address:
            return False

        address = address.strip()

        if address.startswith('1') and 26 <= len(address) <= 35:
            return True
        elif address.startswith('3') and 26 <= len(address) <= 35:
            return True
        elif address.startswith('bc1') and 42 <= len(address) <= 62:
            return True
        else:
            return False

    def _get_balance_blockchain(self, address: str) -> Optional[Dict]:
        try:
            url = f"https://blockchain.info/rawaddr/{address}"
            response = requests.get(url, headers=self.headers, timeout=self.timeout)

            if response.status_code == 200:
                data = response.json()

                return {
                    'address': address,
                    'balance_btc': data.get('final_balance', 0) / 100000000,
                    'balance_satoshi': data.get('final_balance', 0),
                    'total_received': data.get('total_received', 0) / 100000000,
                    'total_sent': data.get('total_sent', 0) / 100000000,
                    'n_tx': data.get('n_tx', 0),
                    'source': 'Blockchain.com'
                }
        except requests.exceptions.Timeout:
            print("   Blockchain.com: таймаут")
        except requests.exceptions.ConnectionError:
            print("   Blockchain.com: ошибка соединения")
        except Exception as e:
            print(f"   Blockchain.com: {str(e)[:50]}")

        return None

    def _get_balance_blockchair(self, address: str) -> Optional[Dict]:
        try:
            url = f"https://api.blockchair.com/bitcoin/dashboards/address/{address}"
            params = {'transaction_details': 'false'}
            response = requests.get(url, headers=self.headers, params=params, timeout=self.timeout)

            if response.status_code == 200:
                data = response.json()
                address_data = data.get('data', {}).get(address, {})

                if address_data:
                    balance_satoshi = address_data.get('balance', 0)
                    return {
                        'address': address,
                        'balance_btc': balance_satoshi / 100000000,
                        'balance_satoshi': balance_satoshi,
                        'total_received': address_data.get('received', 0) / 100000000,
                        'total_sent': address_data.get('spent', 0) / 100000000,
                        'n_tx': address_data.get('transaction_count', 0),
                        'source': 'Blockchair.com'
                    }
        except requests.exceptions.Timeout:
            print("   Blockchair: таймаут")
        except Exception as e:
            print(f"   Blockchair: {str(e)[:50]}")

        return None

    def _get_balance_mempool(self, address: str) -> Optional[Dict]:
        try:
            url = f"https://mempool.space/api/address/{address}"
            response = requests.get(url, headers=self.headers, timeout=self.timeout)

            if response.status_code == 200:
                data = response.json()
                balance_satoshi = data.get('chain_stats', {}).get('funded_txo_sum', 0) - \
                                  data.get('chain_stats', {}).get('spent_txo_sum', 0)

                return {
                    'address': address,
                    'balance_btc': balance_satoshi / 100000000,
                    'balance_satoshi': balance_satoshi,
                    'total_received': data.get('chain_stats', {}).get('funded_txo_sum', 0) / 100000000,
                    'total_sent': data.get('chain_stats', {}).get('spent_txo_sum', 0) / 100000000,
                    'n_tx': data.get('chain_stats', {}).get('tx_count', 0),
                    'source': 'Mempool.space'
                }
        except Exception:
            pass

        return None

    def get_balance(self, address: str) -> Optional[Dict]:
        print("   Подключение...")

        for api in self.apis:
            result = api(address)
            if result:
                print(f"   Данные получены через {result['source']}")
                return result
            time.sleep(0.5)

        return None

    def get_transactions(self, address: str, limit: int = 5) -> List[Dict]:
        try:
            url = f"https://mempool.space/api/address/{address}/txs"
            response = requests.get(url, timeout=self.timeout)

            if response.status_code == 200:
                transactions = response.json()[:limit]
                result = []

                for tx in transactions:
                    is_input = False
                    for vin in tx.get('vin', []):
                        if vin.get('prevout', {}).get('scriptpubkey_address') == address:
                            is_input = True
                            break

                    value = 0
                    for vout in tx.get('vout', []):
                        if vout.get('scriptpubkey_address') == address:
                            value += vout.get('value', 0)

                    result.append({
                        'hash': tx.get('txid'),
                        'time': datetime.fromtimestamp(tx.get('status', {}).get('block_time', 0)).strftime(
                            '%Y-%m-%d %H:%M:%S') if tx.get('status', {}).get('block_time') else 'Неподтверждена',
                        'type': 'Исходящая' if is_input else 'Входящая',
                        'value_btc': value,
                        'confirmations': tx.get('status', {}).get('confirmed', False)
                    })

                return result
        except Exception as e:
            print(f"   Не удалось загрузить транзакции: {str(e)[:50]}")

        return []

    def display_wallet_info(self, data: Dict, transactions: List[Dict] = None):
        print("\n" + "=" * 65)
        print(f"ИНФОРМАЦИЯ О КОШЕЛЬКЕ")
        print("=" * 65)
        print(f"Адрес: {data['address'][:20]}...{data['address'][-10:]}")
        print(f"Источник: {data['source']}")
        print("-" * 65)
        print(f"Текущий баланс: {data['balance_btc']:.8f} BTC")
        print(f"В сатоши: {data['balance_satoshi']:,} sat")
        print(f"Всего получено: {data['total_received']:.8f} BTC")
        print(f"Всего отправлено: {data['total_sent']:.8f} BTC")
        print(f"Количество транзакций: {data['n_tx']}")
        print("=" * 65)

        if transactions:
            print("\nПОСЛЕДНИЕ ТРАНЗАКЦИИ:")
            print("-" * 65)
            for i, tx in enumerate(transactions, 1):
                print(f"\n{i}. Хеш: {tx['hash'][:20]}...{tx['hash'][-10:]}")
                print(f"   Дата: {tx['time']}")
                print(f"   Тип: {tx['type']}")
                print(f"   Сумма: {tx['value_btc']:.8f} BTC")
                print(f"   Статус: {'Подтверждена' if tx['confirmations'] else 'Ожидает'}")
            print("-" * 65)

    def track_wallet(self, address: str, show_transactions: bool = True):
        address = address.strip()

        if not self.validate_address(address):
            print(f"\nОшибка: Неверный формат Bitcoin адреса")
            print(f"   Введено: {address}")
            print("   Поддерживаемые форматы:")
            print("   - P2PKH: 1... (26-35 символов)")
            print("   - P2SH: 3... (26-35 символов)")
            print("   - Bech32: bc1... (42-62 символа)")
            return None

        print(f"\nПоиск информации по адресу: {address[:20]}...{address[-10:]}")

        data = self.get_balance(address)

        if not data:
            print("\nНе удалось получить информацию о кошельке")
            print("   Возможные причины:")
            print("   - Неверный адрес")
            print("   - Кошелек неактивен (нет транзакций)")
            print("   - Проблемы с интернет-соединением")
            return None

        transactions = None
        if show_transactions and data['n_tx'] > 0:
            print("   Загрузка транзакций...")
            transactions = self.get_transactions(address)

        self.display_wallet_info(data, transactions)

        return data


class BitcoinPriceTracker:

    @staticmethod
    def get_current_price(currency: str = 'usd') -> Optional[Dict]:
        try:
            url = "https://api.coingecko.com/api/v3/simple/price"
            params = {
                'ids': 'bitcoin',
                'vs_currencies': 'usd,rub,eur,gbp',
                'include_24hr_change': 'true'
            }

            response = requests.get(url, params=params, timeout=10)

            if response.status_code == 200:
                data = response.json()
                btc = data.get('bitcoin', {})
                return {
                    'usd': btc.get('usd', 0),
                    'rub': btc.get('rub', 0),
                    'eur': btc.get('eur', 0),
                    'gbp': btc.get('gbp', 0),
                    'usd_24h_change': btc.get('usd_24h_change', 0)
                }
        except Exception:
            pass

        return None

    @staticmethod
    def display_price():
        price = BitcoinPriceTracker.get_current_price()

        if price:
            print("\n" + "=" * 50)
            print("ТЕКУЩАЯ ЦЕНА BITCOIN")
            print("=" * 50)
            change = price['usd_24h_change']
            change_symbol = "+" if change > 0 else ""
            print(f"USD: ${price['usd']:,.0f} ({change_symbol}{change:.2f}%)")
            print(f"RUB: {price['rub']:,.0f} ₽")
            print(f"EUR: €{price['eur']:,.0f}")
            print(f"GBP: £{price['gbp']:,.0f}")
            print("=" * 50)
        else:
            print("Не удалось получить цену BTC")


def main():
    tracker = BitcoinWalletTracker()

    print("\n" + "=" * 65)
    print("         BITCOIN WALLET TRACKER         ")
    print("=" * 65)

    while True:
        print("\nМЕНЮ:")
        print("1. Проверить баланс кошелька")
        print("2. Показать текущую цену Bitcoin")
        print("3. Примеры адресов")
        print("4. Выход")

        choice = input("\nВыберите действие (1-4): ").strip()

        if choice == '1':
            address = input("\nВведите Bitcoin адрес: ").strip()
            if address:
                show_tx = input("Показать транзакции? (y/n): ").lower() == 'y'
                tracker.track_wallet(address, show_tx)
            else:
                print("Адрес не может быть пустым")

        elif choice == '2':
            BitcoinPriceTracker.display_price()

        elif choice == '3':
            print("\nПРИМЕРЫ АДРЕСОВ:")
            print("1. P2PKH: 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa")
            print("2. P2SH: 3J98t1WpEZ73CNmQviecrnyiWrnqRhWNLy")
            print("3. Bech32: bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq")

        elif choice == '4':
            print("\nДо свидания!")
            sys.exit(0)

        else:
            print("Неверный выбор. Введите 1-4")


if __name__ == "__main__":
    main()