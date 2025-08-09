"""
Binance Futures API Client for Trading Bot
"""
import time
from typing import Dict, Any, Optional, List
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException
from .config import Config
from .logger import get_logger

class BinanceClient:
    """Binance Futures API client wrapper"""
    
    def __init__(self):
        self.logger = get_logger("BinanceClient")
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Binance client"""
        try:
            if not Config.validate_api_keys():
                self.logger.error("API keys not configured. Please set BINANCE_API_KEY and BINANCE_SECRET_KEY")
                raise ValueError("API keys not configured")
            
            self.client = Client(
                Config.BINANCE_API_KEY,
                Config.BINANCE_SECRET_KEY,
                testnet=Config.BINANCE_TESTNET
            )
            
            # Test connection
            self.client.futures_account()
            self.logger.info(f"Connected to Binance {'Testnet' if Config.BINANCE_TESTNET else 'Mainnet'}")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Binance client: {str(e)}")
            raise
    
    def get_account_info(self) -> Dict[str, Any]:
        """Get futures account information"""
        try:
            return self.client.futures_account()
        except BinanceAPIException as e:
            self.logger.log_api_error("futures_account", str(e))
            raise
    
    def get_balance(self, asset: str = "USDT") -> float:
        """Get balance for specific asset"""
        try:
            account = self.get_account_info()
            for balance in account['assets']:
                if balance['asset'] == asset:
                    return float(balance['walletBalance'])
            return 0.0
        except Exception as e:
            self.logger.error(f"Failed to get balance for {asset}: {str(e)}")
            return 0.0
    
    def get_symbol_info(self, symbol: str) -> Dict[str, Any]:
        """Get symbol information"""
        try:
            exchange_info = self.client.futures_exchange_info()
            for symbol_info in exchange_info['symbols']:
                if symbol_info['symbol'] == symbol:
                    return symbol_info
            raise ValueError(f"Symbol {symbol} not found")
        except Exception as e:
            self.logger.error(f"Failed to get symbol info for {symbol}: {str(e)}")
            raise
    
    def get_current_price(self, symbol: str) -> float:
        """Get current price for symbol"""
        try:
            ticker = self.client.futures_symbol_ticker(symbol=symbol)
            return float(ticker['price'])
        except BinanceAPIException as e:
            self.logger.log_api_error(f"futures_symbol_ticker/{symbol}", str(e))
            raise
    
    def get_order_book(self, symbol: str, limit: int = 100) -> Dict[str, Any]:
        """Get order book for symbol"""
        try:
            return self.client.futures_order_book(symbol=symbol, limit=limit)
        except BinanceAPIException as e:
            self.logger.log_api_error(f"futures_order_book/{symbol}", str(e))
            raise
    
    def place_market_order(self, symbol: str, side: str, quantity: float) -> Dict[str, Any]:
        """Place market order"""
        try:
            self.logger.log_order_attempt("MARKET", symbol, side, quantity)
            
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type='MARKET',
                quantity=quantity
            )
            
            self.logger.log_order_success(
                order['orderId'], "MARKET", symbol, side, quantity
            )
            return order
            
        except BinanceOrderException as e:
            self.logger.log_order_error(str(e), "MARKET", symbol, side, quantity)
            raise
    
    def place_limit_order(self, symbol: str, side: str, quantity: float, price: float, time_in_force: str = "GTC") -> Dict[str, Any]:
        """Place limit order"""
        try:
            self.logger.log_order_attempt("LIMIT", symbol, side, quantity, price)
            
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type='LIMIT',
                quantity=quantity,
                price=price,
                timeInForce=time_in_force
            )
            
            self.logger.log_order_success(
                order['orderId'], "LIMIT", symbol, side, quantity, price
            )
            return order
            
        except BinanceOrderException as e:
            self.logger.log_order_error(str(e), "LIMIT", symbol, side, quantity)
            raise
    
    def place_stop_limit_order(self, symbol: str, side: str, quantity: float, price: float, stop_price: float, time_in_force: str = "GTC") -> Dict[str, Any]:
        """Place stop limit order"""
        try:
            self.logger.log_order_attempt("STOP_MARKET", symbol, side, quantity, stop_price)
            
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type='STOP_MARKET',
                quantity=quantity,
                stopPrice=stop_price,
                timeInForce=time_in_force
            )
            
            self.logger.log_order_success(
                order['orderId'], "STOP_MARKET", symbol, side, quantity, stop_price
            )
            return order
            
        except BinanceOrderException as e:
            self.logger.log_order_error(str(e), "STOP_MARKET", symbol, side, quantity)
            raise
    
    def cancel_order(self, symbol: str, order_id: str) -> Dict[str, Any]:
        """Cancel order"""
        try:
            result = self.client.futures_cancel_order(symbol=symbol, orderId=order_id)
            self.logger.info(f"Cancelled order {order_id} for {symbol}")
            return result
        except BinanceAPIException as e:
            self.logger.log_api_error(f"futures_cancel_order/{symbol}/{order_id}", str(e))
            raise
    
    def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get open orders"""
        try:
            if symbol:
                return self.client.futures_get_open_orders(symbol=symbol)
            else:
                return self.client.futures_get_open_orders()
        except BinanceAPIException as e:
            self.logger.log_api_error("futures_get_open_orders", str(e))
            raise
    
    def get_order_status(self, symbol: str, order_id: str) -> Dict[str, Any]:
        """Get order status"""
        try:
            return self.client.futures_get_order(symbol=symbol, orderId=order_id)
        except BinanceAPIException as e:
            self.logger.log_api_error(f"futures_get_order/{symbol}/{order_id}", str(e))
            raise

# Global client instance
_client_instance = None

def get_binance_client() -> BinanceClient:
    """Get singleton Binance client instance"""
    global _client_instance
    if _client_instance is None:
        _client_instance = BinanceClient()
    return _client_instance
