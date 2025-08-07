# OpenShift Cluster Monitor Generator

This tool automatically generates monitors for OpenShift clusters in Uptime Kuma based on load balancer configuration.

## Features

- 🔄 **Automatic Load Balancer Detection**: Detects whether clusters use load balancers by comparing DNS resolved IPs with VIP addresses
- 🏷️ **Smart Tagging**: Automatically creates and assigns tags (`type:apps`, `type:api`, custom tags from Excel)
- 📊 **Excel-Based Configuration**: Uses Excel files for cluster configuration
- 🔔 **Certificate Expiry Notifications**: Enables SSL certificate expiry notifications for all monitors
- 🎯 **Interactive Mode**: Asks for inputs interactively instead of command-line arguments
- 🔒 **Self-Signed Certificate Support**: Automatically handles HTTPS connections with self-signed certificates

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

## Usage

Simply run the script and follow the interactive prompts:

```bash
python oc_cluster_monitor.py
```

The script will ask for:
- 📊 **Excel file path**: Path to your cluster configuration file (e.g., `/opt/excel.xlsx`)
- 🌐 **Uptime Kuma URL**: Your Uptime Kuma instance URL (default: `https://localhost:3001`)
- 👤 **Username**: Your Uptime Kuma username
- 🔑 **Password**: Your Uptime Kuma password
- 🧪 **Dry run mode**: Whether to simulate the process without creating monitors
- 📝 **Verbose logging**: Whether to enable detailed logging

**Note**: The script automatically handles self-signed certificates for HTTPS connections, so you don't need to worry about SSL verification errors.

## Excel File Format

Your Excel file should contain the following columns:

| Column Name | Description | Example |
|-------------|-------------|---------|
| `cluster_name` | Full cluster domain name | `berkay.test.y.z` |
| `vip_apps` | VIP IP for apps route | `10.57.200.2` |
| `vip_api` | VIP IP for API | `10.57.200.3` |
| `group_name` | Monitor group (optional) | `OC-Clusters` |
| `tag:env` | Environment tag (optional) | `test` |
| `tag:region` | Region tag (optional) | `us-east` |

You can add any number of `tag:*` columns for custom tagging.

## Monitor Types Created

For each cluster, the script creates monitors based on load balancer detection:

### Apps Monitors
- **With Load Balancer**: 
  - `cluster-name` (default route via LB)
  - `cluster-name-vip` (direct VIP access)
- **Without Load Balancer**: 
  - `cluster-name-vip` (single direct access)

### API Monitors  
- **With Load Balancer**:
  - `cluster-name-api` (API via LB on port 6443)
  - `cluster-name-api-vip` (direct VIP API on port 6443)
- **Without Load Balancer**:
  - `cluster-name-api` (single API access on port 6443)

## Tags Applied

- `type:apps` - Applied to application route monitors
- `type:api` - Applied to API monitors  
- Custom tags from Excel `tag:*` columns

## Load Balancer Detection Logic

The script determines if a cluster uses load balancers by:
1. Resolving the cluster's apps/API hostnames via DNS
2. Comparing resolved IPs with provided VIP addresses
3. If IPs differ → Load balancer detected → Creates both LB and direct monitors
4. If IPs match → Direct setup → Creates single monitor

## Manual Setup Required

After running the script, you'll need to manually organize monitors into groups in the Uptime Kuma web interface:

1. Open your Uptime Kuma instance
2. Create group hierarchy: `OC-Clusters` → `cluster-name`
3. Move monitors to appropriate groups
4. Certificate expiry notifications are automatically enabled

## Log Files

The script creates a log file `oc_cluster_monitor.log` in the current directory with detailed execution information.

## Example Output

```
OpenShift Cluster Monitor Generator for Uptime Kuma
============================================================
📊 Where is Excel file? (e.g., /opt/excel.xlsx): /path/to/clusters.xlsx
🌐 Uptime Kuma URL (default: http://localhost:3000): http://localhost:3000
👤 Uptime Kuma Username: admin
🔑 Uptime Kuma Password: admin123
🧪 Dry run mode? (y/n, default: n): n
📝 Verbose logging? (y/n, default: n): y

🚀 Starting import process...
   Excel file: /path/to/clusters.xlsx
   Uptime Kuma: http://localhost:3000
   Username: admin
   Dry run: No
   Verbose: Yes
```