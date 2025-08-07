#!/usr/bin/env python3
"""
Excel Enhancer - Add nslookup resolution columns to cluster Excel files
Adds lb-api and lb-apps columns with DNS resolution results
"""

import pandas as pd
import subprocess
import sys
import os
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('excel_enhancer.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ExcelEnhancer:
    """Excel file enhancer for adding DNS resolution columns"""
    
    def __init__(self):
        self.df = None
        
    def resolve_hostname_to_ip(self, hostname: str) -> str:
        """
        Resolve hostname to IP address using nslookup
        
        Args:
            hostname: Hostname to resolve
            
        Returns:
            Resolved IP address or 'FAILED' if resolution fails
        """
        try:
            logger.info(f"Resolving: {hostname}")
            
            # Use nslookup command
            result = subprocess.run(
                ['nslookup', hostname],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                # Parse nslookup output to get IP
                lines = result.stdout.split('\n')
                found_name_section = False
                
                for line in lines:
                    line = line.strip()
                    
                    # Look for "Ad:" or "Name:" line which indicates the target hostname
                    if line.startswith('Ad:') or line.startswith('Name:'):
                        found_name_section = True
                        continue
                    
                    # Look for "Addresses:" section
                    if line.startswith('Addresses:'):
                        # Get IP from same line after "Addresses:"
                        ip_part = line.split('Addresses:')[1].strip()
                        if ip_part and self._is_valid_ipv4(ip_part):
                            logger.info(f"Resolved {hostname} to {ip_part}")
                            return ip_part
                        found_name_section = True
                        continue
                    
                    # If we found the name section, look for IP addresses in subsequent lines
                    if found_name_section:
                        # Skip IPv6 addresses (contain colons) and get IPv4
                        if ':' not in line and self._is_valid_ipv4(line):
                            logger.info(f"Resolved {hostname} to {line}")
                            return line
                        
                        # Also check if line contains multiple IPs (space separated)
                        parts = line.split()
                        for part in parts:
                            if self._is_valid_ipv4(part.strip()):
                                logger.info(f"Resolved {hostname} to {part}")
                                return part.strip()
                
                # Fallback: Look for any IPv4 address in output (but skip DNS server address)
                dns_server_found = False
                for line in lines:
                    line = line.strip()
                    # Skip DNS server address line
                    if line.startswith('Address:') and not dns_server_found:
                        dns_server_found = True
                        continue
                    
                    if self._is_valid_ipv4(line):
                        logger.info(f"Resolved {hostname} to {line}")
                        return line
            
            logger.warning(f"Failed to resolve {hostname}")
            return "FAILED"
            
        except subprocess.TimeoutExpired:
            logger.warning(f"DNS lookup timeout for {hostname}")
            return "TIMEOUT"
        except Exception as e:
            logger.error(f"DNS lookup error for {hostname}: {str(e)}")
            return "ERROR"
    
    def _is_valid_ipv4(self, ip: str) -> bool:
        """Check if string is a valid IPv4 address"""
        try:
            parts = ip.split('.')
            if len(parts) != 4:
                return False
            for part in parts:
                num = int(part)
                if num < 0 or num > 255:
                    return False
            return True
        except (ValueError, AttributeError):
            return False
    
    def enhance_excel(self, excel_file_path: str) -> str:
        """
        Enhance Excel file by adding lb-api and lb-apps columns with DNS resolution
        
        Args:
            excel_file_path: Path to the input Excel file
            
        Returns:
            Path to the enhanced Excel file
        """
        try:
            # Read Excel file
            logger.info(f"Reading Excel file: {excel_file_path}")
            self.df = pd.read_excel(excel_file_path)
            logger.info(f"Loaded {len(self.df)} rows from Excel file")
            
            # Display current columns
            logger.info(f"Current columns: {list(self.df.columns)}")
            
            # Check required columns exist
            required_columns = ['cluster-name', 'domain']
            if not all(col in self.df.columns for col in required_columns):
                raise ValueError(f"Required columns not found. Expected: {required_columns}")
            
            # Add new columns
            self.df['lb-apps'] = ""
            self.df['lb-api'] = ""
            
            # Process each row
            for index, row in self.df.iterrows():
                cluster_name = str(row['cluster-name']).strip()
                domain = str(row['domain']).strip()
                
                logger.info(f"Processing row {index + 1}: {cluster_name}.{domain}")
                
                # Build hostnames
                apps_hostname = f"default-route.apps.{cluster_name}.{domain}"
                api_hostname = f"api.{cluster_name}.{domain}"
                
                # Resolve hostnames
                apps_ip = self.resolve_hostname_to_ip(apps_hostname)
                api_ip = self.resolve_hostname_to_ip(api_hostname)
                
                # Update DataFrame
                self.df.at[index, 'lb-apps'] = apps_ip
                self.df.at[index, 'lb-api'] = api_ip
                
                logger.info(f"Row {index + 1} completed: apps={apps_ip}, api={api_ip}")
            
            # Create output filename
            input_path = Path(excel_file_path)
            output_filename = input_path.stem + "-lbs" + input_path.suffix
            output_path = input_path.parent / output_filename
            
            # Save enhanced Excel file
            logger.info(f"Saving enhanced Excel to: {output_path}")
            self.df.to_excel(output_path, index=False)
            
            logger.info("Excel enhancement completed successfully!")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Error enhancing Excel file: {str(e)}")
            raise
    
    def print_summary(self, output_file: str):
        """Print enhancement summary"""
        print("\n" + "="*60)
        print("EXCEL ENHANCEMENT SUMMARY")
        print("="*60)
        print(f"Output file: {output_file}")
        print(f"Total rows processed: {len(self.df)}")
        print(f"New columns added: lb-apps, lb-api")
        print("\nResolution Results:")
        
        for index, row in self.df.iterrows():
            cluster_name = row['cluster-name']
            apps_result = row['lb-apps']
            api_result = row['lb-api']
            print(f"  {cluster_name}:")
            print(f"    Apps: {apps_result}")
            print(f"    API:  {api_result}")
        
        print("\n" + "="*60)

def main():
    """Main function"""
    if len(sys.argv) != 2:
        print("Usage: python excel_enhancer.py <excel_file>")
        print("Example: python excel_enhancer.py ../documents/oc-cluster.xlsx")
        sys.exit(1)
    
    excel_file = sys.argv[1]
    
    if not os.path.exists(excel_file):
        print(f"Error: File not found: {excel_file}")
        sys.exit(1)
    
    if not excel_file.lower().endswith(('.xlsx', '.xls')):
        print("Error: File must be an Excel file (.xlsx or .xls)")
        sys.exit(1)
    
    try:
        enhancer = ExcelEnhancer()
        output_file = enhancer.enhance_excel(excel_file)
        enhancer.print_summary(output_file)
        
        print(f"\n[SUCCESS] Enhanced Excel file created: {output_file}")
        
    except KeyboardInterrupt:
        logger.info("Enhancement cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Enhancement failed: {str(e)}")
        print(f"[FAILED] Enhancement failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()