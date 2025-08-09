"""
Limit Orders Implementation for Binance Futures Trading Bot
"""
import sys
import argparse
import time
from typing import Dict, Any, Optional
from utils.binance_client import get_binance_client
from utils.validators import validate_order, ValidationError
from utils.logger import get_logger
from utils.config import Config

class LimitOrderManager:
    """Manager class for limit order operations"""
    
    def __init__(self):
        self.client = get_binance_client()
        self.logger = get_logger("LimitOrders")
    
    def execute_limit_order(self, symbol: str, side: str, quantity: float, price: float, time_in_force: str = "GTC") -> Dict[str, Any]:
        """Execute a limit order"""
        try:
            # Validate inputs
            order_data = validate_order(symbol, side, quantity, price)
            
            # Validate time in force
            valid_tif = ['GTC', 'IOC', 'FOK']
            if time_in_force not in valid_tif:
                raise ValidationError(f"Invalid time in force: {time_in_force}. Must be one of {valid_tif}")
            
            # Check if price is reasonable compared to current market
            current_price = self.client.get_current_price(symbol)
            price_diff_percent = abs((price - current_price) / current_price) * 100
            
            # Warn if price is more than 10% away from current price
            if price_diff_percent > 10:
                self.logger.warning(f"Limit price {price} is {price_diff_percent:.2f}% away from current price {current_price}")
            
            # Check account balance
            balance = self.client.get_balance()
            required_margin = price * quantity
            
            if side.upper() == 'BUY' and balance < required_margin:
                raise ValidationError(f"Insufficient balance for BUY order. Required: {required_margin:.2f} USDT, Available: {balance:.2f} USDT")
            
            # Execute the order
            order_result = self.client.place_limit_order(
                symbol=order_data['symbol'],
                side=order_data['side'],
                quantity=order_data['quantity'],
                price=order_data['price'],
                time_in_force=time_in_force
            )
            
            self.logger.info(f"Limit order placed successfully: {order_result['orderId']}")
            return order_result
            
        except ValidationError as e:
            self.logger.log_validation_error("LimitOrder", str(e))
            raise
        except Exception as e:
            self.logger.error(f"Failed to execute limit order: {str(e)}")
            raise
    
    def cancel_limit_order(self, symbol: str, order_id: str) -> Dict[str, Any]:
        """Cancel a limit order"""
        try:
            result = self.client.cancel_order(symbol, order_id)
            self.logger.info(f"Limit order {order_id} cancelled successfully")
            return result
        except Exception as e:
            self.logger.error(f"Failed to cancel limit order {order_id}: {str(e)}")
            raise
    
    def monitor_limit_order(self, symbol: str, order_id: str, check_interval: int = 5, max_duration: int = 3600) -> Dict[str, Any]:
        """Monitor a limit order until filled or expired"""
        try:
            start_time = time.time()
            
            while time.time() - start_time < max_duration:
                order_status = self.client.get_order_status(symbol, order_id)
                status = order_status['status']
                
                self.logger.debug(f"Order {order_id} status: {status}")
                
                if status == 'FILLED':
                    self.logger.log_order_filled(
                        order_id,
                        float(order_status.get('avgPrice', 0)),
                        float(order_status['executedQty']),
                        symbol
                    )
                    return order_status
                elif status in ['CANCELED', 'REJECTED', 'EXPIRED']:
                    self.logger.info(f"Order {order_id} ended with status: {status}")
                    return order_status
                
                time.sleep(check_interval)
            
            # Timeout reached
            self.logger.warning(f"Monitoring timeout reached for order {order_id}")
            return self.client.get_order_status(symbol, order_id)
            
        except Exception as e:
            self.logger.error(f"Error monitoring order {order_id}: {str(e)}")
            raise
    
    def get_open_limit_orders(self, symbol: Optional[str] = None) -> list:
        """Get all open limit orders"""
        try:
            orders = self.client.get_open_orders(symbol)
            limit_orders = [order for order in orders if order['type'] == 'LIMIT']
            return limit_orders
        except Exception as e:
            self.logger.error(f"Failed to get open limit orders: {str(e)}")
            raise
    
    def update_limit_order(self, symbol: str, order_id: str, new_quantity: float, new_price: float) -> Dict[str, Any]:
        """Update a limit order by canceling and replacing"""
        try:
            # Get original order details
            original_order = self.client.get_order_status(symbol, order_id)
            
            if original_order['status'] != 'NEW':
                raise ValidationError(f"Cannot update order {order_id} with status {original_order['status']}")
            
            # Cancel original order
            self.client.cancel_order(symbol, order_id)
            self.logger.info(f"Cancelled original order {order_id} for update")
            
            # Place new order
            time.sleep(0.1)  # Small delay to ensure cancellation is processed
            new_order = self.execute_limit_order(
                symbol=symbol,
                side=original_order['side'],
                quantity=new_quantity,
                price=new_price,
                time_in_force=original_order['timeInForce']
            )
            
            self.logger.info(f"Updated order: cancelled {order_id}, placed {new_order['orderId']}")
            return new_order
            
        except Exception as e:
            self.logger.error(f"Failed to update limit order {order_id}: {str(e)}")
            raise
    
    def get_price_analysis(self, symbol: str, price: float, side: str) -> Dict[str, Any]:
        """Analyze limit order price against current market"""
        try:
            current_price = self.client.get_current_price(symbol)
            order_book = self.client.get_order_book(symbol, limit=10)
            
            best_bid = float(order_book['bids'][0][0])
            best_ask = float(order_book['asks'][0][0])
            
            # Calculate position relative to market
            if side.upper() == 'BUY':
                distance_from_bid = ((price - best_bid) / best_bid) * 100
                likelihood = "High" if price >= best_bid else "Medium" if price >= best_bid * 0.995 else "Low"
            else:  # SELL
                distance_from_ask = ((price - best_ask) / best_ask) * 100
                likelihood = "High" if price <= best_ask else "Medium" if price <= best_ask * 1.005 else "Low"
            
            return {
                'symbol': symbol,
                'limit_price': price,
                'current_price': current_price,
                'best_bid': best_bid,
                'best_ask': best_ask,
                'price_diff_from_current': ((price - current_price) / current_price) * 100,
                'fill_likelihood': likelihood,
                'analysis': f"{'Above' if price > current_price else 'Below'} current price by {abs((price - current_price) / current_price) * 100:.2f}%"
            }
        except Exception as e:
            self.logger.error(f"Failed to analyze price: {str(e)}")
            raise

