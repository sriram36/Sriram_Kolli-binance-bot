#!/bin/bash

echo "🚀 Setting up Binance Futures Trading Bot..."
echo

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed"
    echo "Please install Python 3.8 or higher"
    exit 1
fi

echo "✅ Python found"
python3 --version

# Create virtual environment
echo
echo "📦 Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo
echo "📈 Upgrading pip..."
python -m pip install --upgrade pip

# Install dependencies
echo
echo "📚 Installing dependencies..."
pip install -r requirements.txt

# Create directories
echo
echo "📁 Creating directories..."
mkdir -p logs
mkdir -p reports

# Create .env template if it doesn't exist
echo
echo "⚙️ Setting up configuration..."
if [ ! -f .env ]; then
    cat > .env << EOL
# Binance API Configuration
BINANCE_API_KEY=your_api_key_here
BINANCE_SECRET_KEY=your_secret_key_here
BINANCE_TESTNET=True

# Optional: Override default settings
DEFAULT_SYMBOL=BTCUSDT
DEFAULT_QUANTITY=0.001
EOL
    
    echo "✅ Created .env configuration file"
    echo "⚠️  Please edit .env and add your Binance API credentials"
else
    echo "✅ Configuration file .env already exists"
fi

# Set proper permissions for .env file
chmod 600 .env

# Run basic tests
echo
echo "🧪 Running basic tests..."
python test_bot.py manual

echo
echo "🎉 Setup complete!"
echo
echo "Next steps:"
echo "1. Edit .env file with your Binance API credentials"
echo "2. Run: python src/bot.py --interactive"
echo "3. Start with testnet trading (BINANCE_TESTNET=True)"
echo
echo "For help: python src/bot.py help"
echo

# Instructions for activation
echo "To activate the virtual environment in future sessions:"
echo "  source venv/bin/activate"
echo
