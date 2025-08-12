# Binance Futures Precision Trading Bot

A Python-based precision-safe trading bot for Binance Futures Testnet and Live environments.  
It automatically adjusts order quantities and prices according to symbol-specific step sizes and tick sizes, supports multiple order types, and allows setting leverage and margin types.

---

## Features

- Auto-adjust quantity and price based on Binance Futures symbol filters  
- Supports order types: `MARKET`, `LIMIT`, `STOP_MARKET`, `STOP` (stop-limit)  
- Set leverage and margin type (`ISOLATED`/`CROSSED`)  
- Works with Binance Futures Testnet and Live accounts  
- Detailed logging for order activities and errors  
- CLI-based interaction for quick manual trading  

---

## Requirements

- Python 3.8 or higher  
- `python-binance` library  
- `python-dotenv` for environment variable management  

---

## Installation

1. Clone the repository:

   ```bash
   git clone <repository_url>
   cd binance-trading-bot



git clone <[repository_url](https://github.com/poonamdxt06/binance-trading-bot)>
cd binance-trading-bot


Create a virtual environment and activate it:
python -m venv my-env
# Windows
my-env\Scripts\activate
# Linux/macOS
source my-env/bin/activate


Install dependencies:
pip install -r requirements.txt


Create a .env file in the project root and add your API credentials:
API_KEY=your_binance_api_key
API_SECRET=your_binance_api_secret
TESTNET=True


Usage
Run the bot:
python bot.py run
Follow the CLI prompts:

Enter symbol ( CYBERUSDT)

Set leverage (default 20)

Choose margin type (ISOLATED or CROSSED) or leave blank

Select side (BUY or SELL)

Specify quantity

Select order type (MARKET, LIMIT, STOP_MARKET, STOP)

Provide prices if required (for LIMIT, STOP orders)

Notes
Use Testnet for practice and development to avoid real financial risk.

For Live trading, ensure your API keys have appropriate permissions and IP restrictions.

Keep your .env file secret and never commit it to public repositories.

Logging
All bot activities and errors are logged to trading.log for review and debugging.

Disclaimer
This bot is for educational and experimental purposes only. Trading cryptocurrencies involves risk, and you should use this bot at your own risk. The author is not responsible for any losses incurred.

License
MIT License

---


