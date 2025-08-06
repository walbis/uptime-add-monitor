#!/usr/bin/env python3
"""
Final setup approach using uptime-kuma-api library setup method
"""

from uptime_kuma_api import UptimeKumaApi
import logging
import sys

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def setup_admin_user():
    """Set up initial admin user"""
    try:
        server_url = "http://localhost:3000"
        username = "admin"
        password = "admin123"
        
        logger.info(f"Attempting to set up admin user on {server_url}")
        
        # Create API connection
        api = UptimeKumaApi(server_url)
        
        # Check if setup is needed
        if hasattr(api, 'need_setup') and api.need_setup():
            logger.info("Setup is needed, attempting to create admin user")
            
            # Try setup method if available
            if hasattr(api, 'setup'):
                result = api.setup(username, password)
                logger.info(f"Setup result: {result}")
                
                # Try to login
                api.login(username, password)
                logger.info("Successfully logged in after setup")
                return True
            else:
                logger.error("Setup method not available in API")
                return False
        else:
            logger.info("Setup not needed, trying to login with existing credentials")
            try:
                api.login(username, password)
                logger.info("Successfully logged in with existing credentials")
                return True
            except Exception as e:
                logger.error(f"Login failed: {e}")
                return False
                
    except Exception as e:
        logger.error(f"Setup failed: {str(e)}")
        return False
    finally:
        try:
            api.disconnect()
        except:
            pass

if __name__ == "__main__":
    if setup_admin_user():
        print("Setup successful!")
    else:
        print("Setup failed - you may need to set up manually via web interface")
        print("Go to http://localhost:3000 and create admin user with credentials:")
        print("Username: admin")
        print("Password: admin123")