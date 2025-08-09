"""
Logging utility for Binance Futures Trading Bot
"""
import logging
import os
from datetime import datetime
from typing import Optional
import sys

class TradingLogger:
    """Custom logger for trading bot activities"""
    
    def __init__(self, name: str = "TradingBot", log_file: str = "logs/bot.log"):
        self.name = name
        self.log_file = log_file
        self.logger = None
        self._setup_logger()
    
    def _setup_logger(self):
        """Setup logger with file and console handlers"""
        # Create logs directory if it doesn't exist
        os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
        
        # Create logger
        self.logger = logging.getLogger(self.name)
        self.logger.setLevel(logging.DEBUG)
        
        # Remove existing handlers to avoid duplicates
        for handler in self.logger.handlers[:]:
            self.logger.removeHandler(handler)
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # File handler
        file_handler = logging.FileHandler(self.log_file)
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
    
    def info(self, message: str, **kwargs):
        """Log info message"""
        self.logger.info(message, **kwargs)
    
    def debug(self, message: str, **kwargs):
        """Log debug message"""
        self.logger.debug(message, **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning message"""
        self.logger.warning(message, **kwargs)
    
    def error(self, message: str, **kwargs):
        """Log error message"""
        self.logger.error(message, **kwargs)
    
    def critical(self, message: str, **kwargs):
        """Log critical message"""
        self.logger.critical(message, **kwargs)
    
    def log_order_attempt(self, order_type: str, symbol: str, side: str, quantity: float, price: Optional[float] = None):
        """Log order placement attempt"""
        price_str = f", price={price}" if price else ""
        self.info(f"ATTEMPT: {order_type} - {side} {quantity} {symbol}{price_str}")
    
    def log_order_success(self, order_id: str, order_type: str, symbol: str, side: str, quantity: float, price: Optional[float] = None):
        """Log successful order placement"""
        price_str = f", price={price}" if price else ""
        self.info(f"SUCCESS: Order {order_id} - {order_type} {side} {quantity} {symbol}{price_str}")
    
    def log_order_error(self, error: str, order_type: str, symbol: str, side: str, quantity: float):
        """Log order placement error"""
        self.error(f"ERROR: {order_type} {side} {quantity} {symbol} - {error}")
    
    def log_order_filled(self, order_id: str, fill_price: float, quantity: float, symbol: str):
        """Log order fill"""
        self.info(f"FILLED: Order {order_id} - {quantity} {symbol} at {fill_price}")
    
    def log_api_error(self, endpoint: str, error: str):
        """Log API errors"""
        self.error(f"API_ERROR: {endpoint} - {error}")
    
    def log_validation_error(self, validation_type: str, error: str):
        """Log validation errors"""
        self.warning(f"VALIDATION_ERROR: {validation_type} - {error}")

# Global logger instance
logger = TradingLogger()

def get_logger(name: str = "TradingBot") -> TradingLogger:
    """Get logger instance"""
    return TradingLogger(name)
