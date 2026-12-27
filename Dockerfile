# Use a base image
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Copy files
COPY . .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Validate Python syntax during the image build
RUN python -m compileall -q app.py

# Expose port
EXPOSE 5000

# Run the app
CMD ["python", "app.py"]
