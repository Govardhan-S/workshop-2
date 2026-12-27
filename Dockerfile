# Use a base image
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Store the database at a path that can be mounted as persistent storage
ENV DATABASE_PATH=/data/expenses.db

# Copy files
COPY . .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Validate Python syntax and application behavior during the image build
RUN python -m compileall -q app.py && python -m unittest discover -s tests -v

# Expose port
EXPOSE 5000

# Run the app
CMD ["python", "app.py"]
