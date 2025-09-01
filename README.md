# Foxy CLI Tool


Foxy CLI is a command-line interface (CLI) tool designed for moderating structured conversations using OpenAI's moderation API. It also provides utilities to structure plain text conversations into a structured JSON format.

## Table of Contents


 - [Installation](#installation)
 - [Docker Setup](#docker-setup)
 -   [First-Time Setup](#first-time-setup)
 -   [Managing the Docker Container](#managing-the-docker-container)
 -   [Checking Container Status](#checking-container-status)
 - [CLI Usage](#cli-usage)
 -   [General Usage](#general-usage)
 -   [Commands](#commands)
 - - [moderate-structured-conversations](#moderate-structured-conversations)
 - - [structure-conversations](#structure-conversations)
 - [Environment Variables](#environment-variables)
 - [Notes](#notes)

---

## Installation


Before using the CLI, you need to install the `foxy-cli` package. Assuming you have the distribution wheel file (`foxy_cli-1.0.0-py3-none-any.whl`) in your `dist` directory, install it using `pip`:

```bash
pip install dist/foxy_cli-1.0.0-py3-none-any.whl
```

---

## Docker Setup

### First-Time Setup


To build and run the Docker container for the first time, execute the following commands:

#### 1. Build the Docker Image:

```bash
docker build -t foxy-cli .
```


 - `-t foxy-cli`: Tags the image with the name `foxy-cli`.
 - `.`: Uses the current directory as the build context.

#### 2. Run the Docker Container:

```bash
docker run -d -p 8000:8000 --name foxy-cli-container -v "$(pwd):/usr/src/app" foxy-cli
```


 - `-d`: Runs the container in detached mode (in the background).
 - `-p 8000:8000`: Maps port 8000 of the host to port 8000 of the container.
 - `--name foxy-cli-container`: Names the container `foxy-cli-container`.
 - `-v "$(pwd):/usr/src/app"`: Mounts the current directory into the container at `/usr/src/app`.
 - `foxy-cli`: Uses the image named `foxy-cli` built earlier.

### Managing the Docker Container


After the initial setup, you can start and stop the container using the following commands:


 - **Start the Container:**

```bash
docker start foxy-cli-container
```


 - **Stop the Container:**

```bash
docker stop foxy-cli-container
```

### Checking Container Status


To check the status of your Docker containers, use:

```bash
docker ps -a
```


`docker ps -a`: Lists all containers, including those that are stopped.

---

## CLI Usage


After installing the `foxy-cli` package, you can access the CLI tool using the `foxy-cli` command.

### General Usage

```bash
foxy-cli [OPTIONS] COMMAND [ARGS]...
```


**Options:**


 - `--log TEXT`: Set the logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`).
 - `--help`: Show the help message and exit.


**Commands:**


 - `moderate-structured-conversations`: Moderates structured conversation files.
 - `structure-conversations`: Converts plain text conversation files to a structured JSON format.

---

### Commands

#### `moderate-structured-conversations`


**Description:**


Moderates a structured conversation file using the OpenAI moderation API.


**Usage:**

```bash
foxy-cli moderate-structured-conversations [OPTIONS]
```


**Options:**


 - `--input-file FILE`: Path to the input structured JSON file. **[Required]**
 - `--output-file FILE`: Path to the output file where results will be saved. **[Required]**
 - `--categories [sexual|hate|harassment|self-harm|violence]`: Categories to moderate. **[Required]**
 - `--num-threads INTEGER`: Number of threads to use (must be greater than or equal to 1).
 - `--help`: Show the help message and exit.


**Example:**

```bash
foxy-cli moderate-structured-conversations \
  --input-file structured_conversations.json \
  --output-file moderated_results.json \
  --categories={sexual,hate,harassment} \
  --num-threads 4
```

---

#### `structure-conversations`


**Description:**


Converts a plain text conversation file to a structured JSON format.


**Usage:**

```bash
foxy-cli structure-conversations [OPTIONS]
```


**Options:**


 - `--input-file FILE`: Path to the input plain text file. **[Required]**
 - `--output-file FILE`: Path to the output structured JSON file. **[Required]**
 - `--help`: Show the help message and exit.


**Example:**

```bash
foxy-cli structure-conversations \
  --input-file raw_conversations.txt \
  --output-file structured_conversations.json
```


**Note:** When running this command, you might see debug logs similar to:

```
2024-09-15 21:00:52 - app.logger - DEBUG - Creating session [openai_api_service.py:44]
2024-09-15 21:00:52 - app.logger - DEBUG - Session created [openai_api_service.py:51]
```


These logs indicate the internal processes of the CLI tool.

---

## Environment Variables


The CLI tool requires the `OPENAI_API_KEY` environment variable to authenticate with the OpenAI API.


**Set the `OPENAI_API_KEY` environment variable:**

```bash
export OPENAI_API_KEY="your_openai_api_key_here"
```


Replace `"your_openai_api_key_here"` with your actual OpenAI API key.


**Alternatively,** if you're running the server or prefer to use a `.env` file, place the API key in the `.env` file in the root directory:

```
OPENAI_API_KEY=your_openai_api_key_here
```

---

## Notes


 - Ensure you have the necessary permissions to execute Docker commands and install Python packages.
 - The CLI tool relies on OpenAI's API; make sure your API key is valid and has the necessary permissions.
 - When running the Docker container with volume mounting (`-v "$(pwd):/usr/src/app"`), changes made to your code will be reflected inside the container, which is useful for development.
 - The `--reload` option in the Docker command allows the server to automatically reload when code changes are detected.

---
