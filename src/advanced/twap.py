"""
TWAP (Time-Weighted Average Price) Orders Implementation for Binance Futures Trading Bot
"""
import sys
import argparse
import time
import threading
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from utils.binance_client import get_binance_client
from utils.validators import validate_order, ValidationError, validator
from utils.logger import get_logger

class TWAPOrderManager:
    """Manager class for TWAP (Time-Weighted Average Price) order operations"""
    
    def __init__(self):
        self.client = get_binance_client()
        self.logger = get_logger("TWAPOrders")
        self.active_twap_orders = {}  # Track active TWAP executions
        self.execution_threads = {}   # Track execution threads
    
    def create_twap_order(self, symbol: str, side: str, total_quantity: float, intervals: int, 
                         time_frame: int, order_type: str = "MARKET") -> Dict[str, Any]:
        """
        Create a TWAP order that splits large orders into smaller chunks over time
        
        Args:
            symbol: Trading symbol
            side: BUY or SELL
            total_quantity: Total quantity to execute
            intervals: Number of intervals to split the order
            time_frame: Total time frame in seconds
            order_type: MARKET or LIMIT
        """
        try:
            # Validate inputs
            order_data = validate_order(symbol, side, total_quantity)
            total_quantity, intervals, time_frame = validator.validate_twap_parameters(
                total_quantity, intervals, time_frame
            )
            
            # Calculate execution parameters
            quantity_per_interval = total_quantity / intervals
            time_between_orders = time_frame / intervals
            
            self.logger.info(f"Creating TWAP order: {side} {total_quantity} {symbol} over {intervals} intervals in {time_frame}s")
            self.logger.info(f"Each order: {quantity_per_interval:.6f}, Interval: {time_between_orders:.1f}s")
            
            # Create TWAP tracking entry
            twap_id = f"TWAP_{int(time.time())}"
            twap_data = {
                'twap_id': twap_id,
                'symbol': symbol,
                'side': side,
                'total_quantity': total_quantity,
                'executed_quantity': 0.0,
                'intervals': intervals,
                'time_frame': time_frame,
                'quantity_per_interval': quantity_per_interval,
                'time_between_orders': time_between_orders,
                'order_type': order_type,
                'status': 'CREATED',
                'orders': [],
                'created_at': time.time(),
                'start_time': None,
                'end_time': None,
                'average_price': 0.0,
                'total_cost': 0.0
            }
            
            self.active_twap_orders[twap_id] = twap_data
            self.logger.info(f"TWAP order created: {twap_id}")
            
            return twap_data
            
        except ValidationError as e:
            self.logger.log_validation_error("TWAPOrder", str(e))
            raise
        except Exception as e:
            self.logger.error(f"Failed to create TWAP order: {str(e)}")
            raise
    
    def start_twap_execution(self, twap_id: str, limit_price: Optional[float] = None) -> threading.Thread:
        """Start executing a TWAP order"""
        try:
            if twap_id not in self.active_twap_orders:
                raise ValueError(f"TWAP order {twap_id} not found")
            
            twap_data = self.active_twap_orders[twap_id]
            
            if twap_data['status'] != 'CREATED':
                raise ValueError(f"TWAP order {twap_id} is not in CREATED status")
            
            # Update status
            twap_data['status'] = 'EXECUTING'
            twap_data['start_time'] = time.time()
            
            # Create execution thread
            def execute_twap():
                self._execute_twap_orders(twap_id, limit_price)
            
            thread = threading.Thread(target=execute_twap, daemon=True)
            self.execution_threads[twap_id] = thread
            thread.start()
            
            self.logger.info(f"Started TWAP execution: {twap_id}")
            return thread
            
        except Exception as e:
            self.logger.error(f"Failed to start TWAP execution: {str(e)}")
            raise
    
    def _execute_twap_orders(self, twap_id: str, limit_price: Optional[float] = None):
        """Execute TWAP orders in separate thread"""
        try:
            twap_data = self.active_twap_orders[twap_id]
            symbol = twap_data['symbol']
            side = twap_data['side']
            intervals = twap_data['intervals']
            quantity_per_interval = twap_data['quantity_per_interval']
            time_between_orders = twap_data['time_between_orders']
            order_type = twap_data['order_type']
            
            self.logger.info(f"Executing TWAP {twap_id}: {intervals} orders with {time_between_orders:.1f}s intervals")
            
            for i in range(intervals):
                try:
                    # Check if TWAP was cancelled
                    if twap_data['status'] == 'CANCELLED':
                        self.logger.info(f"TWAP {twap_id} cancelled, stopping execution")
                        break
                    
                    # Execute order
                    order_result = None
                    
                    if order_type == "MARKET":
                        order_result = self.client.place_market_order(symbol, side, quantity_per_interval)
                    elif order_type == "LIMIT" and limit_price:
                        # For limit orders, use current market price with small buffer if no specific price provided
                        current_price = self.client.get_current_price(symbol)
                        execution_price = limit_price if limit_price else current_price
                        
                        # Add small buffer for better fill probability
                        if side == "BUY":
                            execution_price *= 1.001  # 0.1% above market
                        else:
                            execution_price *= 0.999  # 0.1% below market
                        
                        order_result = self.client.place_limit_order(symbol, side, quantity_per_interval, execution_price)
                    
                    if order_result:
                        # Track the order
                        order_info = {
                            'order_id': order_result['orderId'],
                            'quantity': quantity_per_interval,
                            'status': order_result['status'],
                            'timestamp': time.time(),
                            'order_result': order_result
                        }
                        
                        twap_data['orders'].append(order_info)
                        twap_data['executed_quantity'] += quantity_per_interval
                        
                        # Calculate running average price for filled orders
                        if order_result['status'] == 'FILLED':
                            fills = order_result.get('fills', [])
                            if fills:
                                for fill in fills:
                                    fill_price = float(fill['price'])
                                    fill_qty = float(fill['qty'])
                                    twap_data['total_cost'] += fill_price * fill_qty
                        
                        self.logger.info(f"TWAP {twap_id} order {i+1}/{intervals} executed: {order_result['orderId']}")
                    
                    # Wait before next order (except for last order)
                    if i < intervals - 1:
                        time.sleep(time_between_orders)
                
                except Exception as e:
                    self.logger.error(f"Error executing TWAP order {i+1}/{intervals}: {str(e)}")
                    # Continue with next order
                    continue
            
            # Mark as completed
            twap_data['status'] = 'COMPLETED'
            twap_data['end_time'] = time.time()
            
            # Calculate final average price
            if twap_data['total_cost'] > 0 and twap_data['executed_quantity'] > 0:
                twap_data['average_price'] = twap_data['total_cost'] / twap_data['executed_quantity']
            
            execution_time = twap_data['end_time'] - twap_data['start_time']
            self.logger.info(f"TWAP {twap_id} completed in {execution_time:.1f}s")
            self.logger.info(f"Executed {twap_data['executed_quantity']}/{twap_data['total_quantity']} at avg price {twap_data['average_price']:.4f}")
            
        except Exception as e:
            self.logger.error(f"Critical error in TWAP execution {twap_id}: {str(e)}")
            twap_data['status'] = 'ERROR'
            twap_data['end_time'] = time.time()
    
    def cancel_twap_order(self, twap_id: str) -> Dict[str, Any]:
        """Cancel a TWAP order execution"""
        try:
            if twap_id not in self.active_twap_orders:
                raise ValueError(f"TWAP order {twap_id} not found")
            
            twap_data = self.active_twap_orders[twap_id]
            
            # Update status to cancelled
            twap_data['status'] = 'CANCELLED'
            twap_data['end_time'] = time.time()
            
            # Cancel any pending limit orders
            cancelled_orders = []
            for order_info in twap_data['orders']:
                if order_info['status'] == 'NEW':
                    try:
                        self.client.cancel_order(twap_data['symbol'], order_info['order_id'])
                        cancelled_orders.append(order_info['order_id'])
                        order_info['status'] = 'CANCELLED'
                    except:
                        pass  # Order might already be filled or cancelled
            
            self.logger.info(f"TWAP order {twap_id} cancelled. Cancelled {len(cancelled_orders)} pending orders.")
            
            return {
                'twap_id': twap_id,
                'cancelled_orders': cancelled_orders,
                'executed_quantity': twap_data['executed_quantity'],
                'total_quantity': twap_data['total_quantity']
            }
            
        except Exception as e:
            self.logger.error(f"Failed to cancel TWAP order {twap_id}: {str(e)}")
            raise
    
    def get_twap_status(self, twap_id: str) -> Dict[str, Any]:
        """Get status of a TWAP order"""
        if twap_id not in self.active_twap_orders:
            raise ValueError(f"TWAP order {twap_id} not found")
        
        twap_data = self.active_twap_orders[twap_id]
        
        # Calculate progress
        progress_percent = (twap_data['executed_quantity'] / twap_data['total_quantity']) * 100
        
        # Calculate execution time
        current_time = time.time()
        if twap_data['start_time']:
            if twap_data['end_time']:
                execution_time = twap_data['end_time'] - twap_data['start_time']
            else:
                execution_time = current_time - twap_data['start_time']
        else:
            execution_time = 0
        
        return {
            'twap_id': twap_id,
            'status': twap_data['status'],
            'progress_percent': progress_percent,
            'executed_quantity': twap_data['executed_quantity'],
            'total_quantity': twap_data['total_quantity'],
            'orders_completed': len([o for o in twap_data['orders'] if o['status'] in ['FILLED', 'CANCELLED']]),
            'total_orders': twap_data['intervals'],
            'average_price': twap_data['average_price'],
            'execution_time': execution_time,
            'created_at': twap_data['created_at']
        }
    
    def get_twap_performance_report(self, twap_id: str) -> Dict[str, Any]:
        """Generate performance report for completed TWAP order"""
        if twap_id not in self.active_twap_orders:
            raise ValueError(f"TWAP order {twap_id} not found")
        
        twap_data = self.active_twap_orders[twap_id]
        symbol = twap_data['symbol']
        
        # Get current market price for comparison
        current_price = self.client.get_current_price(symbol)
        
        # Calculate TWAP vs current market performance
        if twap_data['average_price'] > 0:
            if twap_data['side'] == 'BUY':
                savings = current_price - twap_data['average_price']
                savings_percent = (savings / current_price) * 100
            else:
                savings = twap_data['average_price'] - current_price
                savings_percent = (savings / current_price) * 100
        else:
            savings = 0
            savings_percent = 0
        
        return {
            'twap_id': twap_id,
            'symbol': symbol,
            'side': twap_data['side'],
            'total_quantity': twap_data['total_quantity'],
            'executed_quantity': twap_data['executed_quantity'],
            'completion_rate': (twap_data['executed_quantity'] / twap_data['total_quantity']) * 100,
            'average_execution_price': twap_data['average_price'],
            'current_market_price': current_price,
            'price_improvement': savings,
            'price_improvement_percent': savings_percent,
            'total_cost': twap_data['total_cost'],
            'execution_time': twap_data.get('end_time', time.time()) - twap_data.get('start_time', time.time()),
            'orders_executed': len(twap_data['orders']),
            'planned_intervals': twap_data['intervals']
        }

