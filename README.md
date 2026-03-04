# ADK Agent Project

This repository contains an AI agent built using the Google Agent Development Kit (ADK).  
The agent is designed to run locally using ADK Web and can be deployed to Vertex AI Agent Engine.

---

## 📦 Project Structure

```
project-root/
│
├── agent_package/
│   ├── __init__.py
│   ├── agent.py
│   └── .env
│
└── README.md
```

---

## 🚀 Prerequisites

- Python 3.9+
- Google Cloud SDK installed
- Access to a Google Cloud Project
- Vertex AI API enabled

---

## 🛠 Setup Instructions

### 1️⃣ Create Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate  # Mac/Linux
.venv\Scripts\activate     # Windows
```

### 2️⃣ Install ADK

```bash
pip install google-adk
```

---

## 🔐 Configure Authentication

### Create `.env` File

Add the following:

```
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID
GOOGLE_CLOUD_LOCATION=us-central1
```

### Authenticate

```bash
gcloud auth login
gcloud auth application-default login
```

---

## 🧪 Run Locally (ADK Web)

From project root:

```bash
adk web
```

This will launch the local web interface for testing the agent.

---

## ☁ Deploy to Vertex AI Agent Engine

### 1️⃣ Set Environment Variables

```bash
export GOOGLE_CLOUD_PROJECT="YOUR_PROJECT_ID"
export GOOGLE_CLOUD_LOCATION="us-central1"
export STAGING_BUCKET="YOUR_BUCKET_NAME"
```

### 2️⃣ Enable Vertex AI API

```bash
gcloud services enable aiplatform.googleapis.com
```

### 3️⃣ Deploy Agent

```bash
adk deploy agent_engine \
  --project="$GOOGLE_CLOUD_PROJECT" \
  --region="$GOOGLE_CLOUD_LOCATION" \
  --staging_bucket="gs://$STAGING_BUCKET" \
  --display_name="My ADK Agent" \
  agent_package
```

---

## 🧠 How It Works

- The agent uses ADK's `Agent` class
- Custom tools can be defined and attached
- Instructions define the agent’s behavior
- Session state can be managed via tool context
- Deployment runs on Vertex AI Agent Engine

---

## 📌 Notes

- Never commit `.env` or credentials.
- Always use a virtual environment.
- Ensure correct IAM permissions for deployment.

---

## 📄 License

Add your license information here.
