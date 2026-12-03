# Local AI Bridge



A local-first AI conversation application built with Python, FastAPI, SQLite and LM Studio.



Local AI Bridge provides a foundation for managing multiple independent AI conversations, storing conversation history persistently, and communicating with locally hosted inference providers.



## Current Features



- FastAPI-based conversation API

- Multiple independent conversations

- Persistent conversation history using SQLite

- Conversation metadata including provider and model

- Atomic storage of user and assistant exchanges

- Markdown conversation archives

- Archive recovery from SQLite

- Conversation retrieval and deletion

- Local inference through LM Studio



## Architecture



The application is organised around three responsibilities:



1. **Conversation management** — conversation creation, retrieval, history and persistence.

2. **Provider management** — provider selection and model configuration.

3. **Inference execution** — communication with the selected inference provider.



Currently, LM Studio is the implemented inference provider.



## Requirements



- Python 3.14 or compatible Python version

- LM Studio

- A locally available chat model

- Git



## Installation



Clone the repository:



```bash

git clone YOUR_REPOSITORY_URL

cd LocalAI-Bridge

```



Create a virtual environment:



```bash

python -m venv .venv

```



Activate it on Windows:



```powershell

.venv\Scripts\Activate.ps1

```



Install dependencies:



```bash

python -m pip install -r requirements.txt

```



## Configuration



Start LM Studio's local server and make a chat model available.



The current default configuration in `main.py` is:



- Endpoint: `http://127.0.0.1:1234/v1/chat/completions`

- Model: `google/gemma-4-26b-a4b`



These values can be adapted to the local LM Studio setup.



## Running the Application



Start the API server:



```bash

python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload

```



Open the interactive API documentation:



http://127.0.0.1:8000/docs



Health endpoint:



http://127.0.0.1:8000/health



## Data Storage and Privacy



The application stores conversation history in a local SQLite database named `localai.db`.



Markdown conversation exports are stored in the local `archives/` directory.



These files contain personal conversation data and are intentionally excluded from version control.



Runtime databases, conversation archives, credentials, OAuth tokens and private configuration must not be published with the application source.



## Development Status



Local LM Studio inference and persistent conversation management are implemented.



Official Sign in with ChatGPT OAuth integration and additional provider support are planned proof-of-concept work. They are not currently implemented.



## Project Scope



This project is intended for personal, non-commercial learning and experimentation, including Python development, general knowledge, public information and AI research.



It is not designed or approved for confidential, classified or sensitive business workflows.



## Licence



This project is distributed under the MIT License. See the `LICENSE` file for details.