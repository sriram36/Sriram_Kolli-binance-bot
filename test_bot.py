"""
Test Suite for Binance Futures Trading Bot
"""
import unittest
import sys
import os
from unittest.mock import Mock, patch, MagicMock

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.utils.validators import TradingValidator, ValidationError
from src.utils.config import Config
from src.market_orders import MarketOrderManager
from src.limit_orders import LimitOrderManager

class TestValidators(unittest.TestCase):
    """Test trading validators"""
    
    def setUp(self):
        self.validator = TradingValidator()
    
    def test_validate_symbol(self):
        """Test symbol validation"""
        # Valid symbols
        self.assertTrue(self.validator.validate_symbol("BTCUSDT"))
        self.assertTrue(self.validator.validate_symbol("ETHUSDT"))
        
        # Invalid symbols
        with self.assertRaises(ValidationError):
            self.validator.validate_symbol("")
        with self.assertRaises(ValidationError):
            self.validator.validate_symbol("INVALID")
        with self.assertRaises(ValidationError):
            self.validator.validate_symbol("BTCEUR")
    
    def test_validate_side(self):
        """Test side validation"""
        # Valid sides
        self.assertTrue(self.validator.validate_side("BUY"))
        self.assertTrue(self.validator.validate_side("SELL"))
        self.assertTrue(self.validator.validate_side("buy"))  # Case insensitive
        
        # Invalid sides
        with self.assertRaises(ValidationError):
            self.validator.validate_side("INVALID")
        with self.assertRaises(ValidationError):
            self.validator.validate_side("")
    
    def test_validate_quantity(self):
        """Test quantity validation"""
        # Valid quantities
        self.assertEqual(self.validator.validate_quantity(0.01), 0.01)
        self.assertEqual(self.validator.validate_quantity("0.1"), 0.1)
        
        # Invalid quantities
        with self.assertRaises(ValidationError):
            self.validator.validate_quantity(0)
        with self.assertRaises(ValidationError):
            self.validator.validate_quantity(-1)
        with self.assertRaises(ValidationError):
            self.validator.validate_quantity("invalid")
    
    def test_validate_price(self):
        """Test price validation"""
        # Valid prices
        self.assertEqual(self.validator.validate_price(50000), 50000)
        self.assertEqual(self.validator.validate_price("100.5"), 100.5)
        
        # Invalid prices
        with self.assertRaises(ValidationError):
            self.validator.validate_price(0)
        with self.assertRaises(ValidationError):
            self.validator.validate_price(-100)
        with self.assertRaises(ValidationError):
            self.validator.validate_price("invalid")
    
    def test_validate_grid_parameters(self):
        """Test grid parameter validation"""
        # Valid parameters
        levels, spread, price = self.validator.validate_grid_parameters(5, 2.0, 50000)
        self.assertEqual(levels, 5)
        self.assertEqual(spread, 2.0)
        self.assertEqual(price, 50000)
        
        # Invalid parameters
        with self.assertRaises(ValidationError):
            self.validator.validate_grid_parameters(1, 2.0, 50000)  # Too few levels
        with self.assertRaises(ValidationError):
            self.validator.validate_grid_parameters(25, 2.0, 50000)  # Too many levels
        with self.assertRaises(ValidationError):
            self.validator.validate_grid_parameters(5, 0, 50000)  # Invalid spread
    
    def test_validate_twap_parameters(self):
        """Test TWAP parameter validation"""
        # Valid parameters
        qty, intervals, time_frame = self.validator.validate_twap_parameters(1.0, 10, 3600)
        self.assertEqual(qty, 1.0)
        self.assertEqual(intervals, 10)
        self.assertEqual(time_frame, 3600)
        
        # Invalid parameters
        with self.assertRaises(ValidationError):
            self.validator.validate_twap_parameters(1.0, 1, 3600)  # Too few intervals
        with self.assertRaises(ValidationError):
            self.validator.validate_twap_parameters(1.0, 10, 30)  # Too short time frame

class TestConfig(unittest.TestCase):
    """Test configuration"""
    
    def test_config_values(self):
        """Test configuration values"""
        self.assertEqual(Config.DEFAULT_SYMBOL, 'BTCUSDT')
        self.assertGreater(Config.MAX_QUANTITY, Config.MIN_QUANTITY)
        self.assertGreater(Config.GRID_LEVELS, 0)
        self.assertGreater(Config.GRID_SPREAD_PERCENT, 0)
    
    def test_get_trading_config(self):
        """Test trading configuration getter"""
        config = Config.get_trading_config()
        self.assertIsInstance(config, dict)
        self.assertIn('default_symbol', config)
        self.assertIn('max_quantity', config)

class TestMarketOrders(unittest.TestCase):
    """Test market order functionality"""
    
    @patch('src.market_orders.get_binance_client')
    def setUp(self, mock_get_client):
        """Setup test with mocked client"""
        self.mock_client = Mock()
        mock_get_client.return_value = self.mock_client
        self.manager = MarketOrderManager()
    
    def test_estimate_order_cost(self):
        """Test order cost estimation"""
        # Mock market data
        self.mock_client.get_market_data.return_value = {
            'symbol': 'BTCUSDT',
            'current_price': 50000,
            'best_bid': 49999,
            'best_ask': 50001,
            'bid_qty': 1.0,
            'ask_qty': 1.0
        }
        
        self.mock_client.get_current_price.return_value = 50000
        self.mock_client.get_order_book.return_value = {
            'bids': [['49999', '1.0']],
            'asks': [['50001', '1.0']]
        }
        
        estimate = self.manager.estimate_order_cost('BTCUSDT', 'BUY', 0.01)
        
        self.assertIn('execution_price', estimate)
        self.assertIn('total_cost', estimate)
        self.assertIn('estimated_cost_with_slippage', estimate)
        self.assertGreater(estimate['execution_price'], 0)

