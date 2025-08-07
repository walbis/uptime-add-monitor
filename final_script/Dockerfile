FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    dnsutils \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY oc_cluster_monitor.py .
COPY README.md .

# Create directory for Excel files
RUN mkdir -p /app/data

# Set environment variables with defaults
ENV EXCEL_FILE=""
ENV UPTIME_KUMA_URL="http://host.docker.internal:3000"
ENV UPTIME_KUMA_USERNAME=""
ENV UPTIME_KUMA_PASSWORD=""
ENV DRY_RUN="false"
ENV VERBOSE="false"

# Create entrypoint script
RUN echo '#!/bin/bash\n\
echo "OpenShift Cluster Monitor - Container Mode"\n\
echo "=========================================="\n\
echo "Excel File: ${EXCEL_FILE}"\n\
echo "Uptime Kuma URL: ${UPTIME_KUMA_URL}"\n\
echo "Username: ${UPTIME_KUMA_USERNAME}"\n\
echo "Dry Run: ${DRY_RUN}"\n\
echo "Verbose: ${VERBOSE}"\n\
echo "=========================================="\n\
\n\
# Check required environment variables\n\
if [ -z "$EXCEL_FILE" ]; then\n\
    echo "Error: EXCEL_FILE environment variable is required"\n\
    exit 1\n\
fi\n\
\n\
if [ -z "$UPTIME_KUMA_USERNAME" ]; then\n\
    echo "Error: UPTIME_KUMA_USERNAME environment variable is required"\n\
    exit 1\n\
fi\n\
\n\
if [ -z "$UPTIME_KUMA_PASSWORD" ]; then\n\
    echo "Error: UPTIME_KUMA_PASSWORD environment variable is required"\n\
    exit 1\n\
fi\n\
\n\
# Check if Excel file exists\n\
if [ ! -f "$EXCEL_FILE" ]; then\n\
    echo "Error: Excel file not found: $EXCEL_FILE"\n\
    echo "Make sure to mount your Excel file to the container"\n\
    exit 1\n\
fi\n\
\n\
# Run the script with environment variables\n\
python oc_cluster_monitor.py\n\
' > /app/entrypoint.sh && chmod +x /app/entrypoint.sh

ENTRYPOINT ["/app/entrypoint.sh"]