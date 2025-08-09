"""
Input validation utilities for trading operations
"""
import re
from typing import Tuple, Union
from .logger import get_logger
from .config import Config

class ValidationError(Exception):
    """Custom exception for validation errors"""
    pass

class TradingValidator:
    """Validator class for trading operations"""
    
    def __init__(self):
        self.logger = get_logger("Validator")
    
    def validate_symbol(self, symbol: str) -> bool:
        """Validate trading symbol format"""
        if not symbol:
            raise ValidationError("Symbol cannot be empty")
        
        # Basic symbol format validation (letters and numbers, ending with USDT)
        if not re.match(r'^[A-Z0-9]+USDT$', symbol.upper()):
            raise ValidationError(f"Invalid symbol format: {symbol}. Must end with USDT")
        
        self.logger.debug(f"Symbol {symbol} validated successfully")
        return True
    
    def validate_side(self, side: str) -> bool:
        """Validate order side"""
        valid_sides = ['BUY', 'SELL']
        side = side.upper()
        
        if side not in valid_sides:
            raise ValidationError(f"Invalid side: {side}. Must be BUY or SELL")
        
        return True
    
    def validate_quantity(self, quantity: Union[str, float]) -> float:
        """Validate and convert quantity"""
        try:
            qty = float(quantity)
        except (ValueError, TypeError):
            raise ValidationError(f"Invalid quantity format: {quantity}. Must be a number")
        
        if qty <= 0:
            raise ValidationError(f"Quantity must be positive: {qty}")
        
        if qty < Config.MIN_QUANTITY:
            raise ValidationError(f"Quantity {qty} is below minimum: {Config.MIN_QUANTITY}")
        
        if qty > Config.MAX_QUANTITY:
            raise ValidationError(f"Quantity {qty} exceeds maximum: {Config.MAX_QUANTITY}")
        
        return qty
    
    def validate_price(self, price: Union[str, float]) -> float:
        """Validate and convert price"""
        try:
            price_val = float(price)
        except (ValueError, TypeError):
            raise ValidationError(f"Invalid price format: {price}. Must be a number")
        
        if price_val <= 0:
            raise ValidationError(f"Price must be positive: {price_val}")
        
        return price_val
    
    def validate_percentage(self, percentage: Union[str, float], min_val: float = 0.1, max_val: float = 50.0) -> float:
        """Validate percentage value"""
        try:
            pct = float(percentage)
        except (ValueError, TypeError):
            raise ValidationError(f"Invalid percentage format: {percentage}. Must be a number")
        
        if pct < min_val or pct > max_val:
            raise ValidationError(f"Percentage {pct} must be between {min_val} and {max_val}")
        
        return pct
    
    def validate_grid_parameters(self, levels: int, spread_percent: float, base_price: float) -> Tuple[int, float, float]:
        """Validate grid trading parameters"""
        if not isinstance(levels, int) or levels < 2:
            raise ValidationError(f"Grid levels must be an integer >= 2: {levels}")
        
        if levels > 20:
            raise ValidationError(f"Grid levels cannot exceed 20: {levels}")
        
        spread_percent = self.validate_percentage(spread_percent, 0.1, 10.0)
        base_price = self.validate_price(base_price)
        
        return levels, spread_percent, base_price
    
    def validate_twap_parameters(self, total_quantity: float, intervals: int, time_frame: int) -> Tuple[float, int, int]:
        """Validate TWAP parameters"""
        total_quantity = self.validate_quantity(total_quantity)
        
        if not isinstance(intervals, int) or intervals < 2:
            raise ValidationError(f"TWAP intervals must be an integer >= 2: {intervals}")
        
        if intervals > 100:
            raise ValidationError(f"TWAP intervals cannot exceed 100: {intervals}")
        
        if not isinstance(time_frame, int) or time_frame < 60:
            raise ValidationError(f"TWAP time frame must be >= 60 seconds: {time_frame}")
        
        # Check if individual order size is valid
        individual_size = total_quantity / intervals
        if individual_size < Config.MIN_QUANTITY:
            raise ValidationError(f"Individual TWAP order size {individual_size} is below minimum: {Config.MIN_QUANTITY}")
        
        return total_quantity, intervals, time_frame
    
    def validate_oco_parameters(self, stop_price: float, limit_price: float, current_price: float, side: str) -> Tuple[float, float]:
        """Validate OCO order parameters"""
        stop_price = self.validate_price(stop_price)
        limit_price = self.validate_price(limit_price)
        
        side = side.upper()
        
        if side == 'SELL':
            # For sell orders: stop_price < current_price < limit_price
            if stop_price >= current_price:
                raise ValidationError(f"For SELL OCO: stop price ({stop_price}) must be below current price ({current_price})")
            if limit_price <= current_price:
                raise ValidationError(f"For SELL OCO: limit price ({limit_price}) must be above current price ({current_price})")
        elif side == 'BUY':
            # For buy orders: limit_price < current_price < stop_price
            if limit_price >= current_price:
                raise ValidationError(f"For BUY OCO: limit price ({limit_price}) must be below current price ({current_price})")
            if stop_price <= current_price:
                raise ValidationError(f"For BUY OCO: stop price ({stop_price}) must be above current price ({current_price})")
        
        return stop_price, limit_price
    
    def validate_order_data(self, symbol: str, side: str, quantity: Union[str, float], price: Union[str, float] = None) -> dict:
        """Validate complete order data"""
        validated_data = {}
        
        # Validate required fields
        self.validate_symbol(symbol)
        validated_data['symbol'] = symbol.upper()
        
        self.validate_side(side)
        validated_data['side'] = side.upper()
        
        validated_data['quantity'] = self.validate_quantity(quantity)
        
        # Validate optional price
        if price is not None:
            validated_data['price'] = self.validate_price(price)
        
        self.logger.debug(f"Order data validated: {validated_data}")
        return validated_data

# Global validator instance
validator = TradingValidator()

def validate_order(symbol: str, side: str, quantity: Union[str, float], price: Union[str, float] = None) -> dict:
    """Convenience function to validate order data"""
    return validator.validate_order_data(symbol, side, quantity, price)
