#!/bin/bash
# Setup script for Job Description Scraper

echo "========================================="
echo "Job Description Scraper - Setup"
echo "========================================="
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Found Python $python_version"

# Create virtual environment
echo ""
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo ""
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install -r requirements.txt

# Install Playwright browsers
echo ""
echo "Installing Playwright browsers..."
playwright install chromium

# Create directories
echo ""
echo "Creating directories..."
mkdir -p output cache logs

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo ""
    echo "Creating .env file..."
    cat > .env << EOF
# OpenAI API Configuration
OPENAI_API_KEY=your_openai_api_key_here

# Scraper Configuration
LOG_LEVEL=INFO
REQUESTS_PER_MINUTE=10
OUTPUT_DIR=output
CACHE_DIR=cache

# Optional Proxy Configuration
# PROXY_URL=http://proxy:port
EOF
    echo "Please edit .env file and add your OpenAI API key"
fi

echo ""
echo "========================================="
echo "Setup complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo "1. Edit .env file and add your OpenAI API key"
echo "2. Activate virtual environment: source venv/bin/activate"
echo "3. Run scraper: python main.py --help"
echo ""

