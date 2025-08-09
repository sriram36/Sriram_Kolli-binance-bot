"""
Report Generator for Binance Futures Trading Bot
"""
import os
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import json
from utils.logger import get_logger

class ReportGenerator:
    """Generate trading reports and analysis"""
    
    def __init__(self, report_dir: str = "reports"):
        self.logger = get_logger("ReportGenerator")
        self.report_dir = report_dir
        os.makedirs(report_dir, exist_ok=True)
    
    def generate_trading_summary(self, log_file: str = "logs/bot.log") -> Dict[str, Any]:
        """Generate trading summary from log file"""
        try:
            summary = {
                'total_orders': 0,
                'successful_orders': 0,
                'failed_orders': 0,
                'market_orders': 0,
                'limit_orders': 0,
                'oco_orders': 0,
                'twap_orders': 0,
                'grid_orders': 0,
                'stop_orders': 0,
                'symbols_traded': set(),
                'total_volume': 0.0,
                'errors': [],
                'performance_metrics': {},
                'time_range': {'start': None, 'end': None}
            }
            
            if not os.path.exists(log_file):
                self.logger.warning(f"Log file not found: {log_file}")
                return summary
            
            with open(log_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    
                    # Parse timestamps
                    if line and ' - ' in line:
                        timestamp_str = line.split(' - ')[0]
                        try:
                            timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
                            if summary['time_range']['start'] is None:
                                summary['time_range']['start'] = timestamp
                            summary['time_range']['end'] = timestamp
                        except:
                            pass
                    
                    # Count order attempts
                    if 'ATTEMPT:' in line:
                        summary['total_orders'] += 1
                        
                        # Extract symbol
                        if ' - ' in line:
                            parts = line.split(' - ')
                            if len(parts) > 1:
                                order_info = parts[1]
                                if ' ' in order_info:
                                    tokens = order_info.split()
                                    if len(tokens) >= 3:
                                        symbol = tokens[2]
                                        summary['symbols_traded'].add(symbol)
                        
                        # Count order types
                        if 'MARKET' in line:
                            summary['market_orders'] += 1
                        elif 'LIMIT' in line:
                            summary['limit_orders'] += 1
                        elif 'OCO' in line:
                            summary['oco_orders'] += 1
                        elif 'TWAP' in line:
                            summary['twap_orders'] += 1
                        elif 'GRID' in line:
                            summary['grid_orders'] += 1
                        elif 'STOP' in line:
                            summary['stop_orders'] += 1
                    
                    # Count successful orders
                    elif 'SUCCESS:' in line:
                        summary['successful_orders'] += 1
                    
                    # Count errors
                    elif 'ERROR:' in line or 'VALIDATION_ERROR:' in line:
                        summary['failed_orders'] += 1
                        summary['errors'].append(line)
            
            # Convert set to list for JSON serialization
            summary['symbols_traded'] = list(summary['symbols_traded'])
            
            # Calculate success rate
            if summary['total_orders'] > 0:
                summary['success_rate'] = (summary['successful_orders'] / summary['total_orders']) * 100
            else:
                summary['success_rate'] = 0
            
            return summary
            
        except Exception as e:
            self.logger.error(f"Failed to generate trading summary: {str(e)}")
            return {}
    
    def save_report_json(self, report_data: Dict[str, Any], filename: str) -> str:
        """Save report data as JSON file"""
        try:
            filepath = os.path.join(self.report_dir, filename)
            
            # Convert datetime objects to strings for JSON serialization
            def convert_datetime(obj):
                if isinstance(obj, datetime):
                    return obj.isoformat()
                elif isinstance(obj, dict):
                    return {k: convert_datetime(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [convert_datetime(item) for item in obj]
                return obj
            
            serializable_data = convert_datetime(report_data)
            
            with open(filepath, 'w') as f:
                json.dump(serializable_data, f, indent=2, default=str)
            
            self.logger.info(f"Report saved to {filepath}")
            return filepath
            
        except Exception as e:
            self.logger.error(f"Failed to save report: {str(e)}")
            raise
    
    def generate_html_report(self, summary: Dict[str, Any]) -> str:
        """Generate HTML report"""
        try:
            html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Binance Futures Trading Bot Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; background-color: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        h1 {{ color: #2c3e50; text-align: center; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
        h2 {{ color: #34495e; border-left: 4px solid #3498db; padding-left: 15px; }}
        .metrics {{ display: flex; flex-wrap: wrap; gap: 20px; margin: 20px 0; }}
        .metric {{ flex: 1; min-width: 200px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 8px; text-align: center; }}
        .metric h3 {{ margin: 0; font-size: 2em; }}
        .metric p {{ margin: 5px 0 0 0; opacity: 0.9; }}
        .success {{ background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%) !important; }}
        .error {{ background: linear-gradient(135deg, #ff6b6b 0%, #ee5a52 100%) !important; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background-color: #3498db; color: white; }}
        tr:hover {{ background-color: #f5f5f5; }}
        .error-box {{ background-color: #ffebee; border: 1px solid #ffcdd2; padding: 15px; border-radius: 5px; margin: 10px 0; }}
        .timestamp {{ color: #7f8c8d; font-size: 0.9em; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 Binance Futures Trading Bot Report</h1>
        
        <div class="timestamp">Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}</div>
        
        <h2>📊 Performance Metrics</h2>
        <div class="metrics">
            <div class="metric">
                <h3>{summary.get('total_orders', 0)}</h3>
                <p>Total Orders</p>
            </div>
            <div class="metric success">
                <h3>{summary.get('successful_orders', 0)}</h3>
                <p>Successful Orders</p>
            </div>
            <div class="metric error">
                <h3>{summary.get('failed_orders', 0)}</h3>
                <p>Failed Orders</p>
            </div>
            <div class="metric">
                <h3>{summary.get('success_rate', 0):.1f}%</h3>
                <p>Success Rate</p>
            </div>
        </div>
        
        <h2>📈 Order Type Breakdown</h2>
        <table>
            <tr>
                <th>Order Type</th>
                <th>Count</th>
                <th>Percentage</th>
            </tr>
            <tr><td>Market Orders</td><td>{summary.get('market_orders', 0)}</td><td>{(summary.get('market_orders', 0) / max(summary.get('total_orders', 1), 1) * 100):.1f}%</td></tr>
            <tr><td>Limit Orders</td><td>{summary.get('limit_orders', 0)}</td><td>{(summary.get('limit_orders', 0) / max(summary.get('total_orders', 1), 1) * 100):.1f}%</td></tr>
            <tr><td>OCO Orders</td><td>{summary.get('oco_orders', 0)}</td><td>{(summary.get('oco_orders', 0) / max(summary.get('total_orders', 1), 1) * 100):.1f}%</td></tr>
            <tr><td>TWAP Orders</td><td>{summary.get('twap_orders', 0)}</td><td>{(summary.get('twap_orders', 0) / max(summary.get('total_orders', 1), 1) * 100):.1f}%</td></tr>
            <tr><td>Grid Orders</td><td>{summary.get('grid_orders', 0)}</td><td>{(summary.get('grid_orders', 0) / max(summary.get('total_orders', 1), 1) * 100):.1f}%</td></tr>
            <tr><td>Stop Orders</td><td>{summary.get('stop_orders', 0)}</td><td>{(summary.get('stop_orders', 0) / max(summary.get('total_orders', 1), 1) * 100):.1f}%</td></tr>
        </table>
        
        <h2>💱 Symbols Traded</h2>
        <p>{', '.join(summary.get('symbols_traded', []))}</p>
        
        <h2>⏱️ Trading Period</h2>
        <p>
            <strong>Start:</strong> {summary.get('time_range', {}).get('start', 'N/A')}<br>
            <strong>End:</strong> {summary.get('time_range', {}).get('end', 'N/A')}
        </p>
"""
            
            # Add errors section if any
            errors = summary.get('errors', [])
            if errors:
                html_content += f"""
        <h2>❌ Recent Errors ({len(errors)} total)</h2>
        <div style="max-height: 300px; overflow-y: auto;">
"""
                for error in errors[-10:]:  # Show last 10 errors
                    html_content += f'<div class="error-box">{error}</div>\n'
                
                html_content += "</div>"
            
            html_content += """
    </div>
</body>
</html>"""
            
            # Save HTML report
            html_file = os.path.join(self.report_dir, f"trading_report_{int(time.time())}.html")
            with open(html_file, 'w') as f:
                f.write(html_content)
            
            self.logger.info(f"HTML report generated: {html_file}")
            return html_file
            
        except Exception as e:
            self.logger.error(f"Failed to generate HTML report: {str(e)}")
            raise
    
    def create_performance_analysis(self, orders_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create performance analysis from orders data"""
        try:
            if not orders_data:
                return {}
            
            analysis = {
                'total_trades': len(orders_data),
                'profitable_trades': 0,
                'losing_trades': 0,
                'total_pnl': 0.0,
                'win_rate': 0.0,
                'average_profit': 0.0,
                'average_loss': 0.0,
                'largest_win': 0.0,
                'largest_loss': 0.0,
                'profit_factor': 0.0,
                'sharpe_ratio': 0.0
            }
            
            profits = []
            losses = []
            
            for order in orders_data:
                pnl = order.get('pnl', 0)
                if pnl > 0:
                    analysis['profitable_trades'] += 1
                    profits.append(pnl)
                    if pnl > analysis['largest_win']:
                        analysis['largest_win'] = pnl
                elif pnl < 0:
                    analysis['losing_trades'] += 1
                    losses.append(abs(pnl))
                    if abs(pnl) > analysis['largest_loss']:
                        analysis['largest_loss'] = abs(pnl)
                
                analysis['total_pnl'] += pnl
            
            # Calculate metrics
            if analysis['total_trades'] > 0:
                analysis['win_rate'] = (analysis['profitable_trades'] / analysis['total_trades']) * 100
            
            if profits:
                analysis['average_profit'] = sum(profits) / len(profits)
            
            if losses:
                analysis['average_loss'] = sum(losses) / len(losses)
            
            # Profit factor (gross profit / gross loss)
            gross_profit = sum(profits)
            gross_loss = sum(losses)
            if gross_loss > 0:
                analysis['profit_factor'] = gross_profit / gross_loss
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Failed to create performance analysis: {str(e)}")
            return {}
    
    def export_csv_report(self, data: List[Dict[str, Any]], filename: str) -> str:
        """Export data as CSV report"""
        try:
            import csv
            
            if not data:
                self.logger.warning("No data to export")
                return ""
            
            csv_file = os.path.join(self.report_dir, filename)
            
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                if data:
                    fieldnames = data[0].keys()
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(data)
            
            self.logger.info(f"CSV report exported: {csv_file}")
            return csv_file
            
        except Exception as e:
            self.logger.error(f"Failed to export CSV report: {str(e)}")
            raise
    
    def generate_full_report(self, log_file: str = "logs/bot.log") -> Dict[str, str]:
        """Generate complete trading report with multiple formats"""
        try:
            self.logger.info("Generating comprehensive trading report...")
            
            # Generate trading summary
            summary = self.generate_trading_summary(log_file)
            
            if not summary:
                raise ValueError("Failed to generate trading summary")
            
            # Save JSON report
            json_file = self.save_report_json(summary, f"trading_summary_{int(time.time())}.json")
            
            # Generate HTML report
            html_file = self.generate_html_report(summary)
            
            # Generate text report
            text_report = self._generate_text_report(summary)
            text_file = os.path.join(self.report_dir, f"trading_report_{int(time.time())}.txt")
            with open(text_file, 'w') as f:
                f.write(text_report)
            
            report_files = {
                'json': json_file,
                'html': html_file,
                'text': text_file
            }
            
            self.logger.info(f"Complete report generated successfully")
            return report_files
            
        except Exception as e:
            self.logger.error(f"Failed to generate full report: {str(e)}")
            raise
    
    def _generate_text_report(self, summary: Dict[str, Any]) -> str:
        """Generate text format report"""
        report = f"""
BINANCE FUTURES TRADING BOT REPORT
==================================
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}

PERFORMANCE SUMMARY
------------------
Total Orders: {summary.get('total_orders', 0)}
Successful Orders: {summary.get('successful_orders', 0)}
Failed Orders: {summary.get('failed_orders', 0)}
Success Rate: {summary.get('success_rate', 0):.1f}%

ORDER TYPE BREAKDOWN
-------------------
Market Orders: {summary.get('market_orders', 0)}
Limit Orders: {summary.get('limit_orders', 0)}
OCO Orders: {summary.get('oco_orders', 0)}
TWAP Orders: {summary.get('twap_orders', 0)}
Grid Orders: {summary.get('grid_orders', 0)}
Stop Orders: {summary.get('stop_orders', 0)}

SYMBOLS TRADED
--------------
{', '.join(summary.get('symbols_traded', []))}

TRADING PERIOD
--------------
Start: {summary.get('time_range', {}).get('start', 'N/A')}
End: {summary.get('time_range', {}).get('end', 'N/A')}
"""
        
        errors = summary.get('errors', [])
        if errors:
            report += f"\n\nERRORS ({len(errors)} total)\n"
            report += "-" * 20 + "\n"
            for error in errors[-5:]:  # Show last 5 errors
                report += f"{error}\n"
        
        return report

# Global report generator instance
report_generator = ReportGenerator()

def generate_report(log_file: str = "logs/bot.log") -> Dict[str, str]:
    """Convenience function to generate full report"""
    return report_generator.generate_full_report(log_file)
