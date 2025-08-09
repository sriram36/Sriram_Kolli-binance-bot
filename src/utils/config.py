"""
Configuration management for Binance Futures Trading Bot
"""
import os
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration class for the trading bot"""
    
    # Binance API Configuration
    BINANCE_API_KEY = os.getenv('BINANCE_API_KEY', '')
    BINANCE_SECRET_KEY = os.getenv('BINANCE_SECRET_KEY', '')
    BINANCE_TESTNET = os.getenv('BINANCE_TESTNET', 'True').lower() == 'true'
    
    # Trading Configuration
    DEFAULT_SYMBOL = 'BTCUSDT'
    DEFAULT_QUANTITY = 0.001
    MAX_QUANTITY = 1000
    MIN_QUANTITY = 0.001
    
    # Grid Trading Configuration
    GRID_LEVELS = 5
    GRID_SPREAD_PERCENT = 1.0
    
    # TWAP Configuration
    TWAP_INTERVALS = 10
    TWAP_TIME_FRAME = 3600  # 1 hour in seconds
    
    # Logging Configuration
    LOG_LEVEL = 'INFO'
    LOG_FILE = 'logs/bot.log'
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Report Configuration
    REPORT_DIR = 'reports'
    
    @classmethod
    def validate_api_keys(cls) -> bool:
        """Validate if API keys are configured"""
        return bool(cls.BINANCE_API_KEY and cls.BINANCE_SECRET_KEY)
    
    @classmethod
    def get_trading_config(cls) -> Dict[str, Any]:
        """Get trading configuration as dictionary"""
        return {
            'default_symbol': cls.DEFAULT_SYMBOL,
            'default_quantity': cls.DEFAULT_QUANTITY,
            'max_quantity': cls.MAX_QUANTITY,
            'min_quantity': cls.MIN_QUANTITY,
            'grid_levels': cls.GRID_LEVELS,
            'grid_spread_percent': cls.GRID_SPREAD_PERCENT,
            'twap_intervals': cls.TWAP_INTERVALS,
            'twap_time_frame': cls.TWAP_TIME_FRAME
        }

# Create a sample .env file template
ENV_TEMPLATE = """
# Binance API Configuration
BINANCE_API_KEY=your_api_key_here
BINANCE_SECRET_KEY=your_secret_key_here
BINANCE_TESTNET=True

# Optional: Override default settings
DEFAULT_SYMBOL=BTCUSDT
DEFAULT_QUANTITY=0.001
"""

def create_env_template():
    """Create a sample .env file if it doesn't exist"""
    if not os.path.exists('.env'):
        with open('.env', 'w') as f:
            f.write(ENV_TEMPLATE)
        print("Created .env template file. Please configure your API keys.")

if __name__ == "__main__":
    create_env_template()
