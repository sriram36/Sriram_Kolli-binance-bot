# 🚀 Binance Futures Trading Bot

A CLI-based trading bot for Binance USDT-M Futures with multiple order types, validation, and logging.

## 📋 Features

**Core Orders:**
- ✅ Market Orders - Execute immediately at market price
- ✅ Limit Orders - Execute at specified price or better

**Advanced Orders:**
- ✅ Stop-Limit Orders - Trigger limit orders when stop price is hit
- ✅ OCO Orders - One-Cancels-the-Other (take-profit + stop-loss)
- ✅ TWAP Orders - Split large orders over time
- ✅ Grid Trading - Automated buy-low/sell-high

## 🚀 Quick Start

### 1. Setup
```bash
# Windows
setup.bat

# Linux/Mac  
chmod +x setup.sh && ./setup.sh
```

### 2. Configure API Keys
Create `.env` file:
```env
BINANCE_API_KEY=your_api_key_here
BINANCE_SECRET_KEY=your_secret_key_here
BINANCE_TESTNET=True
```

### 3. Run Bot
```bash
# Interactive mode (recommended)
python src/bot.py --interactive

# Help
python src/bot.py help
```

## 📖 Usage Examples

**Basic Orders:**
```bash
# Market order
python src/market_orders.py BTCUSDT BUY 0.01

# Limit order
python src/limit_orders.py place BTCUSDT --side BUY --quantity 0.01 --price 50000
```

**Advanced Orders:**
```bash
# OCO order
python src/advanced/oco.py place BTCUSDT --side SELL --quantity 0.01 --stop-price 45000 --limit-price 55000

# TWAP order
python src/advanced/twap.py create BTCUSDT --side BUY --quantity 0.1 --intervals 10 --timeframe 3600

# Grid trading
python src/advanced/grid.py create BTCUSDT --base-price 50000 --levels 5 --spread 2 --quantity 0.01
```

## 📁 Project Structure
```
src/
├── bot.py                    # Main bot interface
├── market_orders.py          # Market order logic
├── limit_orders.py           # Limit order logic
├── advanced/                 # Advanced order types
│   ├── oco.py               # OCO orders
│   ├── twap.py              # TWAP strategy
│   ├── grid.py              # Grid trading
│   └── stop_limit.py        # Stop-limit orders
└── utils/                   # Utilities (validation, logging, etc.)
```

## 🧪 Testing
```bash
# Run all tests
python test_bot.py

# Run manual tests
python test_bot.py manual
```

## 🔧 Configuration

Edit `.env` file:
```env
BINANCE_API_KEY=your_key
BINANCE_SECRET_KEY=your_secret
BINANCE_TESTNET=True          # Use testnet for safety
DEFAULT_SYMBOL=BTCUSDT        # Default trading pair
DEFAULT_QUANTITY=0.001        # Default order size
```

## 📊 Logging

All activities are logged to `logs/bot.log`:
```
2025-08-09 21:16:48 - BinanceClient - INFO - Connected to Binance Testnet
2025-08-09 21:18:57 - Validator - DEBUG - Symbol BTCUSDT validated successfully
```

## ⚠️ Important Notes

- **Start with testnet** (`BINANCE_TESTNET=True`)
- **Test with small amounts** first
- **Never invest more than you can afford to lose**
- **Monitor all trades actively**

## 📄 License
MIT License - see [LICENSE](LICENSE) file for details.

---

**Quick Commands:**
```bash
python src/bot.py --interactive     # Interactive mode
python src/bot.py account          # Account info  
python src/bot.py help             # Show help
python test_bot.py                 # Run tests
```
