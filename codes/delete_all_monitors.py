#!/usr/bin/env python3
"""
Delete All Monitors Script for Uptime Kuma
Safely removes all monitors from Uptime Kuma instance
"""

import argparse
import logging
import sys
from typing import List, Dict, Any
from uptime_kuma_api import UptimeKumaApi

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('uptime_kuma_delete.log')
    ]
)
logger = logging.getLogger(__name__)

class UptimeKumaDeleter:
    def __init__(self, server_url: str):
        """
        Initialize Uptime Kuma deleter
        
        Args:
            server_url: Uptime Kuma server URL (e.g., http://localhost:3000)
        """
        self.server_url = server_url
        self.api = None
        
    def connect(self) -> bool:
        """Connect to Uptime Kuma API"""
        try:
            self.api = UptimeKumaApi(self.server_url)
            logger.info(f"Connected to Uptime Kuma at {self.server_url}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Uptime Kuma: {str(e)}")
            return False
    
    def login(self, username: str, password: str) -> bool:
        """Login to Uptime Kuma"""
        try:
            self.api.login(username, password)
            logger.info("Successfully logged in to Uptime Kuma")
            return True
        except Exception as e:
            logger.error(f"Failed to login: {str(e)}")
            return False
    
    def get_all_monitors(self) -> List[Dict[str, Any]]:
        """Get list of all monitors"""
        try:
            monitors = self.api.get_monitors()
            logger.info(f"Found {len(monitors)} monitors")
            return monitors
        except Exception as e:
            logger.error(f"Failed to get monitors: {str(e)}")
            return []
    
    def delete_monitor(self, monitor_id: int, monitor_name: str, dry_run: bool = False) -> tuple[bool, str]:
        """
        Delete a single monitor
        
        Args:
            monitor_id: Monitor ID to delete
            monitor_name: Monitor name for logging
            dry_run: If True, don't actually delete the monitor
            
        Returns:
            Tuple of (success, message)
        """
        if dry_run:
            return True, f"Would delete monitor '{monitor_name}' (ID: {monitor_id}) - DRY RUN"
        
        try:
            result = self.api.delete_monitor(monitor_id)
            if isinstance(result, dict):
                if result.get('msg') == 'Deleted Successfully.':
                    return True, f"Deleted monitor '{monitor_name}' (ID: {monitor_id})"
                else:
                    return False, f"Failed to delete monitor '{monitor_name}': {result}"
            else:
                return True, f"Deleted monitor '{monitor_name}' (ID: {monitor_id})"
        except Exception as e:
            error_msg = str(e)
            return False, f"Error deleting monitor '{monitor_name}' (ID: {monitor_id}): {error_msg}"
    
    def delete_all_monitors(self, dry_run: bool = False, confirm: bool = False) -> Dict[str, Any]:
        """
        Delete all monitors
        
        Args:
            dry_run: If True, don't actually delete monitors
            confirm: If True, skip interactive confirmation
            
        Returns:
            Delete results summary
        """
        results = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'errors': [],
            'details': []
        }
        
        try:
            # Get all monitors
            monitors = self.get_all_monitors()
            if not monitors:
                results['errors'].append("No monitors found or failed to retrieve monitors")
                return results
            
            results['total'] = len(monitors)
            
            # Show what will be deleted
            print(f"\nFound {len(monitors)} monitors:")
            for monitor in monitors:
                monitor_id = monitor.get('id')
                monitor_name = monitor.get('name', 'Unknown')
                monitor_url = monitor.get('url', 'N/A')
                # Handle Unicode in monitor names safely
                safe_name = monitor_name.encode('ascii', 'ignore').decode('ascii') if monitor_name else 'Unknown'
                print(f"  - ID: {monitor_id}, Name: {safe_name}, URL: {monitor_url}")
            
            # Confirmation prompt
            if not dry_run and not confirm:
                print(f"\n[WARNING] This will delete ALL {len(monitors)} monitors!")
                print("This action cannot be undone.")
                
                response = input("\nAre you sure you want to continue? (yes/no): ").lower().strip()
                if response not in ['yes', 'y']:
                    print("Operation cancelled.")
                    return results
            
            if dry_run:
                print("\n[DRY RUN] DRY RUN MODE - No monitors will be deleted")
            else:
                print(f"\n[DELETE] Starting deletion of {len(monitors)} monitors...")
            
            # Delete each monitor
            for monitor in monitors:
                monitor_id = monitor.get('id')
                monitor_name = monitor.get('name', f'Monitor-{monitor_id}')
                
                try:
                    success, message = self.delete_monitor(monitor_id, monitor_name, dry_run)
                    
                    if success:
                        results['success'] += 1
                        logger.info(message)
                    else:
                        results['failed'] += 1
                        logger.error(message)
                    
                    results['details'].append({
                        'id': monitor_id,
                        'name': monitor_name,
                        'success': success,
                        'message': message
                    })
                    
                except Exception as e:
                    results['failed'] += 1
                    error_msg = f"Error processing monitor {monitor_id} ({monitor_name}): {str(e)}"
                    logger.error(error_msg)
                    results['details'].append({
                        'id': monitor_id,
                        'name': monitor_name,
                        'success': False,
                        'message': error_msg
                    })
            
        except Exception as e:
            error_msg = f"Error during bulk delete operation: {str(e)}"
            logger.error(error_msg)
            results['errors'].append(error_msg)
        
        return results
    
    def disconnect(self):
        """Disconnect from Uptime Kuma API"""
        if self.api:
            try:
                self.api.disconnect()
                logger.info("Disconnected from Uptime Kuma")
            except Exception as e:
                logger.warning(f"Error disconnecting: {str(e)}")