def main():
    """CLI interface for TWAP orders"""
    parser = argparse.ArgumentParser(description='Execute Binance Futures TWAP Orders')
    parser.add_argument('action', choices=['create', 'start', 'status', 'cancel', 'report', 'list'], help='Action to perform')
    parser.add_argument('symbol', help='Trading symbol (e.g., BTCUSDT)')
    parser.add_argument('--side', choices=['BUY', 'SELL'], help='Order side (required for create)')
    parser.add_argument('--quantity', type=float, help='Total quantity (required for create)')
    parser.add_argument('--intervals', type=int, help='Number of intervals (required for create)')
    parser.add_argument('--timeframe', type=int, help='Time frame in seconds (required for create)')
    parser.add_argument('--order-type', choices=['MARKET', 'LIMIT'], default='MARKET', help='Order type')
    parser.add_argument('--limit-price', type=float, help='Limit price for LIMIT orders')
    parser.add_argument('--twap-id', help='TWAP ID (required for start, status, cancel, report)')
    parser.add_argument('--auto-start', action='store_true', help='Start execution immediately after creation')
    
    args = parser.parse_args()
    
    try:
        manager = TWAPOrderManager()
        
        if args.action == 'create':
            if not all([args.side, args.quantity, args.intervals, args.timeframe]):
                print("Error: --side, --quantity, --intervals, and --timeframe are required for create action")
                sys.exit(1)
            
            # Show TWAP analysis
            quantity_per_order = args.quantity / args.intervals
            time_per_order = args.timeframe / args.intervals
            
            print(f"\n=== TWAP Order Analysis ===")
            print(f"Symbol: {args.symbol}")
            print(f"Side: {args.side}")
            print(f"Total Quantity: {args.quantity}")
            print(f"Intervals: {args.intervals}")
            print(f"Time Frame: {args.timeframe} seconds ({args.timeframe/60:.1f} minutes)")
            print(f"Quantity per Order: {quantity_per_order:.6f}")
            print(f"Time between Orders: {time_per_order:.1f} seconds")
            print(f"Order Type: {args.order_type}")
            
            if args.order_type == 'LIMIT':
                if not args.limit_price:
                    current_price = manager.client.get_current_price(args.symbol)
                    print(f"Current Price: ${current_price:.4f} (no limit price specified)")
                else:
                    print(f"Limit Price: ${args.limit_price:.4f}")
            
            # Get confirmation
            confirm = input(f"\nCreate TWAP order? (y/N): ")
            if confirm.lower() != 'y':
                print("Order cancelled.")
                return
            
            # Create TWAP order
            result = manager.create_twap_order(
                args.symbol, args.side, args.quantity, args.intervals, args.timeframe, args.order_type
            )
            
            print(f"\n=== TWAP Order Created ===")
            print(f"TWAP ID: {result['twap_id']}")
            print(f"Status: {result['status']}")
            
            if args.auto_start:
                print(f"\nStarting TWAP execution...")
                thread = manager.start_twap_execution(result['twap_id'], args.limit_price)
                
                # Monitor progress
                while thread.is_alive():
                    time.sleep(10)
                    status = manager.get_twap_status(result['twap_id'])
                    print(f"Progress: {status['progress_percent']:.1f}% "
                          f"({status['orders_completed']}/{status['total_orders']} orders)")
                
                # Show final results
                final_status = manager.get_twap_status(result['twap_id'])
                print(f"\n=== TWAP Execution Completed ===")
                print(f"Status: {final_status['status']}")
                print(f"Executed: {final_status['executed_quantity']}/{final_status['total_quantity']}")
                if final_status['average_price'] > 0:
                    print(f"Average Price: ${final_status['average_price']:.4f}")
        
        elif args.action == 'start':
            if not args.twap_id:
                print("Error: --twap-id is required for start action")
                sys.exit(1)
            
            print(f"Starting TWAP execution: {args.twap_id}")
            manager.start_twap_execution(args.twap_id, args.limit_price)
            print(f"TWAP execution started in background")
        
        elif args.action == 'status':
            if not args.twap_id:
                print("Error: --twap-id is required for status action")
                sys.exit(1)
            
            status = manager.get_twap_status(args.twap_id)
            
            print(f"\n=== TWAP Order Status ===")
            print(f"TWAP ID: {status['twap_id']}")
            print(f"Status: {status['status']}")
            print(f"Progress: {status['progress_percent']:.1f}%")
            print(f"Executed Quantity: {status['executed_quantity']}/{status['total_quantity']}")
            print(f"Orders Completed: {status['orders_completed']}/{status['total_orders']}")
            print(f"Execution Time: {status['execution_time']:.1f} seconds")
            if status['average_price'] > 0:
                print(f"Average Price: ${status['average_price']:.4f}")
        
        elif args.action == 'cancel':
            if not args.twap_id:
                print("Error: --twap-id is required for cancel action")
                sys.exit(1)
            
            result = manager.cancel_twap_order(args.twap_id)
            print(f"\n=== TWAP Order Cancelled ===")
            print(f"TWAP ID: {result['twap_id']}")
            print(f"Executed: {result['executed_quantity']}/{result['total_quantity']}")
            print(f"Cancelled Orders: {len(result['cancelled_orders'])}")
        
        elif args.action == 'report':
            if not args.twap_id:
                print("Error: --twap-id is required for report action")
                sys.exit(1)
            
            report = manager.get_twap_performance_report(args.twap_id)
            
            print(f"\n=== TWAP Performance Report ===")
            print(f"TWAP ID: {report['twap_id']}")
            print(f"Symbol: {report['symbol']}")
            print(f"Side: {report['side']}")
            print(f"Completion Rate: {report['completion_rate']:.1f}%")
            print(f"Average Execution Price: ${report['average_execution_price']:.4f}")
            print(f"Current Market Price: ${report['current_market_price']:.4f}")
            print(f"Price Improvement: ${report['price_improvement']:.4f} ({report['price_improvement_percent']:+.2f}%)")
            print(f"Total Cost: ${report['total_cost']:.2f}")
            print(f"Execution Time: {report['execution_time']:.1f} seconds")
            print(f"Orders Executed: {report['orders_executed']}/{report['planned_intervals']}")
        
        elif args.action == 'list':
            active_orders = {k: v for k, v in manager.active_twap_orders.items()}
            
            if not active_orders:
                print("No TWAP orders found")
                return
            
            print(f"\n=== TWAP Orders ===")
            for twap_id, twap_data in active_orders.items():
                status = manager.get_twap_status(twap_id)
                print(f"\nTWAP ID: {twap_id}")
                print(f"Symbol: {twap_data['symbol']}")
                print(f"Side: {twap_data['side']}")
                print(f"Status: {status['status']}")
                print(f"Progress: {status['progress_percent']:.1f}%")
                print(f"Created: {datetime.fromtimestamp(twap_data['created_at']).strftime('%Y-%m-%d %H:%M:%S')}")
    
    except ValidationError as e:
        print(f"Validation Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
