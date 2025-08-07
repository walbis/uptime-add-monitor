#!/usr/bin/env python3
"""
Excel to Uptime Kuma Monitor Import Script
Reads monitor configurations from Excel file and creates monitors in Uptime Kuma
"""

import argparse
import logging
import sys
import socket
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Any
import pandas as pd
from uptime_kuma_api import UptimeKumaApi, MonitorType

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('uptime_kuma_import.log')
    ]
)
logger = logging.getLogger(__name__)

class UptimeKumaImporter:
    def __init__(self, server_url: str, api_key: str):
        """
        Initialize Uptime Kuma importer
        
        Args:
            server_url: Uptime Kuma server URL (e.g., http://localhost:3000)
            api_key: API key for authentication
        """
        self.server_url = server_url
        self.api_key = api_key
        self.api = None
        self.existing_monitors = {}
        self.existing_groups = {}
        self.existing_tags = {}
        
    def connect(self) -> bool:
        """Connect to Uptime Kuma API"""
        try:
            self.api = UptimeKumaApi(self.server_url)
            # Note: The uptime-kuma-api library primarily uses username/password authentication
            # For API key authentication, we'll need to handle this differently
            # For now, we'll assume you have a default admin user setup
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
            self._load_existing_monitors()
            self._load_existing_tags()
            return True
        except Exception as e:
            logger.error(f"Failed to login: {str(e)}")
            return False
    
    def _load_existing_monitors(self):
        """Load existing monitors to avoid duplicates"""
        try:
            monitors = self.api.get_monitors()
            self.existing_monitors = {monitor['name']: monitor for monitor in monitors}
            logger.info(f"Loaded {len(self.existing_monitors)} existing monitors")
        except Exception as e:
            logger.warning(f"Could not load existing monitors: {str(e)}")
            self.existing_monitors = {}
    
    def _load_existing_tags(self):
        """Load existing tags"""
        try:
            if hasattr(self.api, 'get_tags'):
                tags = self.api.get_tags()
                self.existing_tags = {tag['name']: tag['id'] for tag in tags}
                logger.info(f"Loaded {len(self.existing_tags)} existing tags")
            else:
                logger.info("Tags not supported by current API version")
                self.existing_tags = {}
        except Exception as e:
            logger.info(f"Tags not supported or failed to load: {str(e)}")
            self.existing_tags = {}
    
    def get_or_create_tag(self, tag_name: str, tag_value: str = None) -> Optional[int]:
        """
        Get existing tag ID or create new tag
        
        Args:
            tag_name: Tag name (e.g., 'env', 'type')
            tag_value: Tag value (e.g., 'test', 'api-openshift')
            
        Returns:
            Tag ID or None if not supported
        """
        # Create full tag name with value
        full_tag_name = f"{tag_name}:{tag_value}" if tag_value else tag_name
        
        # Check if tag already exists
        if full_tag_name in self.existing_tags:
            return self.existing_tags[full_tag_name]
        
        try:
            if hasattr(self.api, 'add_tag'):
                # API requires a color parameter for tags
                result = self.api.add_tag(name=full_tag_name, color="#007BFF")  # Default blue color
                if isinstance(result, dict) and result.get('id'):
                    tag_id = result['id']
                    self.existing_tags[full_tag_name] = tag_id
                    logger.info(f"Created tag: {full_tag_name} (ID: {tag_id})")
                    return tag_id
                else:
                    logger.warning(f"Failed to create tag: {full_tag_name}")
                    return None
            else:
                logger.info(f"Tag creation not supported, will use description instead")
                return None
        except Exception as e:
            logger.info(f"Tag creation failed: {str(e)}")
            return None
    
    def resolve_hostname_to_ip(self, hostname: str) -> Optional[str]:
        """
        Resolve hostname to IP address using nslookup
        
        Args:
            hostname: Hostname to resolve
            
        Returns:
            IP address or None if resolution fails
        """
        try:
            # Remove protocol if present
            clean_hostname = hostname.replace('https://', '').replace('http://', '').split('/')[0].split(':')[0]
            
            # Try socket.gethostbyname first (faster)
            ip = socket.gethostbyname(clean_hostname)
            logger.info(f"Resolved {clean_hostname} to {ip}")
            return ip
        except socket.gaierror:
            try:
                # Fallback to nslookup command
                result = subprocess.run(['nslookup', clean_hostname], 
                                      capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    lines = result.stdout.split('\n')
                    for line in lines:
                        if 'Address:' in line and not line.startswith('Server:'):
                            ip = line.split('Address:')[1].strip()
                            logger.info(f"Resolved {clean_hostname} to {ip} via nslookup")
                            return ip
            except (subprocess.TimeoutExpired, subprocess.SubprocessError, FileNotFoundError):
                pass
            
            logger.warning(f"Could not resolve hostname: {clean_hostname}")
            return None
    
    def process_url_by_type(self, url: str, port: int, url_type: str) -> str:
        """
        Process URL based on TYPE field
        
        Args:
            url: Original URL from Excel
            port: Port number from Excel
            url_type: TYPE field value (URL, IP, URLtoIP)
            
        Returns:
            Processed URL for monitoring
        """
        if url_type == 'URL':
            # Direct URL usage, add port if not already present
            if ':' in url.split('//')[1] if '//' in url else ':' not in url:
                return url  # Port already in URL
            else:
                return f"{url}:{port}"
        
        elif url_type == 'IP':
            # Direct IP usage with https protocol
            clean_ip = url.replace('https://', '').replace('http://', '').split('/')[0].split(':')[0]
            return f"https://{clean_ip}:{port}"
        
        elif url_type == 'URLtoIP':
            # Resolve URL to IP, then use IP with https
            resolved_ip = self.resolve_hostname_to_ip(url)
            if resolved_ip:
                return f"https://{resolved_ip}:{port}"
            else:
                logger.warning(f"Failed to resolve {url}, using original URL")
                return f"{url}:{port}"
        
        else:
            logger.warning(f"Unknown URL type: {url_type}, using URL as-is")
            return f"{url}:{port}"
    
    def get_group_info(self, group_path: str) -> str:
        """
        Get group information for monitor description
        
        Args:
            group_path: Group path like 'k8s/Openshift/Test'
            
        Returns:
            Formatted group information string
        """
        if not group_path or group_path.strip() == '':
            return ""
        
        return f"Group: {group_path}"
    
    def validate_excel_data(self, df: pd.DataFrame) -> tuple[bool, List[str]]:
        """
        Validate Excel data structure and required fields
        
        Args:
            df: Pandas DataFrame with monitor data
            
        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        # Handle both 'name' and 'NAME' columns
        name_col = 'NAME' if 'NAME' in df.columns else 'name'
        required_columns = [name_col]
        
        # Check for required columns
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            errors.append(f"Missing required columns: {', '.join(missing_columns)}")
        
        # Check for empty names
        if name_col in df.columns:
            empty_names = df[df[name_col].isna() | (df[name_col] == '')].index.tolist()
            if empty_names:
                errors.append(f"Empty monitor names found in rows: {[i+2 for i in empty_names]}")
        
        # Check for duplicate names within the Excel (considering port and type-based uniqueness)
        if name_col in df.columns:
            # Create unique names with port and type if available
            port_col = 'PORT' if 'PORT' in df.columns else 'port'
            type_col = 'TYPE' if 'TYPE' in df.columns else 'type'
            
            def create_unique_name(row):
                base_name = str(row[name_col]).strip()
                
                # Use Name+Type format for validation (same as processing)
                if type_col in df.columns and pd.notna(row[type_col]):
                    type_suffix = str(row[type_col]).strip()
                    return f"{base_name}-{type_suffix}"
                else:
                    return base_name
            
            df_temp = df.copy()
            df_temp['unique_name'] = df_temp.apply(create_unique_name, axis=1)
            duplicates = df_temp[df_temp['unique_name'].duplicated()]['unique_name'].tolist()
            
            if duplicates:
                errors.append(f"Duplicate monitor names found: {', '.join(duplicates)}")
        
        return len(errors) == 0, errors
    
    def process_monitor_data(self, row: pd.Series) -> Dict[str, Any]:
        """
        Process a single row of Excel data into monitor configuration
        
        Args:
            row: Pandas Series representing one monitor
            
        Returns:
            Monitor configuration dictionary
        """
        # Handle both 'name' and 'NAME' columns - use friendly name from Excel
        name_col = 'NAME' if 'NAME' in row else 'name'
        base_name = str(row[name_col]).strip() if pd.notna(row[name_col]) else 'Unknown'
        
        # Friendly Name format: Name+Type (as requested)
        type_col = 'TYPE' if 'TYPE' in row else 'type'
        if type_col in row and pd.notna(row[type_col]):
            type_suffix = str(row[type_col]).strip()
            monitor_name = f"{base_name}-{type_suffix}"
        else:
            monitor_name = base_name
        
        # Set default values according to uptime-kuma-api documentation
        monitor_config = {
            'name': monitor_name,
            'type': MonitorType.HTTP,
            'interval': 60,
            'method': 'GET'
        }
        
        # Always use HTTP type for URL monitoring
        monitor_config['type'] = MonitorType.HTTP
        
        # Process URL based on TYPE field logic
        url_col = 'URL' if 'URL' in row else 'url'
        port_col = 'PORT' if 'PORT' in row else 'port'
        if url_col in row and pd.notna(row[url_col]) and port_col in row and pd.notna(row[port_col]) and type_col in row and pd.notna(row[type_col]):
            url_value = str(row[url_col]).strip()
            port_value = int(row[port_col])
            type_value = str(row[type_col]).strip()
            
            # Process URL according to TYPE logic
            processed_url = self.process_url_by_type(url_value, port_value, type_value)
            monitor_config['url'] = processed_url
            
            logger.info(f"Processed URL for {monitor_name}: {url_value} ({type_value}) -> {processed_url}")
        elif monitor_config['type'] == MonitorType.HTTP:
            logger.warning(f"Monitor '{monitor_config['name']}' is HTTP type but missing URL, PORT, or TYPE")
        
        # Set optional fields (only supported by uptime-kuma-api)
        optional_fields = {
            'method': 'method',
            'interval': 'interval',
            'description': 'description'
        }
        
        for excel_col, api_field in optional_fields.items():
            if excel_col in row and pd.notna(row[excel_col]):
                value = row[excel_col]
                if excel_col == 'interval':
                    # Ensure interval is integer
                    try:
                        monitor_config[api_field] = int(value)
                    except (ValueError, TypeError):
                        logger.warning(f"Invalid interval value for '{monitor_config['name']}', using default")
                else:
                    monitor_config[api_field] = str(value).strip()
        
        # Process tags - create actual tags (not just description)
        tag_ids = []
        description_parts = []
        
        # Add original description if exists
        if 'description' in row and pd.notna(row['description']):
            description_parts.append(str(row['description']).strip())
        
        # Process all TAG: columns to create actual tags
        for col_name in row.index:
            if col_name.startswith('TAG:') and pd.notna(row[col_name]):
                tag_key = col_name.replace('TAG:', '').lower()  # e.g., 'TAG:ENV' -> 'env'
                tag_value = str(row[col_name]).strip()
                if tag_value:
                    # Try to create actual tag
                    tag_id = self.get_or_create_tag(tag_key, tag_value)
                    if tag_id:
                        tag_ids.append(tag_id)
                        logger.info(f"Added tag {tag_key}:{tag_value} (ID: {tag_id}) to monitor {monitor_name}")
                    else:
                        # Fallback to description if tags not supported
                        description_parts.append(f"{tag_key}: {tag_value}")
        
        # Add tags to monitor config if we have tag IDs
        if tag_ids:
            monitor_config['tags'] = tag_ids
        
        # Handle Monitor Group - add to description (API doesn't support real groups)
        if 'Monitor Group' in row and pd.notna(row['Monitor Group']):
            group_path = str(row['Monitor Group']).strip()
            if group_path:
                # Add group information to description since API doesn't support real groups
                group_info = self.get_group_info(group_path)
                if group_info:
                    description_parts.append(group_info)
                    logger.info(f"Added group info to monitor '{monitor_name}': {group_path}")
        
        # Create description
        if description_parts:
            monitor_config['description'] = ' | '.join(description_parts)
        
        return monitor_config
    
    def create_monitor(self, monitor_config: Dict[str, Any], dry_run: bool = False) -> tuple[bool, str]:
        """
        Create a monitor in Uptime Kuma
        
        Args:
            monitor_config: Monitor configuration dictionary
            dry_run: If True, don't actually create the monitor
            
        Returns:
            Tuple of (success, message)
        """
        monitor_name = monitor_config['name']
        
        # Check if monitor already exists
        if monitor_name in self.existing_monitors:
            return False, f"Monitor '{monitor_name}' already exists"
        
        if dry_run:
            return True, f"Would create monitor '{monitor_name}' (dry run)"
        
        try:
            # Extract tags from config before creating monitor (API doesn't support tags parameter)
            tag_ids = monitor_config.pop('tags', [])
            
            # Create the monitor first
            result = self.api.add_monitor(**monitor_config)
            
            monitor_id = None
            if isinstance(result, dict):
                if result.get('msg') == 'Added Successfully.' and result.get('monitorID'):
                    monitor_id = result['monitorID']
                    self.existing_monitors[monitor_name] = {'id': monitor_id}
                elif result.get('monitorId'):  # Alternative key name
                    monitor_id = result['monitorId']
                    self.existing_monitors[monitor_name] = {'id': monitor_id}
                else:
                    return False, f"Failed to create monitor '{monitor_name}': {result}"
            else:
                return False, f"Failed to create monitor '{monitor_name}': {result}"
            
            # Now assign tags to the monitor if we have any
            if monitor_id and tag_ids:
                for tag_id in tag_ids:
                    try:
                        if hasattr(self.api, 'add_monitor_tag'):
                            # Correct parameter order: tag_id, monitor_id, value
                            tag_result = self.api.add_monitor_tag(tag_id, monitor_id, "")
                            logger.info(f"Assigned tag {tag_id} to monitor {monitor_name} (ID: {monitor_id})")
                        else:
                            logger.info(f"Monitor tag assignment not supported by API")
                            break
                    except Exception as e:
                        logger.warning(f"Failed to assign tag {tag_id} to monitor {monitor_name}: {str(e)}")
            
            return True, f"Created monitor '{monitor_name}' with ID {monitor_id}"
            
        except Exception as e:
            error_msg = str(e)
            return False, f"Error creating monitor '{monitor_name}': {error_msg}"
    
    def import_from_excel(self, excel_file: str, dry_run: bool = False) -> Dict[str, Any]:
        """
        Import monitors from Excel file
        
        Args:
            excel_file: Path to Excel file
            dry_run: If True, don't actually create monitors
            
        Returns:
            Import results summary
        """
        results = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'skipped': 0,
            'errors': [],
            'details': []
        }
        
        try:
            # Read Excel file
            df = pd.read_excel(excel_file)
            logger.info(f"Read {len(df)} rows from {excel_file}")
            
            # Validate data
            is_valid, validation_errors = self.validate_excel_data(df)
            if not is_valid:
                results['errors'].extend(validation_errors)
                return results
            
            results['total'] = len(df)
            
            # Process each row
            for index, row in df.iterrows():
                try:
                    monitor_config = self.process_monitor_data(row)
                    success, message = self.create_monitor(monitor_config, dry_run)
                    
                    if success:
                        results['success'] += 1
                        logger.info(f"Row {index + 2}: {message}")
                    else:
                        if "already exists" in message:
                            results['skipped'] += 1
                            logger.info(f"Row {index + 2}: {message}")
                        else:
                            results['failed'] += 1
                            logger.error(f"Row {index + 2}: {message}")
                    
                    results['details'].append({
                        'row': index + 2,
                        'name': monitor_config['name'],
                        'success': success,
                        'message': message
                    })
                    
                except Exception as e:
                    results['failed'] += 1
                    error_msg = f"Error processing row {index + 2}: {str(e)}"
                    logger.error(error_msg)
                    results['details'].append({
                        'row': index + 2,
                        'name': f"Row {index + 2}",
                        'success': False,
                        'message': error_msg
                    })
            
        except Exception as e:
            error_msg = f"Error reading Excel file: {str(e)}"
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
    parser = argparse.ArgumentParser(description='Import monitors from Excel to Uptime Kuma')
    parser.add_argument('excel_file', help='Path to Excel file containing monitor data')
    parser.add_argument('--server', default='http://localhost:3000', help='Uptime Kuma server URL')
    parser.add_argument('--api-key', default='uk1_lBFMst6Q2jnx06RjwCEtS2NsdGQIt60nLSdrGUAx', 
                       help='API key for authentication')
    parser.add_argument('--username', help='Username for login (required if not using API key auth)')
    parser.add_argument('--password', help='Password for login (required if not using API key auth)')
    parser.add_argument('--dry-run', action='store_true', help='Preview changes without creating monitors')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Check if Excel file exists
    if not Path(args.excel_file).exists():
        logger.error(f"Excel file not found: {args.excel_file}")
        sys.exit(1)
    
    # Initialize importer
    importer = UptimeKumaImporter(args.server, args.api_key)
    
    try:
        # Connect to Uptime Kuma
        if not importer.connect():
            sys.exit(1)
        
        # Login (for now, we'll require username/password)
        if not args.username or not args.password:
            logger.error("Username and password are required for authentication")
            sys.exit(1)
        
        if not importer.login(args.username, args.password):
            sys.exit(1)
        
        # Import monitors
        logger.info(f"Starting import from {args.excel_file}")
        if args.dry_run:
            logger.info("DRY RUN MODE - No monitors will be created")
        
        results = importer.import_from_excel(args.excel_file, args.dry_run)
        
        # Print summary
        print("\n" + "="*60)
        print("IMPORT SUMMARY")
        print("="*60)
        print(f"Total rows processed: {results['total']}")
        print(f"Successfully created: {results['success']}")
        print(f"Failed to create: {results['failed']}")
        print(f"Skipped (already exist): {results['skipped']}")
        
        if results['errors']:
            print(f"\nValidation Errors:")
            for error in results['errors']:
                print(f"  - {error}")
        
        if args.verbose and results['details']:
            print(f"\nDetailed Results:")
            for detail in results['details']:
                status = "OK" if detail['success'] else "FAIL"
                print(f"  {status} Row {detail['row']}: {detail['name']} - {detail['message']}")
        
        print("\nImport completed!")
        
        # Add manual group setup instructions
        print("\n" + "="*60)
        print("MONITOR GROUP SETUP INSTRUCTIONS")
        print("="*60)
        print("⚠️  IMPORTANT: Monitor groups cannot be created via API.")
        print("📋 Please manually create monitor groups in Uptime Kuma web interface:")
        print("")
        print("1. Open Uptime Kuma web interface: http://localhost:3000")
        print("2. Click '+ Add New Monitor'")
        print("3. Select 'Group' as Monitor Type")
        print("4. Create the following groups based on your Excel data:")
        print("")
        print("   📁 k8s")
        print("     └── 📁 Openshift")
        print("         └── 📁 Test")
        print("")
        print("5. Move monitors to appropriate groups:")
        print("   - Look for monitors with 'Group: k8s/Openshift/Test' in description")
        print("   - Drag and drop them into the 'Test' group")
        print("")
        print("💡 Tip: Group information is stored in monitor descriptions for reference.")
        
    except KeyboardInterrupt:
        logger.info("Import cancelled by user")
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        sys.exit(1)
    finally:
        importer.disconnect()

if __name__ == '__main__':
    main()