def main():
    parser = argparse.ArgumentParser(description='Delete all monitors from Uptime Kuma')
    parser.add_argument('--server', default='http://localhost:3000', help='Uptime Kuma server URL')
    parser.add_argument('--username', required=True, help='Username for login')
    parser.add_argument('--password', required=True, help='Password for login')
    parser.add_argument('--dry-run', action='store_true', help='Preview deletions without actually deleting')
    parser.add_argument('--yes', action='store_true', help='Skip confirmation prompt (dangerous!)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Initialize deleter
    deleter = UptimeKumaDeleter(args.server)
    
    try:
        # Connect to Uptime Kuma
        if not deleter.connect():
            sys.exit(1)
        
        # Login
        if not deleter.login(args.username, args.password):
            sys.exit(1)
        
        # Delete all monitors
        logger.info("Starting bulk delete operation")
        results = deleter.delete_all_monitors(args.dry_run, args.yes)
        
        # Print summary
        print("\n" + "="*60)
        print("DELETE SUMMARY")
        print("="*60)
        print(f"Total monitors found: {results['total']}")
        print(f"Successfully deleted: {results['success']}")
        print(f"Failed to delete: {results['failed']}")
        
        if results['errors']:
            print(f"\nErrors:")
            for error in results['errors']:
                print(f"  - {error}")
        
        if args.verbose and results['details']:
            print(f"\nDetailed Results:")
            for detail in results['details']:
                status = "OK" if detail['success'] else "FAIL"
                print(f"  {status} ID {detail['id']}: {detail['name']} - {detail['message']}")
        
        if args.dry_run:
            print("\n[DRY RUN] This was a DRY RUN - no monitors were actually deleted")
        else:
            print(f"\n[SUCCESS] Delete operation completed!")
            if results['success'] > 0:
                print(f"   {results['success']} monitors were successfully deleted")
            if results['failed'] > 0:
                print(f"   {results['failed']} monitors failed to delete")
        
    except KeyboardInterrupt:
        logger.info("Delete operation cancelled by user")
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        sys.exit(1)
    finally:
        deleter.disconnect()

if __name__ == '__main__':
    main()