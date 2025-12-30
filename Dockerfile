FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies including Chromium browser
RUN apt-get update && apt-get install -y \
    wget \
    gnupg \
    unzip \
    curl \
    chromium \
    chromium-driver \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage Docker cache
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Create necessary directories
RUN mkdir -p data logs

# Update Chrome binary path in config to use Chromium
RUN sed -i 's|CHROME_BINARY_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"|CHROME_BINARY_PATH = "/usr/bin/chromium"|g' config.py

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV SELENIUM_DRIVER_EXECUTABLE_PATH=/usr/bin/chromedriver
ENV CHROME_BINARY_LOCATION=/usr/bin/chromium

# Create a file to modify the crawler to use headless mode
RUN echo 'import os\n\
import src.crawler\n\
\n\
# Save the original function\n\
original_setup_driver = src.crawler.setup_driver\n\
\n\
# Override the function to use headless mode\n\
def headless_setup_driver():\n\
    from selenium import webdriver\n\
    from selenium.webdriver.chrome.options import Options\n\
    from selenium.webdriver.chrome.service import Service\n\
    \n\
    chrome_options = Options()\n\
    chrome_options.add_argument("--headless")\n\
    chrome_options.add_argument("--no-sandbox")\n\
    chrome_options.add_argument("--disable-dev-shm-usage")\n\
    chrome_options.add_argument("--disable-gpu")\n\
    chrome_options.binary_location = "/usr/bin/chromium"\n\
    \n\
    service = Service(executable_path="/usr/bin/chromedriver")\n\
    driver = webdriver.Chrome(service=service, options=chrome_options)\n\
    return driver\n\
\n\
# Replace the original function\n\
src.crawler.setup_driver = headless_setup_driver\n\
' > /app/docker_setup.py

# Create a wrapper script to import our modifications before running the app
RUN echo '#!/usr/bin/env python3\n\
import sys\n\
import docker_setup\n\
import main\n\
\n\
if __name__ == "__main__":\n\
    sys.argv[0] = "main.py"\n\
    main.main()\n\
' > /app/docker_entrypoint.py

RUN chmod +x /app/docker_entrypoint.py

# Create a non-root user to run the application
RUN useradd -m appuser
RUN chown -R appuser:appuser /app
USER appuser

# Command to run the application
ENTRYPOINT ["python", "docker_entrypoint.py"]

# Default arguments (can be overridden at runtime)
CMD ["--interval", "24"]