class TestLimitOrders(unittest.TestCase):
    """Test limit order functionality"""
    
    @patch('src.limit_orders.get_binance_client')
    def setUp(self, mock_get_client):
        """Setup test with mocked client"""
        self.mock_client = Mock()
        mock_get_client.return_value = self.mock_client
        self.manager = LimitOrderManager()
    
    def test_get_price_analysis(self):
        """Test price analysis"""
        self.mock_client.get_current_price.return_value = 50000
        self.mock_client.get_order_book.return_value = {
            'bids': [['49999', '1.0']],
            'asks': [['50001', '1.0']]
        }
        
        analysis = self.manager.get_price_analysis('BTCUSDT', 50500, 'BUY')
        
        self.assertIn('symbol', analysis)
        self.assertIn('limit_price', analysis)
        self.assertIn('current_price', analysis)
        self.assertIn('fill_likelihood', analysis)
        self.assertEqual(analysis['symbol'], 'BTCUSDT')
        self.assertEqual(analysis['limit_price'], 50500)

class TestIntegration(unittest.TestCase):
    """Integration tests"""
    
    def test_order_validation_flow(self):
        """Test complete order validation flow"""
        validator = TradingValidator()
        
        # Test valid order data
        order_data = validator.validate_order_data('BTCUSDT', 'BUY', 0.01, 50000)
        
        expected_keys = ['symbol', 'side', 'quantity', 'price']
        for key in expected_keys:
            self.assertIn(key, order_data)
        
        self.assertEqual(order_data['symbol'], 'BTCUSDT')
        self.assertEqual(order_data['side'], 'BUY')
        self.assertEqual(order_data['quantity'], 0.01)
        self.assertEqual(order_data['price'], 50000)
    
    def test_error_handling(self):
        """Test error handling across modules"""
        validator = TradingValidator()
        
        # Test that ValidationError is raised for invalid inputs
        with self.assertRaises(ValidationError):
            validator.validate_order_data('', 'BUY', 0.01)  # Empty symbol
        
        with self.assertRaises(ValidationError):
            validator.validate_order_data('BTCUSDT', 'INVALID', 0.01)  # Invalid side
        
        with self.assertRaises(ValidationError):
            validator.validate_order_data('BTCUSDT', 'BUY', 0)  # Invalid quantity

def create_test_data():
    """Create sample test data for manual testing"""
    test_data = {
        'valid_symbols': ['BTCUSDT', 'ETHUSDT', 'ADAUSDT', 'DOGEUSDT'],
        'valid_sides': ['BUY', 'SELL'],
        'valid_quantities': [0.001, 0.01, 0.1, 1.0],
        'sample_prices': [30000, 50000, 70000],
        'grid_configs': [
            {'levels': 3, 'spread': 1.0, 'quantity': 0.01},
            {'levels': 5, 'spread': 2.0, 'quantity': 0.005},
            {'levels': 7, 'spread': 1.5, 'quantity': 0.001}
        ],
        'twap_configs': [
            {'total_qty': 0.1, 'intervals': 5, 'timeframe': 300},
            {'total_qty': 0.5, 'intervals': 10, 'timeframe': 600},
            {'total_qty': 1.0, 'intervals': 20, 'timeframe': 1200}
        ]
    }
    return test_data

def run_manual_tests():
    """Run manual tests for demonstration"""
    print("🧪 Running Manual Tests...")
    
    # Test validators
    validator = TradingValidator()
    test_data = create_test_data()
    
    print("\n✓ Testing Symbol Validation:")
    for symbol in test_data['valid_symbols']:
        try:
            validator.validate_symbol(symbol)
            print(f"  ✓ {symbol} - Valid")
        except ValidationError as e:
            print(f"  ✗ {symbol} - Error: {e}")
    
    print("\n✓ Testing Quantity Validation:")
    for qty in test_data['valid_quantities']:
        try:
            validated_qty = validator.validate_quantity(qty)
            print(f"  ✓ {qty} -> {validated_qty}")
        except ValidationError as e:
            print(f"  ✗ {qty} - Error: {e}")
    
    print("\n✓ Testing Grid Parameter Validation:")
    for config in test_data['grid_configs']:
        try:
            levels, spread, base_price = validator.validate_grid_parameters(
                config['levels'], config['spread'], 50000
            )
            print(f"  ✓ Levels: {levels}, Spread: {spread}%, Price: ${base_price}")
        except ValidationError as e:
            print(f"  ✗ {config} - Error: {e}")
    
    print("\n✓ Testing TWAP Parameter Validation:")
    for config in test_data['twap_configs']:
        try:
            qty, intervals, timeframe = validator.validate_twap_parameters(
                config['total_qty'], config['intervals'], config['timeframe']
            )
            print(f"  ✓ Qty: {qty}, Intervals: {intervals}, Time: {timeframe}s")
        except ValidationError as e:
            print(f"  ✗ {config} - Error: {e}")
    
    print("\n🎉 Manual tests completed!")

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'manual':
        run_manual_tests()
    else:
        # Run unit tests
        unittest.main()
