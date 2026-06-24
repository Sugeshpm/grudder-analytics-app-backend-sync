FROM python:3.12-slim

WORKDIR /app

# Copy the requirements file into the image
COPY requirements.txt .

# Install the dependencies
RUN apt-get update && apt-get install -y jq awscli
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code into the image
COPY main.py .
COPY app app

# Expose port 80 for the FastAPI app
EXPOSE 80
EXPOSE 443

COPY entrypoint.sh .
RUN chmod +x entrypoint.sh

ENV ENVIRONMENT=development

ENTRYPOINT [ "/app/entrypoint.sh" ]

CMD ["run"]