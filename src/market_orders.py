"""
Market Orders Implementation for Binance Futures Trading Bot
"""
import sys
import argparse
from typing import Dict, Any
from utils.binance_client import get_binance_client
from utils.validators import validate_order, ValidationError
from utils.logger import get_logger
from utils.config import Config

class MarketOrderManager:
    """Manager class for market order operations"""
    
    def __init__(self):
        self.client = get_binance_client()
        self.logger = get_logger("MarketOrders")
    
    def execute_market_order(self, symbol: str, side: str, quantity: float) -> Dict[str, Any]:
        """Execute a market order"""
        try:
            # Validate inputs
            order_data = validate_order(symbol, side, quantity)
            
            # Check account balance
            balance = self.client.get_balance()
            current_price = self.client.get_current_price(symbol)
            
            required_margin = current_price * quantity
            if balance < required_margin:
                raise ValidationError(f"Insufficient balance. Required: {required_margin:.2f} USDT, Available: {balance:.2f} USDT")
            
            # Execute the order
            order_result = self.client.place_market_order(
                symbol=order_data['symbol'],
                side=order_data['side'],
                quantity=order_data['quantity']
            )
            
            self.logger.info(f"Market order executed successfully: {order_result['orderId']}")
            return order_result
            
        except ValidationError as e:
            self.logger.log_validation_error("MarketOrder", str(e))
            raise
        except Exception as e:
            self.logger.error(f"Failed to execute market order: {str(e)}")
            raise
    
    def get_market_data(self, symbol: str) -> Dict[str, Any]:
        """Get current market data for symbol"""
        try:
            current_price = self.client.get_current_price(symbol)
            order_book = self.client.get_order_book(symbol, limit=10)
            
            return {
                'symbol': symbol,
                'current_price': current_price,
                'best_bid': float(order_book['bids'][0][0]),
                'best_ask': float(order_book['asks'][0][0]),
                'bid_qty': float(order_book['bids'][0][1]),
                'ask_qty': float(order_book['asks'][0][1])
            }
        except Exception as e:
            self.logger.error(f"Failed to get market data for {symbol}: {str(e)}")
            raise
    
    def estimate_order_cost(self, symbol: str, side: str, quantity: float) -> Dict[str, float]:
        """Estimate the cost of a market order"""
        try:
            market_data = self.get_market_data(symbol)
            
            # Use appropriate price based on side
            execution_price = market_data['best_ask'] if side.upper() == 'BUY' else market_data['best_bid']
            
            total_cost = execution_price * quantity
            
            # Simple slippage estimation (0.1% for market orders)
            slippage_factor = 1.001 if side.upper() == 'BUY' else 0.999
            estimated_cost = total_cost * slippage_factor
            
            return {
                'execution_price': execution_price,
                'quantity': quantity,
                'total_cost': total_cost,
                'estimated_cost_with_slippage': estimated_cost,
                'slippage_estimate': abs(estimated_cost - total_cost)
            }
        except Exception as e:
            self.logger.error(f"Failed to estimate order cost: {str(e)}")
            raise

def main():
    """CLI interface for market orders"""
    parser = argparse.ArgumentParser(description='Execute Binance Futures Market Orders')
    parser.add_argument('symbol', help='Trading symbol (e.g., BTCUSDT)')
    parser.add_argument('side', choices=['BUY', 'SELL'], help='Order side')
    parser.add_argument('quantity', type=float, help='Order quantity')
    parser.add_argument('--estimate', action='store_true', help='Only estimate order cost without executing')
    parser.add_argument('--market-data', action='store_true', help='Show current market data')
    
    args = parser.parse_args()
    
    try:
        # Initialize manager
        manager = MarketOrderManager()
        
        if args.market_data:
            # Show market data
            market_data = manager.get_market_data(args.symbol)
            print(f"\n=== Market Data for {args.symbol} ===")
            print(f"Current Price: ${market_data['current_price']:.4f}")
            print(f"Best Bid: ${market_data['best_bid']:.4f} (Qty: {market_data['bid_qty']})")
            print(f"Best Ask: ${market_data['best_ask']:.4f} (Qty: {market_data['ask_qty']})")
            return
        
        if args.estimate:
            # Estimate order cost
            estimate = manager.estimate_order_cost(args.symbol, args.side, args.quantity)
            print(f"\n=== Order Cost Estimate ===")
            print(f"Symbol: {args.symbol}")
            print(f"Side: {args.side}")
            print(f"Quantity: {args.quantity}")
            print(f"Execution Price: ${estimate['execution_price']:.4f}")
            print(f"Total Cost: ${estimate['total_cost']:.2f}")
            print(f"Est. Cost (w/ slippage): ${estimate['estimated_cost_with_slippage']:.2f}")
            print(f"Slippage Estimate: ${estimate['slippage_estimate']:.2f}")
            return
        
        # Execute the order
        print(f"\n=== Executing Market Order ===")
        print(f"Symbol: {args.symbol}")
        print(f"Side: {args.side}")
        print(f"Quantity: {args.quantity}")
        
        # Get confirmation
        confirm = input("\nExecute this order? (y/N): ")
        if confirm.lower() != 'y':
            print("Order cancelled.")
            return
        
        # Execute order
        result = manager.execute_market_order(args.symbol, args.side, args.quantity)
        
        print(f"\n=== Order Executed Successfully ===")
        print(f"Order ID: {result['orderId']}")
        print(f"Client Order ID: {result['clientOrderId']}")
        print(f"Status: {result['status']}")
        print(f"Symbol: {result['symbol']}")
        print(f"Side: {result['side']}")
        print(f"Type: {result['type']}")
        print(f"Quantity: {result['origQty']}")
        
        if 'fills' in result:
            total_filled = sum(float(fill['qty']) for fill in result['fills'])
            avg_price = sum(float(fill['price']) * float(fill['qty']) for fill in result['fills']) / total_filled if total_filled > 0 else 0
            print(f"Filled Quantity: {total_filled}")
            print(f"Average Fill Price: ${avg_price:.4f}")
        
    except ValidationError as e:
        print(f"Validation Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
