@echo off
echo 🚀 Setting up Binance Futures Trading Bot...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from https://python.org
    pause
    exit /b 1
)

echo ✅ Python found
python --version

REM Create virtual environment
echo.
echo 📦 Creating virtual environment...
python -m venv venv

REM Activate virtual environment
echo.
echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo.
echo 📈 Upgrading pip...
python -m pip install --upgrade pip

REM Install dependencies
echo.
echo 📚 Installing dependencies...
pip install -r requirements.txt

REM Create directories
echo.
echo 📁 Creating directories...
if not exist logs mkdir logs
if not exist reports mkdir reports

REM Create .env template if it doesn't exist
echo.
echo ⚙️ Setting up configuration...
if not exist .env (
    echo # Binance API Configuration > .env
    echo BINANCE_API_KEY=your_api_key_here >> .env
    echo BINANCE_SECRET_KEY=your_secret_key_here >> .env
    echo BINANCE_TESTNET=True >> .env
    echo. >> .env
    echo # Optional: Override default settings >> .env
    echo DEFAULT_SYMBOL=BTCUSDT >> .env
    echo DEFAULT_QUANTITY=0.001 >> .env
    
    echo ✅ Created .env configuration file
    echo ⚠️  Please edit .env and add your Binance API credentials
) else (
    echo ✅ Configuration file .env already exists
)

REM Run basic tests
echo.
echo 🧪 Running basic tests...
python test_bot.py manual

echo.
echo 🎉 Setup complete!
echo.
echo Next steps:
echo 1. Edit .env file with your Binance API credentials
echo 2. Run: python src\bot.py --interactive
echo 3. Start with testnet trading (BINANCE_TESTNET=True)
echo.
echo For help: python src\bot.py help
echo.
pause