def main():
    """CLI interface for limit orders"""
    parser = argparse.ArgumentParser(description='Execute Binance Futures Limit Orders')
    parser.add_argument('action', choices=['place', 'cancel', 'monitor', 'list', 'analyze'], help='Action to perform')
    parser.add_argument('symbol', help='Trading symbol (e.g., BTCUSDT)')
    parser.add_argument('--side', choices=['BUY', 'SELL'], help='Order side (required for place)')
    parser.add_argument('--quantity', type=float, help='Order quantity (required for place)')
    parser.add_argument('--price', type=float, help='Limit price (required for place and analyze)')
    parser.add_argument('--order-id', help='Order ID (required for cancel and monitor)')
    parser.add_argument('--time-in-force', choices=['GTC', 'IOC', 'FOK'], default='GTC', help='Time in force')
    parser.add_argument('--monitor-duration', type=int, default=3600, help='Max monitoring duration in seconds')
    
    args = parser.parse_args()
    
    try:
        manager = LimitOrderManager()
        
        if args.action == 'place':
            if not all([args.side, args.quantity, args.price]):
                print("Error: --side, --quantity, and --price are required for place action")
                sys.exit(1)
            
            # Show price analysis
            analysis = manager.get_price_analysis(args.symbol, args.price, args.side)
            print(f"\n=== Price Analysis ===")
            print(f"Current Price: ${analysis['current_price']:.4f}")
            print(f"Limit Price: ${analysis['limit_price']:.4f}")
            print(f"Price Difference: {analysis['price_diff_from_current']:.2f}%")
            print(f"Fill Likelihood: {analysis['fill_likelihood']}")
            print(f"Analysis: {analysis['analysis']}")
            
            # Get confirmation
            confirm = input(f"\nPlace {args.side} limit order for {args.quantity} {args.symbol} at ${args.price}? (y/N): ")
            if confirm.lower() != 'y':
                print("Order cancelled.")
                return
            
            # Execute order
            result = manager.execute_limit_order(args.symbol, args.side, args.quantity, args.price, args.time_in_force)
            
            print(f"\n=== Limit Order Placed ===")
            print(f"Order ID: {result['orderId']}")
            print(f"Status: {result['status']}")
            print(f"Symbol: {result['symbol']}")
            print(f"Side: {result['side']}")
            print(f"Quantity: {result['origQty']}")
            print(f"Price: ${result['price']}")
            print(f"Time in Force: {result['timeInForce']}")
            
        elif args.action == 'cancel':
            if not args.order_id:
                print("Error: --order-id is required for cancel action")
                sys.exit(1)
            
            result = manager.cancel_limit_order(args.symbol, args.order_id)
            print(f"Order {args.order_id} cancelled successfully")
            
        elif args.action == 'monitor':
            if not args.order_id:
                print("Error: --order-id is required for monitor action")
                sys.exit(1)
            
            print(f"Monitoring order {args.order_id} for up to {args.monitor_duration} seconds...")
            result = manager.monitor_limit_order(args.symbol, args.order_id, max_duration=args.monitor_duration)
            
            print(f"\n=== Final Order Status ===")
            print(f"Order ID: {result['orderId']}")
            print(f"Status: {result['status']}")
            print(f"Executed Quantity: {result['executedQty']}")
            if float(result['executedQty']) > 0:
                print(f"Average Price: ${result.get('avgPrice', 'N/A')}")
            
        elif args.action == 'list':
            orders = manager.get_open_limit_orders(args.symbol)
            
            if not orders:
                print(f"No open limit orders found for {args.symbol}")
                return
            
            print(f"\n=== Open Limit Orders for {args.symbol} ===")
            for order in orders:
                print(f"ID: {order['orderId']}, Side: {order['side']}, "
                      f"Qty: {order['origQty']}, Price: ${order['price']}, "
                      f"Status: {order['status']}")
        
        elif args.action == 'analyze':
            if not args.price:
                print("Error: --price is required for analyze action")
                sys.exit(1)
            if not args.side:
                print("Error: --side is required for analyze action")
                sys.exit(1)
            
            analysis = manager.get_price_analysis(args.symbol, args.price, args.side)
            
            print(f"\n=== Price Analysis for {args.symbol} ===")
            print(f"Current Price: ${analysis['current_price']:.4f}")
            print(f"Best Bid: ${analysis['best_bid']:.4f}")
            print(f"Best Ask: ${analysis['best_ask']:.4f}")
            print(f"Limit Price: ${analysis['limit_price']:.4f}")
            print(f"Distance from Current: {analysis['price_diff_from_current']:.2f}%")
            print(f"Fill Likelihood: {analysis['fill_likelihood']}")
            print(f"Analysis: {analysis['analysis']}")
            
    except ValidationError as e:
        print(f"Validation Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
