#!/bin/bash
# Run the Speak2Pay Streamlit application

# Activate virtual environment if it exists
if [ -d "myenv" ]; then
  echo "Activating virtual environment..."
  source myenv/bin/activate
fi

# Install required packages if not already installed
echo "Installing required packages..."
pip install -q streamlit deepface opencv-python numpy pillow pymongo

# Ensure database directory exists
echo "Checking database directory..."
mkdir -p database

# Clear the terminal
clear

echo "============================================================"
echo "       STARTING SPEAK2PAY WITH DUAL AUTHENTICATION          "
echo "============================================================"
echo ""
echo "The Streamlit interface will open in your web browser."
echo "If it doesn't open automatically, go to: http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop the application"
echo "============================================================"
echo ""
echo "If you see warnings about 'missing ScriptRunContext', you can"
echo "safely ignore these - they don't affect the functionality."
echo "============================================================"

# Run the Streamlit application with server address explicitly set
streamlit run streamlit_app.py --server.address=localhost 