# counselling-bot
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./static/studentgator.png">
  <img alt="Shows a black Browser Use Logo in light color mode and a white one in dark color mode." 
    src="./static/studentgator.png" 
    style="width: 50%;"
    align="center">
</picture>

<h1 align="left">Student Gator counselling bot 🤖</h1>

---

## About

**Student Gator Counselling Bot** is an advanced AI-powered counselling assistant built using LangGraph and RAG (Retrieval-Augmented Generation) architecture. This bot is designed to boost counsellors' performance by providing intelligent, context-aware responses and support during counselling sessions.

The system leverages state-of-the-art natural language processing to understand student queries, retrieve relevant information from a knowledge base, and generate helpful counselling responses that assist counsellors in providing better guidance to students.

## Features

- 🧠 **Advanced RAG Architecture**: Utilizes LangGraph for sophisticated retrieval-augmented generation
- 💬 **Intelligent Responses**: Context-aware counselling assistance
- 🚀 **Performance Boost**: Helps counsellors work more efficiently and effectively
- 🔄 **Real-time Processing**: FastAPI backend for fast response times
- 🎨 **User-friendly Interface**: Simple web GUI for easy interaction


## overview on the architecture

The project consists of several components:

- **FastAPI Backend**: Handles API requests and orchestrates the LangGraph workflow pipeline
- **ChromaDB**: Vector database for storing and retrieving embeddings
- **MongoDB**: Primary database for storing conversation history and user data
- **Web Interface**: Custom-built interface designed by the UI/UX and frontend engineering team (angular)

```
┌─────────────┐
│     CRM     │
└──────┬──────┘
       │
       ▼
┌─────────────┐      ┌─────────────────────┐
│   FastAPI   │◄────►│  LangGraph workflow │
└──────┬──────┘      └─────────────────────┘
       │
       ├──────────┐
       ▼          ▼
┌──────────┐  ┌──────────┐
│ ChromaDB │  │ MongoDB  │
└──────────┘  └──────────┘
```

---

## Setup
### Local setup
- For local setup use uvicorn 

1- Start the app

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8001
# Make sure port number a same with frontend
```
2- Start the two containers for chromadb (vectorstore) mongodb (handling users data)

cd Docker
```bash
docker-compose up mongodb chromadb -d  # Starts ONLY these two
```

3- Run the frontend project 

login using the AI-team account in github (ask for credentials)
clone this [repo](https://github.com/SG-FRONT-END/StudentGator.git) if it's not already cloned 

```bash
git clone [repo](https://github.com/SG-FRONT-END/StudentGator.git)
```
navigate to 

src/app/services/counselling-bot/counselling-bot.service.ts

uncomment private readonly API_BASE = 'http://localhost:8001/api/'

```bash
cd StudentGator 
npm i --legacy-peer-deps
git pull
npm run ng s
```
---

## Where to Start

The **Student Gator Counselling Bot** is only accessible through the **CRM page** (internal tool). This ensures secure access and proper integration with the existing student management system. You'll need to access the CRM interface to interact with the counselling bot.

---

This command will:
- Start the ChromaDB container for vector embeddings
- Start the MongoDB container for data persistence
- Start the application container

#### Step 2: Run FastAPI Server

Start the FastAPI backend server:

```bash
uvicorn integration.fastapi_server:app --reload --host 0.0.0.0 --port 8000
# Make sure port number is same as configured in frontend
```

#### Step 3: (Optional) Open GUI

If you need to access the web interface directly:

Open another terminal and run:
```bash
python -m http.server 3000
```

Then navigate to `http://localhost:3000` in your browser.

#### Verify Setup

- Check Docker containers are running: `docker ps`
- Verify MongoDB is accessible on its configured port
- Verify ChromaDB is accessible on its configured port
- Access the counselling bot through the CRM tool

**⚠️ Important**: Make sure the database connection is configured correctly before starting the application.
